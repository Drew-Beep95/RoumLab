-- Skema Laluan 2 untuk PostgreSQL (jadual kos daripada kb-data/**/*.csv). Padan dengan SQLITE_SCHEMA dalam kb_loader/tables.py.
-- BELUM DIUJI pada pangkalan data sebenar; demo semasa menggunakan SQLite.
CREATE TABLE IF NOT EXISTS kb_cost_rows (
  row_id text NOT NULL,
  version int NOT NULL,
  content_hash text NOT NULL,
  superseded_by int,                   -- NULL = versi terkini
  item text NOT NULL, jenis_kos text NOT NULL,
  peringkat text NOT NULL CHECK (peringkat IN ('umum','industri','kategori','menu')),
  industri text NOT NULL, kategori text NOT NULL, menu text NOT NULL,
  nilai_min numeric, nilai_max numeric, unit text NOT NULL,
  tempoh_data text NOT NULL, sumber_url text NOT NULL, tarikh_sumber text NOT NULL,
  jenis_sumber text NOT NULL,
  status text NOT NULL CHECK (status IN ('Bersumber','Anggaran','Lapuk','Tiada data')),
  nota text NOT NULL,
  fail text NOT NULL, loaded_on text NOT NULL,
  PRIMARY KEY (row_id, version),
  CHECK (nilai_min IS NULL OR nilai_max IS NULL OR nilai_min <= nilai_max)
);
CREATE OR REPLACE VIEW kb_cost_current AS SELECT * FROM kb_cost_rows WHERE superseded_by IS NULL;
