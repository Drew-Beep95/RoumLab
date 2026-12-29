"""Lapisan Bukti Jawapan (dokumen 9 bahagian 5.0b, pintu bukti; dokumen 8 bahagian 4.2 medan `figures`).
Setiap angka dalam `figures` membawa `record_id` dan `version` rekod sumbernya. Versi ialah cincang kandungan (12 aksara), kerana
rekod dalam ingatan belum mempunyai nombor versi daripada pemuat; apabila kandungan berubah, versi berubah dan jawapan lama masih
boleh dijejak kepada kandungan yang dipakai.
Jadual agregat `record_usage` mengira berapa kali rekod dipakai dalam jawapan, bagi setiap hari (waktu Malaysia). Ia TIDAK menyimpan
`user_id`, `room_id`, emel atau teks soalan (peraturan 5): hanya rekod, versi, tarikh dan kiraan.
Semakan angka penuh ialah kerja Validation Agent (langkah 5); di sini hanya pintu asas. Pengecam nombor am dalam `app/kamus/nombor.py`
menggantikan corak `NUMBER_RE` yang dahulu ditambah satu persatu: ia menutup corak kewangan yang jelas (awalan RM, USD, MYR, $, S$;
unit ringgit, sen, dolar, peratus dan %; skala ribu, juta, bilion, thousand, million, billion; "5 k" berjarak, "1.5m"; koma perpuluhan
Eropah; angka dieja Melayu atau Inggeris dengan skala atau unit wang dan peratus). Pintu sengaja ketat (keputusan Faz): butir yang
menyebut "5 juta pengguna" turut dibuang. Tahun, tarikh, tempoh dan bilangan tanpa skala (3 industri, "40 pesaing") tidak ditangkap
sehingga diukur di Peringkat B. Had yang masih ada: mata wang lain, ejaan luar biasa, rojak dan nilai yang ditulis berasingan
daripada unitnya boleh lolos, dan pintu ini tidak menyemak sama ada angka itu betul, hanya bahawa ia ditaip model. Nombor yang
ditaip model tanpa penanda tiada asal yang diketahui (kad `dari` tidak_diketahui) dan tidak dipaparkan sebagai fakta.
`numbers_match` ialah pintu kedua pada teks akhir: selepas penanda diganti nilai sebenar, angka yang dikesan mesti sama dengan angka nilai
figure yang dipetik; skala, unit atau digit tambahan di sekeliling penanda (juta, %, 0) membuat butir dibuang."""
import hashlib, re
from .kamus import nombor
from .kb import STATUS_LABEL
from .quota import MY_OFFSET

NO_DATA = "tiada data"
STATUS_CODES = ("sourced", "estimate", "stale", "user_entered")
LABEL_TO_CODE = {label: code for code, label in STATUS_LABEL.items()}  # Bersumber ke sourced dan seterusnya

SCHEMA = """
CREATE TABLE IF NOT EXISTS record_usage (
  record_id TEXT NOT NULL, version TEXT NOT NULL, date TEXT NOT NULL, uses INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (record_id, version, date));
"""


def _hash(*parts):
    return hashlib.sha256("\x1f".join(str(p or "") for p in parts).encode("utf-8")).hexdigest()[:12]


def record_ref(raw):
    """(record_id, version) bagi rekod mentah dokumen 10 (keluaran pemuat)."""
    version = _hash(raw.get("text"), raw.get("meaning"), raw.get("sme_implication"), raw.get("status"),
                    raw.get("data_year_month"), raw.get("source"), raw.get("source_url"))
    return raw["id"], version


def row_ref(row):
    """(record_id, version) bagi baris kb-data. ID sama dengan row_id pemuat jadual; versi ialah cincang kandungan baris."""
    from kb_loader import tables
    return "row-" + tables.row_id(row), _hash(*[row.get(c, "") for c in tables.COLUMNS])


def make_figure(value, source, data_year_month, status, record_id, version, source_url=None):
    if status not in STATUS_CODES:
        raise ValueError("status tidak dikenali: %r" % (status,))
    if not value or not record_id or not version:
        raise ValueError("angka mesti ada nilai, record_id dan version")
    return {"value": value, "source": source or NO_DATA, "source_url": source_url, "data_year_month": data_year_month or None,
            "status": status, "status_label": STATUS_LABEL[status], "record_id": record_id, "version": version}


def public_figure(fig):
    """Bentuk figure dalam jawapan kepada pengguna (tanpa medan dalaman seperti konteks dan id sementara)."""
    keys = ("value", "source", "source_url", "data_year_month", "status", "status_label", "record_id", "version")
    return {k: fig[k] for k in keys}


def find_numbers(text):
    """Senarai nombor kewangan yang jelas yang ditaip dalam teks (pintu angka; lihat `nombor.kenal` mod "pintu")."""
    return nombor.kesan_pintu(text)


def nombor_tanpa_asal(text):
    """Kad bagi nombor yang ditaip dalam teks bebas: semuanya `dari` tidak_diketahui, jadi tidak boleh dipaparkan sebagai fakta."""
    return nombor.kenal(text, "pintu")


def figure_card(fig):
    """Kad identiti nombor bagi satu figure (nilai, jenis, tentang, dari, status)."""
    return nombor.kad_figure(fig)


def _canon(nums):
    """Rangkai senarai angka tanpa ruang dan perkataan julat "hingga" supaya "RM8 hingga RM12" sama dengan ["RM8", "RM12"]."""
    return re.sub(r"\s+|hingga", "", "".join(nums).lower())


def numbers_match(final_text, values):
    """Pintu bukti pada teks akhir: angka yang dikesan dalam `final_text` (selepas penanda diganti nilai sebenar) mesti sama dengan
    gabungan angka yang dikesan pada setiap nilai figure yang dipetik, dalam urutan penanda. Menangkap angka diubah di sekeliling
    penanda ("{f1} juta" menjadi "RM500 juta", "{f1}0", "{f1}%", "RM{f1}") yang tidak nampak bila penanda dibuang."""
    expected = [n for v in values for n in find_numbers(v)]
    return _canon(find_numbers(final_text)) == _canon(expected)


def ensure_schema(db):
    db.conn.executescript(SCHEMA)


def _my_date(now):
    return (now + MY_OFFSET).date().isoformat()


def count_usage(db, figures, now):
    """Tambah kiraan guna bagi setiap rekod unik (record_id dan version) dalam `figures`; sekali bagi setiap jawapan."""
    ensure_schema(db)
    seen = {(f["record_id"], f["version"]) for f in figures}
    for rid, ver in sorted(seen):
        db.execute("INSERT INTO record_usage (record_id, version, date, uses) VALUES (?,?,?,1) "
                   "ON CONFLICT(record_id, version, date) DO UPDATE SET uses=uses+1", (rid, ver, _my_date(now)))
    return len(seen)


def usage_report(db, date=None):
    ensure_schema(db)
    sql, params = "SELECT record_id, version, date, uses FROM record_usage", ()
    if date:
        sql, params = sql + " WHERE date=?", (date,)
    return [dict(r) for r in db.all(sql + " ORDER BY date, record_id, version", params)]
