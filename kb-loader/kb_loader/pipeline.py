import collections, datetime as dt
from .parse import parse_document
from .build import build_record, split_chunks, embed_text, content_hash, estimate_tokens


def run(text, as_of=None, strict_copy=False):
    """Langkah 1 hingga 3: parse, bina, sahkan. Pulangkan dict dengan rekod, chunk, ralat dan amaran."""
    as_of = as_of or dt.date.today().isoformat()
    raws, errors = parse_document(text)
    warnings, records = [], []
    for r in raws:
        rec, e, w = build_record(r, as_of, strict_copy=strict_copy)
        errors += e; warnings += w
        records.append(rec)
    # semakan struktur: setiap industri ada bahagian 1..16 tepat sekali
    by_ind = collections.defaultdict(list)
    for r in records:
        if r["type"] == "industry_kb":
            by_ind[r["industry"]].append(r["section_no"])
    for ind, nums in by_ind.items():
        if sorted(nums) != list(range(1, 17)):
            errors.append(f"industri {ind}: bahagian tidak lengkap atau berulang: {sorted(nums)}")
    from .config import INDUSTRY_IDS, COUNTRIES
    for ind in INDUSTRY_IDS.values():
        if ind not in by_ind:
            errors.append(f"industri {ind}: tiada bahagian")
    got = {r["country"] for r in records if r["type"] == "regional"}
    for code, _ in COUNTRIES.values():
        if code not in got:
            errors.append(f"negara {code}: tiada rekod")
    ids = [r["id"] for r in records]
    for i, c in collections.Counter(ids).items():
        if c > 1:
            errors.append(f"id berulang: {i}")
    chunks = []
    for rec in records:
        parts = split_chunks(rec)
        for n, ch in enumerate(parts, 1):
            row = dict(rec)
            row.update(chunk_no=n, chunk_total=len(parts), chunk_text=ch,
                       embed_text=embed_text(rec, ch), approx_tokens=estimate_tokens(ch))
            row["content_hash"] = content_hash(row)
            chunks.append(row)
    summary = {
        "as_of": as_of,
        "records": len(records),
        "by_type": dict(collections.Counter(r["type"] for r in records)),
        "chunks": len(chunks),
        "by_status": dict(collections.Counter(r["status"] for r in records)),
        "regulatory_records": sum(1 for r in records if r["risk_level"] == "regulatory"),
        "errors": len(errors), "warnings": len(warnings),
    }
    return {"records": records, "chunks": chunks, "errors": errors, "warnings": warnings, "summary": summary}
