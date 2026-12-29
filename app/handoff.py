"""Serah tugas antara agent jabatan (langkah 2). Tanpa model, tanpa rangkaian, tanpa kos token.
Dokumen 12 ialah sumber tunggal: jadual A.1 (jenis isu dan pemegang), tiga baris serah A.8, aras A.9 dan titik B.1 dibaca melalui
app.portal, app.build_command_room dan app.dept_agents; tiada teks jadual disalin ke sini. Matriks jabatan ke jabatan diterbitkan oleh kod.
Penghala menjawab pemegang tunggal atau naik kepada Faz (A.1, A.2). Penjawab boleh ditukar: PenjawabPalsu untuk ujian, dan penjawab model
(Peringkat B) hanya perlu ada kaedah jawab(definisi_jabatan, serah). Hasil penjawab sentiasa disemak sebelum diterima."""
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional, Protocol

from . import portal, dept_agents
from .build_command_room import parse_depts, DOC12

# Perkataan terlalu umum untuk membezakan jenis isu dalam jadual A.1 (perkataan kurang empat huruf sudah diabaikan).
STOP = {"atau", "dengan", "yang", "tidak", "isu", "dari"}
SENGKANG = re.compile("[" + chr(0x2013) + chr(0x2014) + "]")
SEBAB_TIDAK_PASTI = "tidak pasti, naik kepada Faz"


@dataclass(frozen=True)
class Serah:
    """Serah tugas. Tiga baris A.8: sudah_dibuat, belum_dibuat, perlu_faz_putuskan. dari_jabatan dan kepada_jabatan ialah id jabatan.
    naik_kepada_faz ialah penanda naik; kritikal mengikut A.3; aras 1 hingga 3 mengikut A.9 atau None."""
    dari_jabatan: str
    kepada_jabatan: str
    tugas: str
    aras: Optional[int]
    sudah_dibuat: str
    belum_dibuat: str
    perlu_faz_putuskan: str
    naik_kepada_faz: bool = False
    kritikal: bool = False


@dataclass(frozen=True)
class Keputusan:
    """Keputusan penghala. pemegang_id ialah None bila tidak pasti (naik kepada Faz)."""
    pemegang_id: Optional[str]
    jenis: str
    naik_kepada_faz: bool
    kritikal: bool
    sebab: str


@dataclass(frozen=True)
class Hasil:
    serah: Serah
    jawapan: str
    naik_kepada_faz: bool
    sebab: str


class Penjawab(Protocol):
    def jawab(self, definisi_jabatan: str, serah: Serah) -> str: ...


class PenjawabPalsu:
    """Deterministik: teks tetap, tiada angka atau fakta luar, kos token 0."""
    kos_token = 0

    def __init__(self, path=DOC12):
        self.nama = {d["id"]: d["name"] for d in _depts(path)}

    def jawab(self, definisi_jabatan, serah):
        return "[PALSU] %s menerima tugas: %s" % (self.nama[serah.kepada_jabatan], serah.tugas)


@lru_cache(maxsize=None)
def _depts(path=DOC12):
    return tuple(parse_depts(path))


def _names(path=DOC12):
    return {d["name"]: d["id"] for d in _depts(path)}


@lru_cache(maxsize=None)
def _issues(path=DOC12):
    return tuple(portal.parse_issues(path, _names(path)))


@lru_cache(maxsize=None)
def _flows(path=DOC12):
    return tuple(portal.parse_flows(path, _names(path)))


@lru_cache(maxsize=None)
def _definisi(path=DOC12):
    return dept_agents.build_all(path)


def _words(teks):
    return {w for w in re.findall(r"[a-z0-9]+", teks.lower()) if len(w) >= 4 and w not in STOP}


@lru_cache(maxsize=None)
def _pembeza(path=DOC12):
    """{perkataan: baris A.1}, hanya perkataan yang dimiliki baris satu pemegang (perkataan dikongsi pemegang berbeza tidak membezakan)."""
    pemegang, baris = {}, {}
    for i in _issues(path):
        for w in _words(i["jenis"]):
            pemegang.setdefault(w, set()).add(i["pemegang_id"])
            baris.setdefault(w, []).append(i)
    return {w: baris[w] for w, p in pemegang.items() if len(p) == 1}


def halakan_isu(teks_isu, path=DOC12):
    """Pemegang tunggal daripada padanan perkataan dengan jenis isu A.1; tiada padanan atau lebih daripada satu pemegang: naik kepada Faz.
    Kata kunci risiko (portal.KATA_KUNCI) atau lajur naik A.1 (serta-merta, sentiasa) menaikkan isu kepada Faz sebagai Kritikal."""
    kena = portal.kata_terkena(teks_isu)
    pembeza = _pembeza(path)
    baris = {}
    for w in _words(teks_isu) & set(pembeza):
        for i in pembeza[w]:
            baris[i["jenis"]] = i
    pemegang = {i["pemegang_id"] for i in baris.values()}
    if len(pemegang) != 1:
        sebab = SEBAB_TIDAK_PASTI + (" (lebih daripada satu pemegang)" if pemegang else " (tiada padanan jadual A.1)")
        return Keputusan(None, "", True, bool(kena), sebab)
    jenis = next(iter(baris.values()))
    naik = [i for i in baris.values() if i["serta_merta"] or "sentiasa" in i["naik"].lower()]
    kritikal = bool(kena) or any(i["serta_merta"] for i in baris.values())
    return Keputusan(jenis["pemegang_id"], "; ".join(sorted(baris)), bool(naik) or kritikal, kritikal, "pemegang tunggal mengikut A.1")


