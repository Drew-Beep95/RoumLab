"""Guna: python -m kb_loader.cli --input ../docs/10-kb --out out/ [--as-of 2026-10-01]  (--input boleh folder atau satu fail)
Langkah 1 hingga 3 sahaja (tiada rangkaian). Tambah --embed --db-url ... untuk langkah 4 (lihat embed_store.py)."""
import argparse, json, os, sys
from .pipeline import run
from .source import read_source_bytes, relabel


def _load_tables(ap, a):
    from datetime import date
    from .tables import read_rows, load_sqlite
    if not a.sqlite:
        ap.error("--load-tables memerlukan --sqlite FAIL (PostgreSQL belum disokong)")
    rows, errors = read_rows(a.load_tables)
    for e in errors[:30]:
        print("RALAT:", e)
    if errors:
        print(f"{len(errors)} ralat; tiada apa dimuat.")
        return 1
    print(json.dumps(load_sqlite(rows, a.sqlite, a.as_of or date.today().isoformat()), ensure_ascii=False, indent=2))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--load-tables", metavar="DIR", help="Laluan 2: muat CSV kos (contoh ../kb-data) ke SQLite; perlu --sqlite")
    ap.add_argument("--sqlite", metavar="FAIL", help="fail SQLite destinasi bagi --load-tables (demo)")
    ap.add_argument("--out", default="out")
    ap.add_argument("--as-of", default=None, help="YYYY-MM-DD; lalai: hari ini")
    ap.add_argument("--strict-copy", action="store_true", help="jadikan salinan 12+ perkataan sebagai ralat")
    ap.add_argument("--embed", action="store_true", help="langkah 4: embed dan simpan (perlu VOYAGE_API_KEY dan --db-url)")
    ap.add_argument("--db-url", default=os.environ.get("APP_DB_URL"))
    ap.add_argument("--stage-candidate", metavar="DIR",
                    help="simpan calon setempat yang belum diluluskan ke direktori baharu")
    a = ap.parse_args(argv)
    if a.load_tables:
        return _load_tables(ap, a)
    if not a.input:
        ap.error("--input diperlukan (atau guna --load-tables)")
    if a.stage_candidate and a.embed:
        ap.error("--stage-candidate tidak boleh digabungkan dengan --embed")
    input_bytes = read_source_bytes(a.input)
    res = run(input_bytes.decode("utf-8"), a.as_of, a.strict_copy)
    if a.stage_candidate:
        from .staging import stage_candidate
        try:
            manifest, reused = stage_candidate(a.stage_candidate, a.input, input_bytes, res)
        except (OSError, ValueError) as exc:
            print(f"RALAT pementasan calon: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({
            "status": manifest["status"],
            "input_sha256": manifest["input_sha256"],
            "generated_at": manifest["generated_at"],
            "staging_directory": os.path.abspath(a.stage_candidate),
            "reused_existing": reused,
        }, ensure_ascii=False, indent=2))
        for e in res["errors"][:30]:
            print("RALAT:", relabel(e, a.input))
        if res["errors"]:
            print(f"{len(res['errors'])} ralat; calon kekal belum diluluskan dan tidak dimuat.")
            return 1
        return 0
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "chunks.jsonl"), "w", encoding="utf-8") as f:
        for c in res["chunks"]:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    with open(os.path.join(a.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": res["summary"], "errors": res["errors"], "warnings": res["warnings"]}, f, ensure_ascii=False, indent=2)
    print(json.dumps(res["summary"], ensure_ascii=False, indent=2))
    for e in res["errors"][:30]:
        print("RALAT:", relabel(e, a.input))
    if res["errors"]:
        print(f"{len(res['errors'])} ralat; tiada apa dimuat.")
        return 1
    if a.embed:
        from .embed_store import embed_and_store
        embed_and_store(res["chunks"], a.db_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
