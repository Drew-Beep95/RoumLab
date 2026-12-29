"""Bina rekod bersih daripada rekod KB (bukan kad paparan). Angka tidak direka: medan kosong jadi 'tiada data'."""
from .kb import STATUS_LABEL, INDUSTRY_NAMES

NO_DATA = "tiada data"


def build_record(rec):
    text = (rec.get("text") or "").strip()
    regional = rec.get("type") == "regional"
    return {
        "regional": regional,
        "id": rec["id"],
        "industry": rec.get("industry"),
        "industry_name": rec.get("section_title") if regional else INDUSTRY_NAMES.get(rec.get("industry"), rec.get("industry")),
        "section_no": rec.get("section_no"),
        "title": "Gambaran negara" if regional else rec.get("section_title"),
        "text": text or NO_DATA,
        "meaning": rec.get("meaning") or NO_DATA,
        "sme_implication": rec.get("sme_implication") or NO_DATA,
        "source": rec.get("source") or NO_DATA,
        "source_url": rec.get("source_url"),
        "data_year_month": rec.get("data_year_month") or NO_DATA,
        "status": STATUS_LABEL.get(rec.get("status"), NO_DATA),
        "needs_verification": bool(rec.get("needs_verification")),
        "regulatory": rec.get("risk_level") == "regulatory",
    }
