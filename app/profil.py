"""Butiran pengguna berdaftar (jadual `business_profiles`, dokumen 8 bahagian 3.1; skrin "Titik mula saya", Faz 2026-12-24).
Semua medan pilihan, diisi pengguna sendiri dan disimpan sebagai satu JSON yang disulitkan (`data_enc`, `app/sulit.py`; peraturan 5). Menapis `user_id`; satu baris bagi setiap pengguna.
Tiada IC, telefon, emel atau nama penuh: teks bebas melalui `safety.check_input`. Nombor SSM ditaip sendiri dan tidak disahkan. Nama bisnes dan nombor SSM
tidak pernah dihantar kepada model (`untuk_prompt`). Butiran ini tidak bergantung pada persetujuan memori kerana pengguna sendiri mengisinya."""
import json, re
from . import safety, sulit

CHANNELS = ("online", "fizikal", "kedua-dua")
TARGETS = ("B40", "M40", "T20")
FIELDS = ("industry", "state", "district", "channels", "target_customers", "years_in_business")
TUJUAN = {"mula": "Mahu mula berniaga", "sudah": "Sudah berniaga"}
ENTITI = {"individu": "Individu", "berdaftar": "Perniagaan berdaftar", "sdn_bhd": "Sdn Bhd"}
SALURAN = {"online": "Dalam talian", "fizikal": "Fizikal", "kedua-dua": "Kedua-duanya"}
MODAL = {"0_500": "Bawah RM500", "500_2000": "RM500 hingga RM2,000", "2000_10000": "RM2,000 hingga RM10,000", "10000_50000": "RM10,000 hingga RM50,000", "50000": "RM50,000 ke atas"}
BANTUAN = {"seorang": "Seorang diri", "keluarga": "Dibantu keluarga", "pekerja": "Ada pekerja"}  # pilihan sahaja, tanpa nama atau butiran orang lain (peraturan 5)
MAKS_MODAL, MAKS_JAM = 10_000_000, 112
TEKS = {"product": 100, "business_name": 100, "goal": 200, "needs": 200, "skills": 200, "assets": 200}  # medan teks bebas dan had aksara (ANDAIAN belum disahkan Faz)
BUTIRAN = ("purpose", "product", "state", "district", "industry", "business_name", "channels", "goal", "entity_type", "ssm_number", "capital_range", "capital", "needs", "skills", "assets", "helpers", "hours")
_SSM = re.compile(r"(?:19|20)\d{2}0[1-6]\d{6}|(?:[A-Z]{1,3})?\d{5,9}-?[A-Z]")  # format baharu 12 digit (tahun, jenis entiti, nombor) atau format lama


# Kategori sensitif (peraturan 5) dan orang lain: ditolak dalam teks bebas tentang pengguna. Tidak dipakai pada nama produk ("buku agama" ialah produk yang sah).
SENSITIF = re.compile(r"\b(?:hutang|pinjaman|loan|gaji|muflis|bankrap|sakit|penyakit|hamil|mengandung|kanser|diabetes|kencing\s+manis|darah\s+tinggi|kemurungan|agama|kaum|bangsa|politik|parti|"
                      r"cerai|penjara|polis|bin|binti|suami|isteri|anak|ibu|bapa|ayah|mak|abah)\b", re.I)


class ButiranError(ValueError):
    pass


def bersih_teks(teks, maks, label, sensitif=False, baris=False):
    """Teks pendek yang selamat disimpan dan dihantar sebagai data. Kosong menjadi None; ButiranError dengan ayat untuk pengguna jika tidak sah.
    `sensitif` menolak kategori sensitif; `baris` mengekalkan baris baharu."""
    if teks is None:
        return None
    if not isinstance(teks, str):
        raise ButiranError("%s tidak sah." % label)
    s = "\n".join(re.sub(r"\s+", " ", b).strip() for b in (teks.splitlines() if baris else [teks]) if b.strip())
    if not s:
        return None
    if len(s) > maks:
        raise ButiranError("%s terlalu panjang. Paling banyak %d aksara." % (label, maks))
    v = safety.check_input(s)
    if v.code == "pii":
        raise ButiranError("Jangan masukkan nombor IC, telefon, akaun bank atau kad, emel, atau nombor rumah.")
    if not v.ok:
        raise ButiranError("%s tidak sah." % label)
    if sensitif and SENSITIF.search(v.text):
        raise ButiranError("Jangan masukkan maklumat sensitif seperti kesihatan, hutang, agama atau orang lain.")
    return v.text


