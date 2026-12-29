"""Tahap amaran (peringkat 4, Faz setuju 2026-12-22): tiga petunjuk ringkas yang dikira kod sepenuhnya, tanpa model.
Tahap risiko, boleh ditangani dan kesesuaian, setiap satu dengan satu ayat sebab daripada templat tetap (angka daripada kod, tiada angka direka).
Bahasa ialah petunjuk risiko berdasarkan data, bukan jaminan dan bukan nasihat (peraturan 4). Model hanya boleh menerangkan hasil ini dengan kata mudah.
Isyarat masuk: status angka KB, modal yang pengguna beri dalam ruangan (tidak disimpan dalam profil), julat modal model jualan (bahagian 13 KB),
sama ada keputusan sukar dipulihkan dan sama ada lesen atau pendaftaran diperlukan. Ambang ialah nilai permulaan yang mudah diundur."""
from decimal import Decimal
from . import evidence, mathbase

TAHAP = ("rendah", "sederhana", "tinggi")
BELUM = "belum cukup maklumat"
PETUNJUK = "Petunjuk risiko berdasarkan data, bukan jaminan dan bukan nasihat."
KURANG_DATA = 0.5  # nisbah angka tiada data atau lapuk pada atau melebihi ini: data dianggap belum cukup
SEPARUH = 0.5      # modal sekurang-kurangnya separuh daripada minimum: kekurangan mungkin boleh ditampung dengan sumber tambahan

_LEBIH_TIADA = ("tiada data", "stale")


def _rm(n):
    return mathbase.rm(Decimal(str(n))).replace(".00", "")


def _data_kurang(statuses):
    """Benar jika tiada isyarat data atau separuh atau lebih angka tiada data atau lapuk."""
    s = [x for x in (statuses or [])]
    if not s:
        return True
    return sum(1 for x in s if x in _LEBIH_TIADA) / len(s) >= KURANG_DATA


def _naik(tahap):
    return TAHAP[min(TAHAP.index(tahap) + 1, len(TAHAP) - 1)]


def _julat_teks(model, label):
    mn, mx = model["min"], model.get("max")
    return ("%s ke atas%s" % (_rm(mn), label)) if mx is None else ("%s hingga %s%s" % (_rm(mn), _rm(mx), label))


