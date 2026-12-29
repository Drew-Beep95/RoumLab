"""Satu lokasi bagi setiap soalan (keputusan Faz 2026-12-21; dokumen 2 bahagian 4.4 dan dokumen 8 bahagian 3.1).
Lokasi pengguna sekarang (GPS), lokasi bisnes sedia ada (profil) dan tempat yang mahu diteroka ialah tiga perkara berbeza. Keutamaan:
1. tempat yang disebut dalam soalan (`question`), 2. daerah atau negeri yang dipilih atau disahkan dalam ruangan (`room`),
3. lokasi bisnes dalam profil (`profile`), 4. daerah terakhir yang diingat dalam akaun (`memory`), 5. tiada lokasi (`none`, jawapan umum Malaysia).
Profil dan ingatan hanya cadangan lalai. Marketing Tools TIDAK bertanya lokasi (Faz 2026-12-21: bertanya hanya bila pengguna sendiri bertanya tentang tempat): jawapan menyatakan
lokasi yang dipakai dan sumbernya (`nyatakan`, `teks_lokasi`) supaya tiada tekaan senyap. Lokasi kekal dalam ruangan sehingga pengguna menyebut tempat lain (`bilik_seterusnya`).
Profil didahulukan daripada ingatan (Faz setuju 2026-12-21).
Pengecaman nama tempat dalam soalan setakat ini hanya nama daerah dan negeri DOSM (geo-data/daerah-dosm.csv) serta empat alias (KL, Penang dan ejaan Hulu Langat dan Hulu Selangor);
bandar dan ejaan lain belum dibina. Nama yang juga perkataan biasa Bahasa Melayu (contoh Bau, Pekan, Selama) hanya dikenali selepas kata penunjuk seperti "di" atau "daerah".
Hanya nama daerah dan negeri dikendalikan di sini; koordinat tidak pernah masuk modul ini. Pustaka standard sahaja, tiada panggilan keluar."""
import re
from collections import namedtuple
from . import lokasi, persetujuan
from .lokasi import LokasiError

Lokasi = namedtuple("Lokasi", "negeri daerah sumber nyatakan banyak")
SUMBER = ("question", "room", "profile", "memory", "none")

# Nama biasa selain senarai DOSM (alias yang sangat dikenali; senarai ini kecil dan sengaja tidak direka lebih).
ALIAS_UMUM = {"kl": ("W.P. Kuala Lumpur", "W.P. Kuala Lumpur"), "penang": ("Pulau Pinang", None),
              "hulu langat": ("Selangor", "Ulu Langat"), "hulu selangor": ("Selangor", "Ulu Selangor")}  # dua yang terakhir ejaan lain nama DOSM
# Nama daerah yang juga perkataan biasa: hanya dikenali selepas kata penunjuk (senarai permulaan, perlu semakan Faz).
NAMA_BIASA = {"bau", "pekan", "song", "selama", "jeli", "sik", "yan", "daro", "pusa"}
PENUNJUK = ("di", "ke", "daerah", "negeri", "kawasan", "dekat", "sekitar", "area", "in", "at", "around")


def _kunci_daerah(nama):
    n = nama.lower()
    return n[5:] if n.startswith("w.p. ") else n


def _jadual():
    """Senarai (kunci, negeri, daerah atau None) mengikut nama daerah dan negeri DOSM, ditambah alias umum."""
    senarai = []
    negeri_ada_daerah = set()
    for d in lokasi.senarai_daerah():
        negeri_ada_daerah.add(d.negeri)
        senarai.append((d.daerah.lower(), d.negeri, d.daerah))
        k = _kunci_daerah(d.daerah)
        if k != d.daerah.lower():
            senarai.append((k, d.negeri, d.daerah))  # contoh "kuala lumpur" bagi W.P. Kuala Lumpur
    for n in sorted({d.negeri for d in lokasi.senarai_daerah()}):
        if not any(n.lower() == s[0] for s in senarai):  # Perlis dan W.P. sudah ada sebagai daerah
            senarai.append((n.lower(), n, None))
    for kunci, (negeri, daerah) in ALIAS_UMUM.items():
        senarai.append((kunci, negeri, daerah))
    return senarai


def negeri_sah():
    return {d.negeri for d in lokasi.senarai_daerah()}


