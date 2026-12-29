"""Langkah 4: embed (Voyage) dan simpan (PostgreSQL + pgvector).

PERHATIAN: bahagian ini ditulis mengikut dokumentasi rasmi Voyage (embed(texts, model, input_type); 1,000 teks maksimum
setiap permintaan; output_dimension dipilih 1024) dan pgvector, tetapi BELUM DIUJI kerana tiada kunci
VOYAGE_API_KEY dan pangkalan data PostgreSQL dalam persekitaran pembinaan. Uji pada pangkalan data pembangunan sebelum guna.
Fungsi plan_upserts ialah logik tulen dan diuji dalam tests/.
"""
import os
from .config import EMBEDDING_MODEL, EMBEDDING_DIM

COLUMNS = [
    "id", "version", "chunk_no", "chunk_total", "type", "industry", "section_no", "section_title", "text", "facts",
    "meaning", "sme_implication", "source", "source_url", "source_type", "data_year_month", "source_published_on",
    "retrieved_on", "effective_from", "effective_until", "updated_on", "reviewed_by", "reviewed_on", "next_review",
    "change_frequency", "superseded_by", "status", "needs_verification", "risk_level", "audience", "conflict_note",
    "authority", "value_min", "value_max", "unit", "country", "geography", "language", "content_hash",
]


def plan_upserts(existing, chunks):
    """existing: {id: {"version": int, "content_hash": str, "chunks": int}} bagi versi TERKINI (superseded_by kosong).
    chunks: baris daripada pipeline.run. Pulangkan senarai tindakan per id:
      ("insert", id, version=1)           rekod baharu
      ("skip", id, version)               kandungan sama
      ("supersede", id, old_version, new_version)  kandungan berubah: versi lama kekal, superseded_by menunjuk versi baharu
    Hash rekod ialah gabungan hash semua chunk dalam id itu."""
    import hashlib
    by_id = {}
    for c in chunks:
        by_id.setdefault(c["id"], []).append(c)
    actions = []
    for rid, rows in by_id.items():
        h = hashlib.sha256("".join(r["content_hash"] for r in sorted(rows, key=lambda r: r["chunk_no"])).encode()).hexdigest()[:16]
        cur = existing.get(rid)
        if cur is None:
            actions.append(("insert", rid, 1, h))
        elif cur["content_hash"] == h:
            actions.append(("skip", rid, cur["version"], h))
        else:
            actions.append(("supersede", rid, cur["version"], cur["version"] + 1, h))
    return actions


def embed_texts(texts, api_key=None, batch=128):
    import voyageai  # pip install voyageai
    vo = voyageai.Client(api_key=api_key or os.environ["VOYAGE_API_KEY"])
    out = []
    for i in range(0, len(texts), batch):
        r = vo.embed(texts[i:i + batch], model=EMBEDDING_MODEL, input_type="document", output_dimension=EMBEDDING_DIM)
        out += r.embeddings
    assert all(len(v) == EMBEDDING_DIM for v in out), "dimensi embedding tidak sepadan dengan skema"
    return out


def embed_and_store(chunks, db_url):
    import psycopg
    from pgvector.psycopg import register_vector
    import hashlib
    if not db_url:
        raise SystemExit("--db-url atau APP_DB_URL diperlukan")
    with psycopg.connect(db_url) as conn:
        register_vector(conn)
        cur = conn.cursor()
        cur.execute("""SELECT id, version, content_hash FROM kb_record_versions WHERE superseded_by IS NULL""")
        existing = {r[0]: {"version": r[1], "content_hash": r[2]} for r in cur.fetchall()}
        actions = plan_upserts(existing, chunks)
        todo = {a[1]: a for a in actions if a[0] != "skip"}
        rows = [c for c in chunks if c["id"] in todo]
        vectors = embed_texts([c["embed_text"] for c in rows])  # embed hanya rekod yang berubah
        for a in actions:
            if a[0] == "skip":
                continue
            rid = a[1]
            new_version = 1 if a[0] == "insert" else a[3]
            h = a[-1]
            if a[0] == "supersede":
                cur.execute("UPDATE kb_record_versions SET superseded_by=%s WHERE id=%s AND version=%s",
                            (f"{rid}@v{new_version}", rid, a[2]))
                cur.execute("UPDATE kb_chunks SET superseded_by=%s WHERE id=%s AND version=%s",
                            (f"{rid}@v{new_version}", rid, a[2]))
            cur.execute("INSERT INTO kb_record_versions (id, version, content_hash) VALUES (%s,%s,%s)", (rid, new_version, h))
        for c, v in zip(rows, vectors):
            row = dict(c); row["version"] = todo[c["id"]][2] if todo[c["id"]][0] == "insert" else todo[c["id"]][3]
            row["text"] = c["chunk_text"]
            if row.get("authority") is not None:
                from psycopg.types.json import Jsonb
                row["authority"] = Jsonb(row["authority"])
            cols = ", ".join(COLUMNS) + ", embedding"
            ph = ", ".join(["%s"] * (len(COLUMNS) + 1))
            cur.execute(f"INSERT INTO kb_chunks ({cols}) VALUES ({ph})", [row.get(k) for k in COLUMNS] + [v])
        conn.commit()
    print(f"dimuat: {len(rows)} chunk; dilangkau (tiada perubahan): {sum(1 for a in actions if a[0]=='skip')} rekod")