def halakan_aliran(titik, aliran="B.1", path=DOC12):
    """Id jabatan pemilik titik (nombor titik) dalam aliran B.1."""
    for f in _flows(path):
        if f["id"] == aliran:
            for t in f["titik"]:
                if t["no"] == titik:
                    return t["pemilik_id"]
            raise ValueError("Aliran %s tiada titik %s" % (aliran, titik))
    raise ValueError("Tiada aliran " + str(aliran))


def matriks_serah(path=DOC12):
    """{(dari, kepada): sumber}. A.1: mana-mana jabatan boleh menyerah isu kepada pemegangnya; B.1: pemilik titik ke pemilik titik berikutnya."""
    ids = [d["id"] for d in _depts(path)]
    m = {}
    for i in _issues(path):
        for d in ids:
            if d != i["pemegang_id"]:
                m.setdefault((d, i["pemegang_id"]), set()).add("A.1")
    for f in _flows(path):
        for a, b in zip(f["titik"], f["titik"][1:]):
            m.setdefault((a["pemilik_id"], b["pemilik_id"]), set()).add(f["id"])
    return {k: sorted(v) for k, v in m.items()}


def semak_serah(serah, path=DOC12):
    """Tolak (ValueError) serah yang melanggar peraturan. Pulang serah jika sah."""
    ids = {d["id"] for d in _depts(path)}
    for medan in ("dari_jabatan", "kepada_jabatan"):
        if getattr(serah, medan) not in ids:
            raise ValueError("Jabatan tidak dikenali dalam %s: %r" % (medan, getattr(serah, medan)))
    baris = [("sudah_dibuat", serah.sudah_dibuat), ("belum_dibuat", serah.belum_dibuat), ("perlu_faz_putuskan", serah.perlu_faz_putuskan)]
    for nama, nilai in baris:
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Serah mesti ada tiga baris A.8; kosong: " + nama)
    if serah.aras is not None and serah.aras not in (1, 2, 3):
        raise ValueError("Aras mesti 1 hingga 3 atau None: %r" % (serah.aras,))
    semua = [("tugas", serah.tugas)] + baris
    for nama, nilai in semua:
        if SENGKANG.search(nilai):
            raise ValueError("Tanda sengkang em atau en tidak dibenarkan dalam " + nama)
        dept_agents.check_text("serah " + nama, nilai)
    if serah.aras == 3 and not serah.naik_kepada_faz:
        raise ValueError("Aras 3 mesti naik kepada Faz (A.9)")
    if serah.kritikal and not serah.naik_kepada_faz:
        raise ValueError("Isu Kritikal mesti naik kepada Faz serta-merta (A.3)")
    kena = [k for _, nilai in semua for k in portal.kata_terkena(nilai)]
    if kena and not serah.naik_kepada_faz:
        raise ValueError("Permintaan menyentuh peraturan tetap (%s): berhenti dan naik kepada Faz (peraturan 8)" % ", ".join(sorted(set(kena))))
    return serah


def _semak_jawapan(nama, jawapan):
    if not isinstance(jawapan, str) or not jawapan.strip():
        raise ValueError("Jawapan penjawab kosong: " + nama)
    if SENGKANG.search(jawapan):
        raise ValueError("Jawapan penjawab mengandungi sengkang em atau en: " + nama)
    dept_agents.check_text("jawapan " + nama, jawapan)


def jalankan_serah(serah, penjawab, path=DOC12):
    """Semak serah, muatkan definisi jabatan penerima, panggil penjawab, semak output; pulang Hasil."""
    semak_serah(serah, path)
    definisi = _definisi(path).get(serah.kepada_jabatan)
    if definisi is None:
        raise ValueError("Jabatan %s tiada definisi agent" % serah.kepada_jabatan)
    jawapan = penjawab.jawab(definisi, serah)
    _semak_jawapan(serah.kepada_jabatan, jawapan)
    naik = serah.naik_kepada_faz or serah.aras == 3 or serah.kritikal
    return Hasil(serah, jawapan, naik, "aras 3, kritikal atau ditanda naik: tunggu Faz" if naik else "tiada penaikan")


def rantai_soalan_b1(penjawab, path=DOC12):
    """Lapan titik B.1 mengikut urutan sebagai rantai serah antara pemilik titik. Titik pertama bermula pada pemiliknya sendiri
    (soalan datang daripada pengguna, bukan jabatan). Pulang senarai Hasil, satu bagi setiap titik."""
    b1 = next((f for f in _flows(path) if f["id"] == "B.1"), None)
    if b1 is None or not b1["titik"]:
        raise ValueError("Dokumen 12 tiada B.1")
    hasil, dari = [], b1["titik"][0]["pemilik_id"]
    for t in b1["titik"]:
        tugas = "Titik B.1 no %d: %s" % (t["no"], t["titik"])
        serah = Serah(dari, t["pemilik_id"], tugas, None, "Titik terdahulu dalam rantai sudah diserahkan.",
                      "Titik ini belum disemak.", "Tiada keputusan diperlukan daripada Faz.", naik_kepada_faz=bool(portal.kata_terkena(tugas)))
        hasil.append(jalankan_serah(serah, penjawab, path))
        dari = t["pemilik_id"]
    return hasil