def _sahkan(negeri, daerah):
    """Pastikan nama sah mengikut senarai DOSM; pulang (negeri, daerah) atau (None, None)."""
    if negeri is None and daerah is None:
        return None, None
    if negeri not in negeri_sah():
        raise LokasiError("negeri tidak dikenali")
    if daerah is not None:
        d = lokasi.cari_nama(daerah)
        if d is None or d.negeri != negeri:
            raise LokasiError("daerah tidak dikenali bagi negeri itu")
        return d.negeri, d.daerah
    return negeri, None


def kesan_tempat(teks):
    """Pulang senarai (negeri, daerah atau None) bagi nama daerah dan negeri yang disebut dalam teks, ikut turutan disebut.
    Padanan lebih panjang didahulukan (Johor Bahru atas Johor). Nama biasa dikenali hanya selepas kata penunjuk."""
    t = str(teks or "").lower()
    calon = []
    for kunci, negeri, daerah in _jadual():
        for m in re.finditer(r"(?<![\w.])" + re.escape(kunci) + r"(?![\w])", t):
            if kunci in NAMA_BIASA:
                sebelum = t[:m.start()].rstrip().split()
                if not sebelum or sebelum[-1] not in PENUNJUK:
                    continue
            calon.append((m.start(), m.end(), negeri, daerah))
    calon.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
    terpakai, hasil = [], []
    for s, e, negeri, daerah in calon:
        if any(s < e2 and s2 < e for s2, e2, _, _ in terpakai):
            continue
        terpakai.append((s, e, negeri, daerah))
    for s, e, negeri, daerah in sorted(terpakai):
        if (negeri, daerah) not in hasil:
            hasil.append((negeri, daerah))
    # negeri yang disebut bersama daerahnya sendiri (contoh "Selama, Perak") ialah satu tempat
    return [h for h in hasil if h[1] is not None or not any(x[0] == h[0] and x[1] is not None for x in hasil)]


def pilih_lokasi(soalan, bilik=None, profil=None, ingatan=None):
    """Pilih satu lokasi bagi soalan mengikut keutamaan. `bilik`, `profil` dan `ingatan` ialah (negeri, daerah atau None) atau None.
    Nama yang tidak sah mengikut senarai DOSM melempar LokasiError."""
    tempat = kesan_tempat(soalan)
    if tempat:
        return Lokasi(tempat[0][0], tempat[0][1], "question", False, len(tempat) > 1)
    for sumber, nilai in (("room", bilik), ("profile", profil), ("memory", ingatan)):
        if nilai:
            negeri, daerah = _sahkan(*nilai)
            if negeri:
                return Lokasi(negeri, daerah, sumber, sumber in ("profile", "memory"), False)
    return Lokasi(None, None, "none", False, False)


SUMBER_TEKS = {"profile": "daripada profil anda", "memory": "kawasan terakhir anda"}


def bilik_seterusnya(hasil, bilik):
    """Lokasi ruangan selepas soalan ini: tempat yang disebut dalam soalan (satu sahaja) menggantikan lokasi ruangan dan kekal untuk soalan susulan;
    jika tiada tempat disebut, atau beberapa tempat dibandingkan, lokasi ruangan tidak berubah."""
    if hasil.sumber == "question" and not hasil.banyak:
        return (hasil.negeri, hasil.daerah)
    return bilik


def nama_tempat(hasil):
    return "%s, %s" % (hasil.daerah, hasil.negeri) if hasil.daerah and hasil.daerah != hasil.negeri else hasil.negeri  # W.P. ialah negeri dan daerah sekali gus


def teks_lokasi(hasil):
    """Ayat pendek yang dilampirkan pada jawapan bila lokasi datang daripada profil atau ingatan, tanpa soalan. Kosong bila pengguna sendiri menyebut atau memilih tempat itu."""
    if hasil.sumber == "none":
        return "Jawapan ini umum untuk seluruh Malaysia; sebut daerah atau negeri dalam soalan untuk jawapan mengikut kawasan."
    if not hasil.nyatakan:
        return ""
    return "Lokasi yang dipakai: %s (%s). Sebut tempat lain dalam soalan untuk menukarnya." % (nama_tempat(hasil), SUMBER_TEKS[hasil.sumber])