def _tulis(db, user_id, data):
    with db.transaction():
        if not db.one("SELECT 1 FROM users WHERE id=?", (user_id,)):
            raise ValueError("pengguna tiada")
        db.execute("INSERT INTO business_profiles (user_id, data_enc) VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET data_enc=excluded.data_enc",
                   (user_id, sulit.encrypt(json.dumps(data, ensure_ascii=False))))


def _baca(db, user_id):
    r = db.one("SELECT data_enc FROM business_profiles WHERE user_id=?", (user_id,))
    return json.loads(sulit.decrypt(r["data_enc"])) if r and r["data_enc"] else None


def save_profile(db, user_id, industry=None, state=None, district=None, channels=None, target_customers=None, years_in_business=None):
    """Tulis medan asas (menggantikan medan asas lama; butiran lain daripada skrin kekal)."""
    if channels is not None and channels not in CHANNELS:
        raise ValueError("saluran mesti salah satu daripada %s" % ", ".join(CHANNELS))
    if target_customers is not None:
        if not isinstance(target_customers, (list, tuple)) or not target_customers or any(t not in TARGETS for t in target_customers):
            raise ValueError("pelanggan sasaran mesti senarai daripada %s" % ", ".join(TARGETS))
    if years_in_business is not None and (not isinstance(years_in_business, int) or isinstance(years_in_business, bool) or not 0 <= years_in_business <= 100):
        raise ValueError("tempoh berniaga mesti integer 0 hingga 100")
    for nama, v in (("industry", industry), ("state", state), ("district", district)):
        if v is not None and (not isinstance(v, str) or not v.strip() or len(v) > 100):
            raise ValueError("%s mesti teks pendek" % nama)
    baru = dict(zip(FIELDS, (industry, state, district, channels, None if target_customers is None else list(target_customers), years_in_business)))
    with db.transaction():
        _tulis(db, user_id, dict(_baca(db, user_id) or {}, **baru))


def simpan_lokasi(db, user_id, state, district):
    """Tukar negeri dan daerah sahaja; medan lain tidak disentuh."""
    with db.transaction():
        _tulis(db, user_id, dict(_baca(db, user_id) or {}, state=state, district=district))


def get_profile(db, user_id):
    """Medan asas pengguna sendiri atau None jika belum diisi."""
    d = _baca(db, user_id)
    return None if d is None else {k: d.get(k) for k in FIELDS}


def butiran(db, user_id):
    """Medan skrin "Titik mula saya"; nilai None bagi yang belum diisi."""
    from .kb import kumpulan
    d = _baca(db, user_id) or {}
    out = {k: d.get(k) for k in BUTIRAN}
    out["industry"] = kumpulan(out["industry"]) or None  # pilihan lama ("Wangian", "Snek") dibaca sebagai industri yang dipaparkan sekarang
    return out


def _bulat(nilai, label, maks):
    """Nombor bulat yang ditaip pengguna ("400" atau "RM1,200"), atau None jika kosong."""
    if nilai is None or nilai == "":
        return None
    s = re.sub(r"[\s,]|^\s*RM", "", str(nilai), flags=re.I) if isinstance(nilai, (str, int)) and not isinstance(nilai, bool) else ""
    if not re.fullmatch(r"\d{1,9}", s) or not 0 < int(s) <= maks:
        raise ButiranError("%s mesti nombor antara 1 dan %s." % (label, format(maks, ",")))
    return int(s)


