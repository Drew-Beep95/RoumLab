"""Muat KB (dokumen 10) menggunakan pemuat sedia ada. Tiada rangkaian, tiada API."""
import os, sys, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "kb-loader"))
from kb_loader.pipeline import run  # noqa: E402
from kb_loader.source import read_source, relabel  # noqa: E402

# Dokumen 10 ialah folder docs/10-kb (satu fail bagi templat, setiap industri dan serantau). APP_DOC10 boleh menunjuk ke folder atau satu fail.
DOC10 = os.environ.get("APP_DOC10", os.path.join(ROOT, "docs", "10-kb"))

# Nama paparan datang daripada daftar industri tunggal (kb-loader/kb_loader/industri.json).
from kb_loader.industri import NAMES as INDUSTRY_NAMES, KUMPULAN, KUMPULAN_ADA, KUMPULAN_NAMES, kumpulan, saudara  # noqa: E402,F401

STATUS_LABEL = {"sourced": "Bersumber", "estimate": "Anggaran", "stale": "Lapuk", "user_entered": "Dimasukkan pengguna"}


def load(as_of=None, path=DOC10):
    as_of = as_of or dt.date.today().isoformat()
    out = run(read_source(path), as_of=as_of)
    if out["errors"]:
        raise ValueError("KB ada ralat: " + "; ".join(relabel(e, path) for e in out["errors"][:3]))
    return out["records"]


def industry_sections(records):
    """{industri: {no_bahagian: rekod}} untuk rekod industry_kb sahaja."""
    d = {}
    for r in records:
        if r["type"] == "industry_kb":
            d.setdefault(r["industry"], {})[r["section_no"]] = r
    return d
