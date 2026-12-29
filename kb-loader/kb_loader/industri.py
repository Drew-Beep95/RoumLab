"""Daftar industri tunggal (industri.json). Semua kod membaca daripada sini: kunci enjin, nama BM dan English, folder kb-data,
fail dokumen 10 dan alias carian. Nama dalam BM dan English dikenali sebagai satu industri yang sama (lihat kunci_daripada)."""
import json, os, re

_FAIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "industri.json")
with open(_FAIL, encoding="utf-8") as _f:
    _DAFTAR = json.load(_f)
INDUSTRI, KUMPULAN = _DAFTAR["industri"], _DAFTAR["kumpulan"]

IDS = {i["no"]: i["kunci"] for i in INDUSTRI}                       # nombor INDUSTRY dalam dokumen 10 -> kunci enjin
NAMES = {i["kunci"]: i["nama_bm"] for i in INDUSTRI}                # nama paparan (BM)
KUMPULAN_NAMES = {k["kunci"]: k["nama_bm"] for k in KUMPULAN}         # 10 industri yang dipaparkan (Faz 2026-12-27)
KUMPULAN_ADA = {k["kunci"]: k["nama_bm"] for k in KUMPULAN if k["ahli"]}  # yang sudah ada maklumat
KUMPULAN_BAGI = {a: k["kunci"] for k in KUMPULAN for a in k["ahli"]}  # bahagian KB -> industri paparan; cara jual tiada di sini
ALIASES = {i["kunci"]: list(i["alias"]) for i in INDUSTRI}          # alias carian (BM dan English)


def _norm(s):
    """Huruf kecil, ruang dirapatkan, sengkang dan garis bawah dianggap ruang (makanan-ringan sama dengan makanan ringan)."""
    return re.sub(r"[\s_-]+", " ", (s or "").strip().lower())


# Bentuk yang diterima sebagai nama industri: kunci, nama folder (BM pendek, contoh fesyen), nama BM penuh, nama English dan nama lama. Alias carian tidak termasuk
# (contoh "kain" ialah kata carian, bukan nama industri).
_NAMA = {}
for _i in INDUSTRI:
    for _v in (_i["kunci"], _i["folder_data"], _i["nama_bm"], _i["nama_en"], *_i["nama_lama"]):
        _NAMA[_norm(_v)] = _i["kunci"]


def kunci_daripada(nilai):
    """Kunci enjin bagi nama industri dalam BM atau English (contoh 'fesyen' dan 'fashion' kedua-duanya 'fashion').
    Pulangkan None jika nilai tidak dikenali."""
    return _NAMA.get(_norm(nilai))


def kumpulan(kunci):
    """Industri paparan bagi satu bahagian KB atau kunci lama ("fragrance" menjadi "beauty"); "" bagi cara jual dan nilai yang tidak dikenali."""
    return KUMPULAN_BAGI.get(kunci) or (kunci if kunci in KUMPULAN_NAMES else "")


def saudara(kunci):
    """Bahagian KB lain dalam industri yang sama."""
    return [a for k in KUMPULAN if kunci in k["ahli"] for a in k["ahli"] if a != kunci]


def folder_data(kunci):
    for i in INDUSTRI:
        if i["kunci"] == kunci:
            return i["folder_data"]
    return None