SOALAN_NEGERI = ("Jawapan ini umum untuk seluruh Malaysia. Di negeri mana anda bercadang berniaga? "
                 "Sebut negeri atau daerah dan saya sesuaikan jawapan seterusnya; anda boleh langkau.")


def perlu_tanya(hasil, mesej_dalam_ruangan):
    """Tanya negeri sebagai soalan biasa dalam sembang (Faz 2026-12-22): hanya bila tiada lokasi daripada soalan, ruangan, profil atau ingatan,
    dan hanya pada mesej pertama ruangan supaya tidak diulang. Jawapan pengguna dikenal oleh pengecaman nama tempat seperti soalan lain."""
    return hasil.sumber == "none" and mesej_dalam_ruangan == 0


def teks_jawapan(hasil, negeri_dipakai, aliran):
    """Ayat lokasi pada jawapan mengikut apa yang data benar-benar pakai (dokumen 2 bahagian 4.4: tiada tekaan senyap).
    `aliran`: jawapan datang daripada aliran (F&B dan Fesyen), satu-satunya yang ada baris negeri dalam KB setakat ini.
    `negeri_dipakai`: baris negeri itu benar-benar dimasukkan dalam jawapan. Selain itu data KB untuk seluruh Malaysia dan data kawasan dinyatakan tiada data.
    Tiada lokasi dan bukan aliran: tiada ayat, kerana tiada apa yang ditekaan dan tiada kawasan yang boleh ditambah."""
    if hasil.sumber == "none":
        return teks_lokasi(hasil) if aliran else ""
    if hasil.banyak:
        return "Anda menyebut beberapa tempat; jawapan ini untuk seluruh Malaysia, data khusus setiap tempat: tiada data."
    if not negeri_dipakai:
        if hasil.nyatakan and not aliran:
            return ""  # profil atau ingatan hanya cadangan lalai: tiada apa yang dipakai senyap, jadi tiada apa untuk dinyatakan pada setiap jawapan
        return "Data dalam jawapan ini untuk seluruh Malaysia; data khusus %s: tiada data." % nama_tempat(hasil)
    teks = teks_lokasi(hasil)
    if hasil.daerah and hasil.daerah != hasil.negeri:
        nota = "Data kawasan setakat peringkat negeri (%s); data khusus %s: tiada data." % (hasil.negeri, hasil.daerah)
        teks = (teks + " " + nota).strip()
    return teks


sahkan = _sahkan  # nama awam bagi pengesahan tegas (melempar LokasiError); `tapis_sah` ialah versi yang tidak melempar


def tapis_sah(nilai):
    """(negeri, daerah) yang sah mengikut senarai DOSM, atau None jika kosong atau tidak sah. Tidak melempar: nilai lama atau tersilap dalam profil,
    ruangan atau ingatan diabaikan dan tidak menjatuhkan soalan pengguna."""
    if not nilai or not nilai[0]:
        return None
    try:
        negeri, daerah = _sahkan(nilai[0], nilai[1])
    except LokasiError:
        return tapis_sah((nilai[0], None)) if nilai[1] else None  # daerah tersilap: negeri yang sah masih dipakai
    return (negeri, daerah) if negeri else None


def ingat_lokasi(db, user_id, negeri, daerah=None):
    """Simpan daerah atau negeri terakhir dalam akaun sebagai cadangan lalai (`users.last_state`, `users.last_district`)."""
    negeri, daerah = _sahkan(negeri, daerah)
    if negeri is None:
        raise LokasiError("negeri diperlukan")
    if not persetujuan.ada(db, user_id, persetujuan.MEMORI):  # peraturan 5: kawasan terakhir hanya diingat dengan persetujuan
        return False
    return db.execute("UPDATE users SET last_state=?, last_district=? WHERE id=?", (negeri, daerah, user_id)).rowcount == 1


def baca_ingatan(db, user_id):
    if not persetujuan.ada(db, user_id, persetujuan.MEMORI):
        return None
    r = db.one("SELECT last_state, last_district FROM users WHERE id=?", (user_id,))
    return (r["last_state"], r["last_district"]) if r and r["last_state"] else None


def padam_ingatan(db, user_id):
    return db.execute("UPDATE users SET last_state=NULL, last_district=NULL WHERE id=?", (user_id,)).rowcount == 1
