"""Pembaca kamus produk (`kamus.json`). Tiada model, tiada rangkaian.
Kamus ini kamus PRODUK sahaja (istilah projek, perkataan nombor dan skala, unit, nama bulan); kamus am Melayu dan Inggeris tidak dibina.
Skop bahasa: Melayu, Inggeris dan rojak. Pemahaman rojak yang lebih dalam kekal kerja model di Peringkat B.
Setiap entri: kata, bahasa, jenis, ejaan_sah, varian, makna (kata sendiri) dan sumber. Entri tertentu ada medan tambahan: `nilai` dan
`peranan` (perkataan nombor) atau `kecuali_nasihat` (istilah sah yang mengandungi kata nasihat).
Satu fakta satu tempat (peraturan 9): label status, nama industri dan nama medan TIDAK ditaip dalam fail kamus. `entri()` mengambilnya
daripada kod (`app/kb.py`, `app/style.py`, `app/projection.py`); fail kamus hanya menyimpan makna ringkasnya (`makna_terbitan`).
Jadual alias kategori kb-data dan senarai `BUKAN_ALIAS` tinggal di sini sahaja; `app/kbdata.py` dan `app/build_page.py` membacanya
daripada modul ini, tiada salinan kedua."""
import json, os, re
from functools import lru_cache

FAIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kamus.json")
BAHASA = ("melayu", "inggeris", "rojak")
MEDAN_WAJIB = ("kata", "bahasa", "jenis", "ejaan_sah", "varian", "makna", "sumber")
PERANAN = ("asas", "puluh", "belas", "ratus", "skala", "skala_se")


def sahkan(data):
    """Sahkan bentuk kamus; ValueError dengan mesej jelas jika rosak. Pulang `data` yang sama."""
    if not isinstance(data, dict):
        raise ValueError("kamus bukan objek")
    for kunci in ("entri", "makna_terbitan", "alias_kategori", "alias_kategori_kos", "bukan_alias", "frasa_basi",
                  "kata_kunci_topik", "kata_kerja_kira", "kata_kerja_kira_berpaut", "penanda_penerangan", "kata_tanpa_label"):
        if kunci not in data:
            raise ValueError("kamus tiada bahagian: " + kunci)
    for topik, kata in data["kata_kunci_topik"].items():
        if not isinstance(kata, list) or not kata or any(not isinstance(k, str) or not k.strip() for k in kata):
            raise ValueError("kata kunci topik %r mesti senarai teks yang tidak kosong" % (topik,))
    for kunci in ("kata_kerja_kira", "kata_kerja_kira_berpaut", "penanda_penerangan", "kata_tanpa_label"):
        if not isinstance(data[kunci], list) or any(not isinstance(k, str) or not k.strip() for k in data[kunci]):
            raise ValueError("bahagian %s mesti senarai teks yang tidak kosong" % kunci)
    ada = set()
    for e in data["entri"]:
        for m in MEDAN_WAJIB:
            if m not in e:
                raise ValueError("entri %r tiada medan %s" % (e.get("kata"), m))
        if e["bahasa"] not in BAHASA:
            raise ValueError("bahasa tidak sah untuk %r: %r" % (e["kata"], e["bahasa"]))
        if not e["kata"].strip() or not e["makna"].strip() or not e["jenis"].strip() or not e["sumber"].strip():
            raise ValueError("entri %r ada medan kosong" % (e["kata"],))
        if e["kata"] not in e["ejaan_sah"]:
            raise ValueError("ejaan_sah entri %r mesti memuatkan kata itu" % (e["kata"],))
        if set(e["varian"]) & set(e["ejaan_sah"]):
            raise ValueError("varian entri %r bertindih dengan ejaan_sah" % (e["kata"],))
        kunci = (e["kata"].casefold(), e["bahasa"])
        if kunci in ada:
            raise ValueError("entri berganda: %r (%s)" % (e["kata"], e["bahasa"]))
        ada.add(kunci)
        if "peranan" in e and (e["peranan"] not in PERANAN or not isinstance(e.get("nilai"), (int, float))):
            raise ValueError("peranan atau nilai tidak sah untuk %r" % (e["kata"],))
    return data


def _baca(path=FAIL):
    with open(path, encoding="utf-8") as f:
        return sahkan(json.load(f))


_DATA = _baca()
# Jadual alias dimiliki kamus; nama lama dikekalkan supaya rujukan jelas. Objek yang sama, bukan salinan.
CATEGORY_ALIASES = _DATA["alias_kategori"]
CATEGORY_ALIASES_COST = _DATA["alias_kategori_kos"]
BUKAN_ALIAS = _DATA["bukan_alias"]


def kata_kunci_topik():
    """Kata kunci setiap topik pengiraan: {kunci topik: [frasa]}. Satu tempat; `app/kira.py` memilih topik daripadanya."""
    return {t: list(k) for t, k in _DATA["kata_kunci_topik"].items()}


