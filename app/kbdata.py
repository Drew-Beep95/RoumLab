"""Baca jadual kos kb-data/**/*.csv dan padan baris dengan soalan. Tiada rangkaian, tiada model; angka hanya daripada CSV.
Skema dan peraturan status ada dalam kb-data/README.md. Baris "Tiada data" dikembalikan juga supaya jurang data kelihatan."""
import csv, glob, os, re
from . import kamus
from . import kb as _kb  # noqa: F401  (menyediakan laluan kb_loader)
from kb_loader.industri import kunci_daripada

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("APP_KBDATA", os.path.join(ROOT, "kb-data"))
MAX_ROWS = 15

# Kata kunci soalan ke jenis_kos dalam CSV.
REQUIRED = ["item", "jenis_kos", "peringkat", "industri", "kategori", "menu", "nilai_min", "nilai_max", "unit",
            "tempoh_data", "sumber_url", "tarikh_sumber", "jenis_sumber", "status", "nota"]

COST_KEYWORDS = {
    "modal permulaan": ["modal", "kos permulaan", "belanja mula", "kos mula", "deposit"],
    "kos operasi": ["kos operasi", "sewa", "gaji", "upah", "elektrik", "air", "utiliti", "kos bulanan"],
    "bahan mentah": ["bahan", "harga ayam", "harga beras", "bahan mentah", "stok"],
    "yuran platform": ["komisen", "yuran platform", "yuran", "grabfood", "foodpanda", "shopeefood"],
    "lesen": ["lesen", "permit", "ssm", "halal", "pbt"],
    "harga jual": ["harga jual", "jual berapa", "margin"],
    "pasaran": ["pasaran", "pelanggan", "permintaan", "saingan"],
    "pembiayaan": ["tekun", "pembiayaan", "pinjaman", "biaya"],
}


# Alias kategori (CATEGORY_ALIASES, CATEGORY_ALIASES_COST) dan BUKAN_ALIAS tinggal dalam kamus produk (`app/kamus/kamus.json`), satu tempat
# sahaja. Nama biasa yang pengguna taip dihubungkan ke kategori kb-data (nama kategori sendiri sentiasa padan). "kedai makan" sengaja tiada
# bagi Kedai makan kecil tanpa jenis kos: terlalu umum, bermaksud seluruh F&B. Frasa BUKAN_ALIAS dibuang sebelum alias dipadan.


def _norm(q):
    return " " + re.sub(r"[^a-z0-9&\- ]+", " ", q.lower().replace("&", " & ")) + " "


def _hit(norm, kw):
    k = _norm(kw).strip()
    return (" " + k + " ") in norm or (" " + k + "s ") in norm


def load_rows(path=None):
    rows = []
    for p in sorted(glob.glob(os.path.join(path or DIR, "**", "*.csv"), recursive=True)):
        with open(p, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
            if missing:
                raise ValueError("%s: lajur tiada: %s" % (os.path.basename(p), ", ".join(missing)))
            for r in reader:
                r = {k: (v or "").strip() for k, v in r.items() if k is not None}
                r["fail"] = os.path.basename(p)
                # nama industri dalam BM atau English ditukar kepada kunci enjin; nilai tidak dikenali dibiarkan supaya ujian menangkapnya
                r["industri"] = kunci_daripada(r.get("industri", "")) or r.get("industri", "")
                rows.append(r)
    return rows


def terkini(rows):
    """Bagi item yang sama dengan beberapa bulan data, kekalkan bulan terkini sahaja (Faz 2026-12-24). Baris lama kekal dalam CSV
    sebagai sejarah. Hanya baris dengan sumber dan unit yang sama dibandingkan, jadi dua sumber berbeza tidak saling menggantikan."""
    def kunci(r):
        return tuple(r[k] for k in ("item", "jenis_kos", "peringkat", "industri", "kategori", "menu", "unit", "sumber_url"))
    baharu = {}
    for r in rows:
        if r["tempoh_data"] and r["status"] != "Tiada data":
            baharu[kunci(r)] = max(baharu.get(kunci(r), ""), r["tempoh_data"])
    return [r for r in rows if r["tempoh_data"] == baharu.get(kunci(r), r["tempoh_data"]) or r["status"] == "Tiada data"]


def cat_hit(norm, cat, with_cost=False):
    for frasa in kamus.BUKAN_ALIAS:
        norm = norm.replace(" " + frasa + " ", " ")
    names = list(kamus.CATEGORY_ALIASES.get(cat, [])) + (list(kamus.CATEGORY_ALIASES_COST.get(cat, [])) if with_cost else [])
    return _hit(norm, cat) or any(_hit(norm, a) for a in names)


def categories(rows):
    return sorted({r["kategori"] for r in rows if r["kategori"]})


def category_industries(q, rows):
    """Industri bagi kategori kb-data yang disebut dalam soalan (contoh "cloud kitchen" ke fnb)."""
    n = _norm(q)
    cats = [c for c in categories(rows) if cat_hit(n, c)]
    return sorted({r["industri"] for r in rows if r["kategori"] in cats and r["industri"]})


def cost_types(q):
    n = _norm(q)
    return [t for t, kws in COST_KEYWORDS.items() if any(_hit(n, k) for k in kws)]


def find_rows(q, rows, industries):
    """Padan baris CSV. Kategori yang disebut: baris kategori itu dan baris peringkat industri/umum. Tanpa kategori:
    hanya bila jenis kos disebut (supaya soalan umum tidak membanjiri). Pulang (baris, jumlah_sebenar)."""
    n = _norm(q)
    types = cost_types(q)
    cats = [c for c in categories(rows) if cat_hit(n, c, bool(types))]
    if not cats and not (industries and types):
        return [], 0
    out = []
    for r in rows:
        if industries and r["industri"] and r["industri"] not in industries:
            continue
        if r["kategori"]:
            if r["kategori"] not in cats:
                continue
        elif not (industries or cats):
            continue
        if types and r["jenis_kos"] not in types:
            continue
        out.append(r)
    # Lebih spesifik dahulu (kategori, kemudian industri, kemudian umum); sort stabil kekalkan susunan fail.
    out.sort(key=lambda r: 0 if r["kategori"] else (1 if r["industri"] else 2))
    return out[:MAX_ROWS], len(out)


def clean_row(r):
    """Baris bersih tanpa lajur pengurusan; nilai kosong kekal kosong (tiada data bukan angka direka)."""
    keys = ["item", "jenis_kos", "peringkat", "industri", "kategori", "nilai_min", "nilai_max", "unit", "tempoh_data",
            "sumber_url", "tarikh_sumber", "jenis_sumber", "status", "nota"]
    return {k: r.get(k, "") for k in keys}
