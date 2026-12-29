-- Skema untuk langkah 4 (PostgreSQL + pgvector). Padan dengan dokumen 6 bahagian 4.2. BELUM DIUJI pada pangkalan data sebenar.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS kb_record_versions (
  id text NOT NULL,
  version int NOT NULL,
  content_hash text NOT NULL,
  superseded_by text,
  PRIMARY KEY (id, version)
);

CREATE TABLE IF NOT EXISTS kb_chunks (
  id text NOT NULL,
  version int NOT NULL,
  chunk_no int NOT NULL,
  chunk_total int NOT NULL,
  type text NOT NULL CHECK (type IN ('industry_kb','regional','framework')),
  industry text,
  section_no int,
  section_title text NOT NULL,
  text text NOT NULL,
  facts text,
  meaning text,
  sme_implication text,
  source text,
  source_url text,
  source_type text CHECK (source_type IN ('official_government','international','industry_media','app_estimate')),
  data_year_month text,                -- 'YYYY-MM' atau 'unknown'
  source_published_on text,
  retrieved_on text,
  effective_from text,
  effective_until text,
  updated_on text,
  reviewed_by text,
  reviewed_on text,
  next_review text,
  change_frequency text CHECK (change_frequency IN ('fixed','annual','quarterly','monthly')),
  superseded_by text,                  -- NULL = versi terkini; carian hanya memulangkan baris ini
  status text CHECK (status IN ('sourced','estimate','stale')),
  needs_verification boolean NOT NULL DEFAULT true,
  risk_level text NOT NULL DEFAULT 'normal' CHECK (risk_level IN ('normal','regulatory')),
  audience text NOT NULL DEFAULT 'both' CHECK (audience IN ('pengguna_baharu','pemilik_bisnes','both')),
  conflict_note text,
  authority jsonb,
  value_min numeric,
  value_max numeric,
  unit text,
  country text NOT NULL DEFAULT 'MY',
  geography text,
  language text NOT NULL DEFAULT 'ms',
  content_hash text NOT NULL,
  embedding vector(1024) NOT NULL,     -- 1024 dimensi (voyage-4 dengan output_dimension=1024)
  PRIMARY KEY (id, version, chunk_no),
  CHECK (value_min IS NULL OR value_max IS NULL OR value_min <= value_max)
);

CREATE INDEX IF NOT EXISTS kb_chunks_filter_idx ON kb_chunks (industry, country, audience) WHERE superseded_by IS NULL;
-- 200 baris sahaja: carian tepat (tanpa indeks vektor) sudah cukup laju; tambah HNSW hanya jika data membesar:
-- CREATE INDEX kb_chunks_embedding_idx ON kb_chunks USING hnsw (embedding vector_cosine_ops);
