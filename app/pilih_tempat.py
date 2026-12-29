"""Pilihan lokasi oleh pengguna: senarai negeri dan daerah, padanan GPS untuk disahkan, dan penyimpanan pilihan (Faz setuju 2026-12-22).
Lapisan nipis di atas `lokasi` (koordinat ke daerah) dan `pilih_lokasi` (urutan keutamaan dan pengesahan nama). Tiada pangkalan data untuk koordinat dan
koordinat tidak disimpan atau dilog; hanya nama daerah dan negeri yang pengguna sahkan disimpan.
GPS hanya mencadangkan (`perlu_disahkan`): ia tidak menjadi tempat berniaga sehingga pengguna menyahkannya melalui `simpan_ruangan` atau `simpan_profil`.
Persetujuan lokasi mesti diberi dahulu (`setuju`); teks persetujuan awam masih draf dalam dokumen 4 dan belum disemak peguam, jadi pintu awam kekal tertutup."""
from . import lokasi, messages, pilih_lokasi, profil

TEKS_TIADA_PADANAN = "Lokasi anda tidak dapat dipadankan dengan daerah di Malaysia. Pilih negeri dan daerah daripada senarai."
TEKS_PERLU_SETUJU = "Persetujuan lokasi diperlukan sebelum GPS digunakan. Anda boleh memilih negeri dan daerah daripada senarai."


def pilihan():
    """Negeri DOSM (16 negeri dan wilayah persekutuan) dengan daerahnya, untuk senarai pilihan: [{"negeri": nama, "daerah": [nama, ...]}]."""
    ikut_negeri = {}
    for d in lokasi.senarai_daerah():
        ikut_negeri.setdefault(d.negeri, []).append(d.daerah)
    return [{"negeri": n, "daerah": ds} for n, ds in sorted(ikut_negeri.items())]


def gps(latitud, longitud, setuju):
    """Padankan koordinat dengan daerah untuk disahkan pengguna. Pulang {"ok": bool, "message": teks, ...}. Tanpa `setuju` benar, koordinat tidak disentuh.
    Koordinat tidak sah atau di luar Malaysia tidak melempar: pengguna diminta memilih daripada senarai."""
    if setuju is not True:
        return {"ok": False, "reason": "persetujuan", "message": TEKS_PERLU_SETUJU}
    try:
        padan = lokasi.cari(latitud, longitud)
    except lokasi.LokasiError:
        return {"ok": False, "reason": "koordinat", "message": TEKS_TIADA_PADANAN}
    if padan is None:
        return {"ok": False, "reason": "tiada_padanan", "message": TEKS_TIADA_PADANAN}
    return {"ok": True, "negeri": padan.negeri, "daerah": padan.daerah, "perlu_disahkan": True, "bertindih": padan.bertindih,
            "message": lokasi.teks_sahkan(padan)}


def _sah(negeri, daerah):
    """Tegas: nama tidak sah ditolak dan tidak digantikan senyap (berbeza daripada `tapis_sah` yang mengabaikan nilai lama)."""
    negeri, daerah = pilih_lokasi.sahkan(negeri, daerah)
    if negeri is None:
        raise lokasi.LokasiError("negeri diperlukan")
    return negeri, daerah


def simpan_ruangan(db, user_id, room_id, negeri, daerah=None):
    """Pengguna memilih atau mengesahkan lokasi untuk ruangan ini: disimpan sebagai lokasi ruangan sahaja (soalan susulan memakainya;
    memori setiap ruangan, Faz 2026-12-27). Profil bisnes tidak diubah. Pulang (negeri, daerah) yang disahkan; nama tidak sah melempar LokasiError."""
    negeri, daerah = _sah(negeri, daerah)
    messages.set_room_context(db, user_id, room_id, location=(negeri, daerah))
    return negeri, daerah


def simpan_profil(db, user_id, negeri, daerah=None):
    """Lokasi bisnes dalam profil (contoh semasa daftar). Pilihan pengguna sahaja; GPS hanya mencadangkan. Pulang (negeri, daerah)."""
    negeri, daerah = _sah(negeri, daerah)
    profil.simpan_lokasi(db, user_id, negeri, daerah)
    return negeri, daerah