def nilai(statuses=None, modal=None, model=None, status_modal=None, boleh_dipulih=None, perlu_lesen=None):
    """statuses: senarai kod status (sourced, estimate, stale, user_entered, atau 'tiada data') bagi angka yang dipakai jawapan.
    modal: modal yang pengguna beri (RM) atau None. model: dict dengan `min` dan `max` (RM) bagi model jualan dipilih atau None.
    status_modal: kod status julat model (untuk menyebut 'Anggaran'). boleh_dipulih: False jika keputusan sukar dipulihkan.
    perlu_lesen: True jika KB menyatakan lesen atau pendaftaran diperlukan. Pulang dict tiga petunjuk, tindakan dan petunjuk."""
    sah = (isinstance(model, dict) and isinstance(model.get("min"), (int, float)) and not isinstance(model.get("min"), bool)
           and "max" in model and (model["max"] is None or (isinstance(model.get("max"), (int, float)) and not isinstance(model.get("max"), bool))))
    ada_modal = isinstance(modal, (int, float)) and not isinstance(modal, bool) and modal >= 0
    if status_modal is not None and status_modal not in evidence.STATUS_CODES:
        status_modal = None
    label = " (Anggaran)" if status_modal == "estimate" else (" (lapuk)" if status_modal == "stale" else "")

    if _data_kurang(statuses) or not sah:
        sebab = "Data bagi keputusan ini belum cukup, jadi tiada petunjuk yang boleh diberi."
        out = {k: {"tahap": BELUM, "sebab": sebab} for k in ("risiko", "boleh_ditangani", "kesesuaian")}
        out["tindakan"] = "Nyatakan cara jual dan modal yang ada supaya petunjuk boleh dikira, dan semak sendiri sumber rasmi bagi angka yang tiada data."
        out["petunjuk"] = PETUNJUK
        return out
    if not ada_modal:
        sebab = "Modal anda belum diberi, jadi tiada petunjuk yang boleh dikira. Julat model ini ialah %s." % _julat_teks(model, label)
        out = {k: {"tahap": BELUM, "sebab": sebab} for k in ("risiko", "boleh_ditangani", "kesesuaian")}
        out["tindakan"] = "Beritahu modal yang anda ada untuk model ini supaya petunjuk boleh dikira."
        out["petunjuk"] = PETUNJUK
        return out

    mn, mx = model["min"], model["max"]
    julat = _julat_teks(model, label)
    if modal < mn:
        risiko, asas = "tinggi", "Modal %s kurang daripada julat modal model ini, %s." % (_rm(modal), julat)
    elif mx is None or modal <= mx:
        risiko, asas = "sederhana", "Modal %s berada dalam julat modal model ini, %s." % (_rm(modal), julat)
    else:
        risiko, asas = "rendah", "Modal %s melebihi julat modal model ini, %s." % (_rm(modal), julat)
    sebab_risiko = asas
    if boleh_dipulih is False:
        baharu = _naik(risiko)
        sebab_risiko += " Keputusan ini sukar dipulihkan" + (", jadi tahap dinaikkan." if baharu != risiko else ".")
        risiko = baharu

    if modal >= mn and not perlu_lesen:
        ditangani, sebab_t = "boleh", "Modal mencukupi julat model ini dan tiada keperluan lesen dinyatakan dalam data."
    elif modal >= mn:
        ditangani, sebab_t = "perlu tambah sumber", "Modal mencukupi tetapi lesen atau pendaftaran perlu diuruskan dahulu, dan kosnya mesti disemak sendiri."
    elif modal >= mn * SEPARUH:
        ditangani, sebab_t = "perlu tambah sumber", "Modal kurang daripada minimum %s tetapi sekurang-kurangnya separuh, jadi kekurangan mungkin boleh ditampung dengan sumber tambahan." % _rm(mn)
    else:
        ditangani, sebab_t = "belum", "Modal kurang daripada separuh minimum %s, jadi model ini belum boleh ditangani dengan modal sekarang." % _rm(mn)

    if modal < mn:
        sesuai, sebab_s = "kurang sesuai", "Modal anda di bawah julat model ini, jadi model lain dengan modal lebih kecil patut dibandingkan."
    elif risiko == "tinggi":
        sesuai, sebab_s = "kurang sesuai", "Modal mencukupi tetapi keputusan sukar dipulihkan, jadi risikonya tinggi."
    else:
        sesuai, sebab_s = "sesuai", "Modal anda memadai bagi julat model ini mengikut data semasa."

    if ditangani == "belum" or (sesuai == "kurang sesuai" and modal < mn):
        tindakan = "Bandingkan model dengan modal lebih kecil, atau buat ujian jual kecil dahulu minggu ini."
    elif boleh_dipulih is False:
        tindakan = "Tulis tiga sebab rancangan ini boleh gagal (pre-mortem ringkas) sebelum membuat keputusan."
    elif perlu_lesen:
        tindakan = "Semak syarat lesen di agensi berkaitan minggu ini dan masukkan kosnya ke dalam anggaran modal."
    else:
        tindakan = "Buat ujian jual kecil dahulu untuk menilai sambutan sebenar sebelum berbelanja penuh."
    return {"risiko": {"tahap": risiko, "sebab": sebab_risiko}, "boleh_ditangani": {"tahap": ditangani, "sebab": sebab_t},
            "kesesuaian": {"tahap": sesuai, "sebab": sebab_s}, "tindakan": tindakan, "petunjuk": PETUNJUK}


def teks(hasil):
    """Tiga baris petunjuk dan satu cadangan tindakan untuk paparan selepas jawapan (kod menaip label; model tidak menulisnya).
    Petunjuk bukan jaminan dan bukan nasihat sudah termasuk pada baris terakhir."""
    return "\n".join(["Petunjuk modal anda:",
                      "Risiko: %s. %s" % (hasil["risiko"]["tahap"], hasil["risiko"]["sebab"]),
                      "Boleh ditangani: %s. %s" % (hasil["boleh_ditangani"]["tahap"], hasil["boleh_ditangani"]["sebab"]),
                      "Kesesuaian: %s. %s" % (hasil["kesesuaian"]["tahap"], hasil["kesesuaian"]["sebab"]),
                      "Cadangan tindakan: " + hasil["tindakan"], hasil["petunjuk"]])
