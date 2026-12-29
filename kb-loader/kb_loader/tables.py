"""Laluan 2: jadual kos CSV (kb-data/**/*.csv) ke jadual SQL. Tiada rangkaian, tiada model, tiada kunci.
Demo menggunakan SQLite (pustaka standard). Skema PostgreSQL ada dalam schema_tables.sql (belum diuji pada pangkalan sebenar).

Peraturan (kb-data/README.md):
- Bulan atau harga baharu ialah baris baharu (tempoh_data lain). Baris yang kandungannya berubah mendapat versi baharu,
  versi lama kekal dan ditanda superseded_by.
- Pemuat tidak pernah memadam baris. Baris dalam pangkalan yang tiada dalam CSV dilapor sahaja.
- Pengesahan sama dengan app/tests/test_kbdata.py; jika ada satu ralat, tiada apa dimuat.
"""
import csv, glob, hashlib, os, re, sqlite3
from .industri import kunci_daripada

COLUMNS = ["item", "jenis_kos", "peringkat", "industri", "kategori", "menu", "nilai_min", "nilai_max", "unit",
           "tempoh_data", "sumber_url", "tarikh_sumber", "jenis_sumber", "status", "nota"]
KEY_FIELDS = ["item", "jenis_kos", "peringkat", "industri", "kategori", "menu", "tempoh_data"]
STATUS = {"Bersumber", "Anggaran", "Lapuk", "Tiada data"}
PERINGKAT = {"umum", "industri", "kategori", "menu"}
SUMBER = {"Rasmi", "Notis platform", "Media", "Blog", "Agregator", "Laporan pengguna"}
BERSUMBER_SUMBER = {"Rasmi", "Media", "Notis platform"}
TEMPOH = re.compile(r"^\d{4}(-\d{2})?$")
TARIKH = re.compile(r"^(\d{4}-\d{2}-\d{2}|tarikh tidak diketahui)$")
DASHES = ("\u2014", "\u2013")

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS kb_cost_rows (
  row_id TEXT NOT NULL,
  version INTEGER NOT NULL,
  content_hash TEXT NOT NULL,
  superseded_by INTEGER,
  item TEXT NOT NULL, jenis_kos TEXT NOT NULL, peringkat TEXT NOT NULL,
  industri TEXT NOT NULL, kategori TEXT NOT NULL, menu TEXT NOT NULL,
  nilai_min REAL, nilai_max REAL, unit TEXT NOT NULL,
  tempoh_data TEXT NOT NULL, sumber_url TEXT NOT NULL, tarikh_sumber TEXT NOT NULL,
  jenis_sumber TEXT NOT NULL, status TEXT NOT NULL, nota TEXT NOT NULL,
  fail TEXT NOT NULL, loaded_on TEXT NOT NULL,
  PRIMARY KEY (row_id, version),
  CHECK (nilai_min IS NULL OR nilai_max IS NULL OR nilai_min <= nilai_max)
);
CREATE VIEW IF NOT EXISTS kb_cost_current AS SELECT * FROM kb_cost_rows WHERE superseded_by IS NULL;
"""


def row_key(r):
    return tuple(r[k] for k in KEY_FIELDS)


def row_id(r):
    return hashlib.sha256("\x1f".join(row_key(r)).encode("utf-8")).hexdigest()[:16]


def content_hash(r):
    return hashlib.sha256("\x1f".join(r[c] for c in COLUMNS).encode("utf-8")).hexdigest()


def validate_row(r):
    """Senarai ralat bagi satu baris (kosong jika sah)."""
    e = []
    if not r["item"]:
        e.append("item kosong")
    if r["status"] not in STATUS:
        e.append("status tidak sah: %r" % r["status"])
    if r["peringkat"] not in PERINGKAT:
        e.append("peringkat tidak sah: %r" % r["peringkat"])
    for c in COLUMNS:
        if any(d in r[c] for d in DASHES):
            e.append("tanda sengkang em atau en dalam lajur %s" % c)
    if r["peringkat"] == "umum" and (r["industri"] or r["kategori"] or r["menu"]):
        e.append("peringkat umum mesti tanpa industri, kategori dan menu")
    if r["peringkat"] in ("industri", "kategori", "menu") and not r["industri"]:
        e.append("industri kosong")
    if r["peringkat"] == "kategori" and not r["kategori"]:
        e.append("kategori kosong")
    if r["peringkat"] == "menu" and not r["menu"]:
        e.append("menu kosong")
    if r["status"] == "Tiada data":
        for c in ("nilai_min", "nilai_max", "sumber_url"):
            if r[c]:
                e.append("Tiada data mesti tanpa %s" % c)
        return e
    if r["jenis_sumber"] not in SUMBER:
        e.append("jenis_sumber tidak sah: %r" % r["jenis_sumber"])
    if not r["sumber_url"].startswith("https://"):
        e.append("sumber_url mesti bermula https://")
    if not TARIKH.match(r["tarikh_sumber"]):
        e.append("tarikh_sumber tidak sah: %r" % r["tarikh_sumber"])
    if not TEMPOH.match(r["tempoh_data"]):
        e.append("tempoh_data tidak sah: %r" % r["tempoh_data"])
    if not r["unit"]:
        e.append("unit kosong")
    try:
        lo, hi = float(r["nilai_min"]), float(r["nilai_max"])
        if lo > hi:
            e.append("nilai_min lebih besar daripada nilai_max")
    except ValueError:
        e.append("nilai_min atau nilai_max bukan nombor")
    if r["status"] == "Bersumber":
        if r["jenis_sumber"] not in BERSUMBER_SUMBER:
            e.append("Bersumber hanya untuk Rasmi, Media atau Notis platform")
        if r["tarikh_sumber"] == "tarikh tidak diketahui":
            e.append("Bersumber memerlukan tarikh sumber")
    return e


def _industri_dan_folder(r, path, directory):
    """Lajur industri diterima dalam BM atau English dan ditukar kepada kunci enjin (r diubah di tempat).
    Baris juga mesti berada dalam folder industri yang sama (peringkat umum tanpa industri dibenarkan di mana-mana)."""
    e = []
    if not r["industri"]:
        return e
    kunci = kunci_daripada(r["industri"])
    if kunci is None:
        return ["industri tidak dikenali: %r (daftar: industri.json)" % r["industri"]]
    r["industri"] = kunci
    rel = os.path.relpath(os.path.dirname(path), directory)
    folder = None if rel in (".", "") else rel.split(os.sep)[0]
    if folder is not None:
        dari_folder = kunci_daripada(folder)
        if dari_folder is None:
            e.append("folder %r tiada dalam daftar industri" % folder)
        elif dari_folder != kunci:
            e.append("industri %r tidak sepadan dengan folder %r" % (kunci, folder))
    return e


def read_rows(directory):
    """Baca semua CSV. Pulangkan (rows, errors); rows tidak boleh dimuat jika errors tidak kosong."""
    rows, errors, seen = [], [], {}
    files = sorted(glob.glob(os.path.join(directory, "**", "*.csv"), recursive=True))
    if not files:
        return [], ["tiada fail CSV dalam %s" % directory]
    for p in files:
        name = os.path.basename(p)
        with open(p, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != COLUMNS:
                errors.append("%s: lajur tidak sepadan, dijangka %s" % (name, ",".join(COLUMNS)))
                continue
            for i, raw in enumerate(reader, start=2):
                r = {k: (raw.get(k) or "").strip() for k in COLUMNS}
                r["fail"] = name
                for m in _industri_dan_folder(r, p, directory):
                    errors.append("%s baris %d: %s" % (name, i, m))
                for m in validate_row(r):
                    errors.append("%s baris %d: %s" % (name, i, m))
                k = row_key(r)
                if k in seen:
                    errors.append("%s baris %d: kunci berganda, sama dengan %s" % (name, i, seen[k]))
                else:
                    seen[k] = "%s baris %d" % (name, i)
                rows.append(r)
    return rows, errors


def plan_changes(existing, rows):
    """existing: {row_id: (versi_terkini, content_hash)}. Pulangkan rancangan tanpa menyentuh pangkalan."""
    plan = {"insert": [], "new_version": [], "unchanged": 0, "missing_in_csv": []}
    in_csv = set()
    for r in rows:
        rid = row_id(r)
        in_csv.add(rid)
        h = content_hash(r)
        if rid not in existing:
            plan["insert"].append((r, rid, 1, h))
        elif existing[rid][1] != h:
            plan["new_version"].append((r, rid, existing[rid][0] + 1, h))
        else:
            plan["unchanged"] += 1
    plan["missing_in_csv"] = sorted(set(existing) - in_csv)
    return plan


def _num(v):
    return float(v) if v != "" else None


def load_sqlite(rows, db_path, loaded_on):
    """Muat ke SQLite dalam satu transaksi. Tiada baris dipadam. Pulangkan ringkasan."""
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SQLITE_SCHEMA)
        existing = {rid: (v, h) for rid, v, h in con.execute(
            "SELECT row_id, version, content_hash FROM kb_cost_rows WHERE superseded_by IS NULL")}
        plan = plan_changes(existing, rows)
        cols = ["row_id", "version", "content_hash"] + COLUMNS + ["fail", "loaded_on"]
        sql = "INSERT INTO kb_cost_rows (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols)))
        with con:
            for r, rid, ver, h in plan["insert"] + plan["new_version"]:
                if ver > 1:
                    con.execute("UPDATE kb_cost_rows SET superseded_by=? WHERE row_id=? AND superseded_by IS NULL",
                                (ver, rid))
                vals = [rid, ver, h] + [r[c] for c in COLUMNS] + [r["fail"], loaded_on]
                vals[3 + COLUMNS.index("nilai_min")] = _num(r["nilai_min"])
                vals[3 + COLUMNS.index("nilai_max")] = _num(r["nilai_max"])
                con.execute(sql, vals)
        return {"rows_in_csv": len(rows), "inserted": len(plan["insert"]), "new_versions": len(plan["new_version"]),
                "unchanged": plan["unchanged"], "missing_in_csv_not_deleted": len(plan["missing_in_csv"])}
    finally:
        con.close()