def simpan_butiran(db, user_id, masuk):
    """Simpan semua medan skrin sekali (medan kosong bermaksud dikosongkan). Semakan dibuat dahulu, jadi jika gagal tiada apa berubah. Pulang butiran baharu."""
    from . import pilih_lokasi
    from .kb import KUMPULAN_NAMES
    from .lokasi import LokasiError
    v = {}
    for nama, sah, label in (("purpose", TUJUAN, "Status"), ("entity_type", ENTITI, "Jenis entiti"), ("channels", SALURAN, "Saluran jualan"), ("industry", KUMPULAN_NAMES, "Industri"),
                             ("capital_range", MODAL, "Modal"), ("helpers", BANTUAN, "Siapa yang membantu")):
        x = masuk.get(nama) or None
        if x is not None and (not isinstance(x, str) or x not in sah):
            raise ButiranError("%s tidak sah." % label)
        v[nama] = x
    for nama, label in (("product", "Apa yang dijual atau diminati"), ("business_name", "Nama bisnes"), ("goal", "Matlamat"),
                        ("needs", "Apa yang diperlukan"), ("skills", "Kebolehan"), ("assets", "Apa yang sudah ada")):
        v[nama] = bersih_teks(masuk.get(nama), TEKS[nama], label, sensitif=nama not in ("product", "business_name"))
    v["capital"], v["hours"] = _bulat(masuk.get("capital"), "Jumlah modal", MAKS_MODAL), _bulat(masuk.get("hours"), "Jam seminggu", MAKS_JAM)
    negeri, daerah = masuk.get("state") or None, masuk.get("district") or None
    if any(x is not None and not isinstance(x, str) for x in (negeri, daerah)) or (daerah and not negeri):
        raise ButiranError("Pilih negeri dahulu, kemudian daerah.")
    try:
        v["state"], v["district"] = pilih_lokasi.sahkan(negeri, daerah) if negeri else (None, None)
    except LokasiError:
        raise ButiranError("Negeri atau daerah tidak sah.")
    ssm = masuk.get("ssm_number")
    if ssm is not None and not isinstance(ssm, str):
        raise ButiranError("Nombor SSM tidak sah.")
    ssm = re.sub(r"\s+", "", ssm or "").upper() or None
    if ssm and not _SSM.fullmatch(ssm):
        raise ButiranError("Nombor SSM tidak sah. Semak semula atau biarkan kosong.")
    v["ssm_number"] = ssm
    with db.transaction():
        _tulis(db, user_id, dict(_baca(db, user_id) or {}, **v))
    return butiran(db, user_id)


def padam_butiran(db, user_id):
    db.execute("DELETE FROM business_profiles WHERE user_id=?", (user_id,))


def untuk_prompt(d):
    """Baris ringkas bagi model daripada `butiran`: tanpa nama bisnes dan nombor SSM (dokumen 4 soalan 9). Negeri tidak diulang kerana lokasi dipilih oleh `pilih_lokasi`."""
    from .kb import KUMPULAN_NAMES
    baris = [("Status", TUJUAN.get(d.get("purpose"))), ("Jual atau minat", d.get("product")), ("Industri", KUMPULAN_NAMES.get(d.get("industry"))),
             ("Saluran jualan", SALURAN.get(d.get("channels"))), ("Matlamat", d.get("goal")), ("Jenis entiti", ENTITI.get(d.get("entity_type"))),
             ("Modal yang ada", "RM%s" % format(d["capital"], ",") if d.get("capital") else MODAL.get(d.get("capital_range"))), ("Perlukan sekarang", d.get("needs")), ("Pandai buat", d.get("skills")),
             ("Sudah ada", d.get("assets")), ("Siapa membantu", BANTUAN.get(d.get("helpers"))), ("Masa", "%d jam seminggu" % d["hours"] if d.get("hours") else None)]
    return ["%s: %s" % (k, x) for k, x in baris if x]
