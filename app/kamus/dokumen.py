"""Semakan dokumen (guna (a) kamus produk; asas ujian ejaan peraturan 9). Kod sahaja, tiada model.
`semak(teks)` membuat dua perkara dan tidak lebih:
1. Membaiki yang MEKANIKAL: sengkang em atau en (guna semula `style.strip_dashes` dan `style.has_dash`, tidak ditulis semula) dan frasa
   basi yang ada gantian tetap dalam kamus. Kod markdown (blok berpagar dan kod sebaris) tidak disentuh; baris yang bermula dengan
   penanda senarai kekal penandanya.
2. MENANDA untuk disemak (tidak pernah membaiki): perkataan yang berbeza satu huruf daripada perkataan kamus (kemungkinan salah eja),
   nama medan yang berbeza satu huruf daripada nama medan sebenar, perkataan sama berturut-turut, dan frasa basi tanpa gantian.
Kamus produk kecil, jadi hanya salah eja bagi perkataan dalam kamus yang dapat ditangkap; ejaan Bahasa Melayu am bukan skopnya
(kamus am belum dibina). Perkataan sah yang kebetulan berbeza satu huruf daripada perkataan kamus (contoh "cadangan" dan "cawangan")
dielakkan dengan KORPUS: bila pemanggil memberi korpus (`kumpul_korpus` atas semua dokumen), perkataan yang muncul `AMBANG_KORPUS` kali
atau lebih dianggap sah dan tidak ditanda; salah eja biasanya jarang muncul. Tanda bukan keputusan: manusia atau Penyemak memutuskan."""
import re
from collections import Counter
from dataclasses import dataclass, field
from .. import style
from . import baca

_FENCE = re.compile(r"^\s*(```|~~~)")
_BULLET = re.compile(r"^(\s*(?:[-*+]|\d+[.)])\s+)")
_KOD_SEBARIS = re.compile(r"(`[^`\n]*`)")
_PERKATAAN = re.compile(r"[A-Za-z_][A-Za-z_]*")
_BERGANDA = re.compile(r"\b([A-Za-z]{2,})\s+\1\b(?!-)", re.I)
AMBANG_KORPUS = 3  # perkataan yang muncul sekurang-kurangnya sebanyak ini dalam korpus dianggap sah
MIN_PANJANG = 8  # perkataan lebih pendek tidak dibanding: kamus kecil dan perkataan pendek terlalu banyak berbeza satu huruf (bukan, bulan)


@dataclass
class Tanda:
    baris: int
    perkataan: str
    sebab: str
    cadangan: str = None


@dataclass
class Hasil:
    teks: str
    dibaiki: list = field(default_factory=list)  # (baris, jenis, asal, ganti)
    disemak: list = field(default_factory=list)  # Tanda


def _jarak_satu(a, b):
    """Benar jika a dan b berbeza tepat satu huruf (ganti, tambah atau buang). Sama tepat ialah Salah."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    pendek, panjang = (a, b) if len(a) < len(b) else (b, a)
    return any(panjang[:i] + panjang[i + 1:] == pendek for i in range(len(panjang)))


def _bentuk_kamus():
    """({bentuk huruf kecil: kata kamus}, {nama medan}). Entri berbilang perkataan menyumbang setiap perkataannya yang cukup panjang."""
    kata = {}
    for e in baca.entri():
        if e["jenis"] == "nama medan":
            continue
        for b in baca.bentuk(e):
            for w in re.findall(r"[A-Za-z]+", b) if " " in b.strip() else [b]:
                w = w.casefold()
                if len(w) >= MIN_PANJANG and w.isalpha():
                    kata.setdefault(w, e["kata"])
    return kata, set(baca.nama_medan())


def _bahagian_prosa(baris):
    """Pecah baris kepada bahagian (teks, ialah_prosa); kod sebaris bukan prosa."""
    return [(p, not p.startswith("`")) for p in _KOD_SEBARIS.split(baris) if p]


def kumpul_korpus(*teks):
    """Kiraan perkataan (huruf kecil) merentas beberapa teks; untuk `semak(teks, korpus)`. Kod markdown tidak dikira."""
    c = Counter()
    for t in teks:
        for baris in str(t).split("\n"):
            for bahagian, prosa in _bahagian_prosa(baris):
                if prosa:
                    c.update(w.casefold() for w in re.findall(r"[A-Za-z]+", bahagian))
    return c


def semak(teks, korpus=None):
    """Semak satu dokumen (teks). Pulang `Hasil`: teks yang sudah dibaiki secara mekanikal, senarai pembaikan dan senarai tanda semak.
    `korpus` (keluaran `kumpul_korpus`) menyisihkan perkataan sah yang lazim daripada tanda salah eja."""
    kata, medan = _bentuk_kamus()
    korpus = korpus or {}
    basi = baca.frasa_basi()
    hasil = Hasil(teks="")
    dalam_pagar = False
    keluar = []
    for no, baris in enumerate(str(teks).split("\n"), 1):
        if _FENCE.match(baris):
            dalam_pagar = not dalam_pagar
            keluar.append(baris)
            continue
        if dalam_pagar:
            keluar.append(baris)
            continue
        awalan = ""
        m = _BULLET.match(baris)
        if m:
            awalan, baris = m.group(1), baris[m.end():]
        baru = []
        for bahagian, prosa in _bahagian_prosa(baris):
            if prosa:
                if style.has_dash(bahagian):
                    ganti = style.strip_dashes(bahagian)
                    hasil.dibaiki.append((no, "sengkang", bahagian.strip(), ganti.strip()))
                    bahagian = ganti
                for frasa, ganti in basi:
                    if frasa in bahagian:
                        if ganti is None:
                            hasil.disemak.append(Tanda(no, frasa, "frasa basi tanpa gantian tetap"))
                        else:
                            hasil.dibaiki.append((no, "frasa basi", frasa, ganti))
                            bahagian = bahagian.replace(frasa, ganti)
            baru.append(bahagian)
        baris = "".join(baru)
        for bahagian, prosa in _bahagian_prosa(baris):
            if not prosa:
                continue
            for w in _PERKATAAN.findall(bahagian):
                kecil = w.casefold()
                if "_" in w:
                    if w not in medan:
                        dekat = [f for f in medan if _jarak_satu(kecil, f)]
                        if dekat:
                            hasil.disemak.append(Tanda(no, w, "nama medan berbeza satu huruf daripada nama medan sebenar", dekat[0]))
                    continue
                if len(kecil) >= MIN_PANJANG and kecil not in kata and korpus.get(kecil, 0) < AMBANG_KORPUS:
                    dekat = [k for k in kata if k[0] == kecil[0] and _jarak_satu(kecil, k)]
                    if dekat:
                        hasil.disemak.append(Tanda(no, w, "berbeza satu huruf daripada perkataan kamus: mungkin salah eja", kata[dekat[0]]))
            for m in _BERGANDA.finditer(bahagian):
                hasil.disemak.append(Tanda(no, m.group(0), "perkataan sama berturut-turut"))
        keluar.append(awalan + baris)
    hasil.teks = "\n".join(keluar)
    return hasil