def kata_kerja_kira():
    """Frasa yang menunjukkan pengguna minta dikira (contoh "kirakan"), dipakai bila soalan tiada nombor."""
    return list(_DATA["kata_kerja_kira"])


def kata_kerja_kira_berpaut():
    """Kata kerja mengira yang cukup kuat untuk memilih topik berpaut (contoh "kira", "sediakan"); lebih luas daripada `kata_kerja_kira` kerana topik
    berpaut menuntut niat yang jelas."""
    return list(_DATA["kata_kerja_kira_berpaut"])


def penanda_penerangan():
    """Penanda soalan penerangan (contoh "cara", "terangkan", "apa itu"): kata kerja mengira dalam soalan begini ialah topik perbualan, bukan arahan mengira."""
    return list(_DATA["penanda_penerangan"])


def kata_tanpa_label():
    """Perkataan sambung yang bukan label nombor (contoh "dan", "untuk"): petikan yang hanya ada perkataan ini tidak menunjukkan peranan nombor."""
    return list(_DATA["kata_tanpa_label"])


def frasa_basi():
    """Senarai frasa basi: pasangan (frasa, ganti). `ganti` None bermaksud tiada gantian mekanikal, hanya ditanda."""
    return [(f["frasa"], f.get("ganti")) for f in _DATA["frasa_basi"]]


@lru_cache(maxsize=1)
def _terbitan():
    """Entri yang diambil daripada kod (label status, nama industri, nama medan); maknanya daripada `makna_terbitan`."""
    from .. import kb, projection, style  # ditangguh ke masa panggilan supaya tiada import bulat
    makna = _DATA["makna_terbitan"]
    sumber = "kod: "
    out = []

    def tambah(kata, jenis, bahasa, teks, asal, **lain):
        e = {"kata": kata, "bahasa": bahasa, "jenis": jenis, "ejaan_sah": [kata], "varian": [], "makna": teks, "sumber": sumber + asal}
        e.update(lain)
        out.append(e)
    for kod, label in kb.STATUS_LABEL.items():
        tambah(label, "label status", "melayu", makna["status"][kod], "app/kb.py STATUS_LABEL", kod=kod)
    tambah(style.NO_DATA_LABEL, "label status", "melayu", makna["status"]["no_data"], "app/style.py NO_DATA_LABEL", kod="no_data")
    for kod, nama in kb.INDUSTRY_NAMES.items():
        tambah(nama, "nama industri", "melayu", makna["industri"][kod], "app/kb.py INDUSTRY_NAMES", kod=kod)
    for medan in projection.KNOWN_FIELDS:
        tambah(medan, "nama medan", "inggeris", projection.FIELD_LABELS.get(medan) or makna["medan"][medan], "app/projection.py")
    return tuple(out)


def entri():
    """Semua entri: entri fail kamus dahulu, kemudian entri terbitan kod."""
    return list(_DATA["entri"]) + list(_terbitan())


def bentuk(e):
    """Semua bentuk yang sah bagi satu entri: kata, ejaan sah dan varian."""
    return list(dict.fromkeys([e["kata"]] + list(e["ejaan_sah"]) + list(e["varian"])))


def jenis(nama):
    """Entri fail kamus bagi satu jenis perkataan (contoh "kata skala", "unit wang")."""
    return [e for e in _DATA["entri"] if e["jenis"] == nama]


def _norm(kata):
    return re.sub(r"\s+", " ", str(kata or "").strip()).casefold()


def cari(kata):
    """Senarai entri yang memuatkan `kata` (peka kepada ejaan, tidak peka huruf besar kecil). Kosong jika tiada."""
    n = _norm(kata)
    return [e for e in entri() if any(_norm(b) == n for b in bentuk(e))]


def nama_bulan(bahasa="melayu"):
    """Nama bulan mengikut susunan bulan 1 hingga 12."""
    return [e["kata"] for e in sorted(jenis("nama bulan"), key=lambda e: e["nilai"]) if e["bahasa"] == bahasa]


def nama_medan():
    """Nama medan unjuran yang dikenali (daripada `projection.KNOWN_FIELDS`)."""
    return [e["kata"] for e in _terbitan() if e["jenis"] == "nama medan"]


def kuasa_sepasang(kata):
    """Pulang kata bagi `\\s+` fleksibel dalam corak (ruang dalam frasa dipadan satu ruang atau lebih)."""
    return re.escape(kata).replace(r"\ ", r"\s+")


@lru_cache(maxsize=1)
def corak_kecuali_nasihat():
    """Corak (compiled) bagi istilah sah yang mengandungi kata nasihat (contoh "pemegang saham"). `safety.check_advice` membuang
    padanan ini sebelum menyemak kata nasihat; senarai kata nasihat itu sendiri kekal peraturan kandungan dalam `safety.py`."""
    frasa = sorted({b for e in _DATA["entri"] if e.get("kecuali_nasihat") for b in bentuk(e)}, key=len, reverse=True)
    if not frasa:
        return None
    return re.compile(r"\b(?:" + "|".join(kuasa_sepasang(f) for f in frasa) + r")\b", re.I)
