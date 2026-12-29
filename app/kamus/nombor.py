"""Pengecam nombor am dan "kad identiti nombor" (keputusan Faz 2026-10-24). Kod sahaja, tiada model, tiada rangkaian.
Satu pengimbas menggantikan corak berasingan dalam pintu angka (`evidence`), ekstraksi unjuran (`projection`), nilai carta (`analysis_b`)
dan semakan sumber (`validation`). Perkataan nombor, skala, unit wang, unit masa dan nama bulan datang daripada kamus (`kamus.json`).
Kad nombor `Kad` ada lima medan identiti:
  nilai   : nilai selepas skala (Decimal), contoh "5 juta" ialah 5000000; julat menyimpan nilai kedua dalam `nilai_hingga`
  jenis   : wang, bilangan, peratus, tahun, tarikh atau tempoh; None bila kod tidak pasti
  tentang : nama medan sedia ada (contoh unit_price); None bila tidak diketahui
  dari    : rekod_kb, dimasukkan_pengguna, dikira_kod atau tidak_diketahui
  status  : kod status sedia ada (sourced, estimate, stale, user_entered); None bila tiada
KOD TIDAK MENEKA: nombor yang dikesan daripada teks bebas bermula dengan dari tidak_diketahui, jenis hanya diisi bila ada petunjuk jelas
(awalan atau unit wang, peratus, unit masa, kata bilangan, tarikh) dan tentang hanya diisi oleh pemanggil yang tahu (contoh ekstraksi
unjuran yang sudah disahkan). Kad tanpa asal tidak boleh dipaparkan sebagai fakta (`boleh_fakta`).
Dua mod imbasan: "semua" (setiap nombor, untuk ekstraksi) dan "pintu" (hanya corak kewangan yang jelas, untuk pintu angka). Pintu menutup:
awalan RM, USD, MYR, $, S$ dan US$; unit wang dan peratus (500 ringgit, 10 %); skala (5 juta, 3 million, seribu); "5 k" berjarak;
"1.5m" dan "2.5k" berperpuluhan; angka dieja dengan skala atau unit (empat ratus ribu, twenty five percent). Pintu sengaja ketat (keputusan
Faz): "5 juta pengguna" turut ditangkap. Bilangan tanpa skala seperti "40 pesaing", tahun, tarikh dan tempoh dibiarkan sehingga diukur
di Peringkat B, dan "5k" melekat tanpa awalan wang dibiarkan kerana boleh bermaksud bahagian (nombor itu ada dalam mod "semua" dengan
jenis None)."""
import re
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import lru_cache
from . import baca
from ..kb import STATUS_LABEL
from ..record import NO_DATA

JENIS = ("wang", "bilangan", "peratus", "tahun", "tarikh", "tempoh")
DARI = ("rekod_kb", "dimasukkan_pengguna", "dikira_kod", "tidak_diketahui")
STATUS = tuple(STATUS_LABEL)

_INT = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+|,\d{1,2}(?!\d))?"  # 1,200 | 1200.50 | 13,5 (koma perpuluhan Eropah)
_PFX = r"(?:US\$|S\$|\$|RM|USD|MYR)"


@dataclass(frozen=True)
class Kad:
    teks: str
    mula: int
    akhir: int
    nilai: Decimal = None
    jenis: str = None
    tentang: str = None
    dari: str = "tidak_diketahui"
    status: str = None
    nilai_hingga: Decimal = None
    tangkap_pintu: bool = False

    @property
    def asal_tidak_diketahui(self):
        return self.dari == "tidak_diketahui"

    @property
    def boleh_fakta(self):
        """Boleh dipaparkan sebagai fakta hanya bila asal dan status diketahui. Kod tidak meneka asal nombor daripada teks bebas."""
        return self.dari != "tidak_diketahui" and self.status in STATUS

    def tandai(self, **ubah):
        """Salinan kad dengan medan identiti yang disahkan (tentang, dari, status, jenis). ValueError jika nilainya tidak dikenali."""
        if ubah.get("jenis") is not None and ubah["jenis"] not in JENIS:
            raise ValueError("jenis tidak dikenali: %r" % (ubah["jenis"],))
        if "dari" in ubah and ubah["dari"] not in DARI:
            raise ValueError("dari tidak dikenali: %r" % (ubah["dari"],))
        if ubah.get("status") is not None and ubah["status"] not in STATUS:
            raise ValueError("status tidak dikenali: %r" % (ubah["status"],))
        if ubah.get("tentang") is not None and ubah["tentang"] not in baca.nama_medan():
            raise ValueError("tentang bukan nama medan sedia ada: %r" % (ubah["tentang"],))
        return replace(self, **ubah)


def _alt(kata):
    return "|".join(baca.kuasa_sepasang(k) for k in sorted(set(kata), key=len, reverse=True))


def _akhir(sfx=""):
    """Hujung nombor: skala (satu ruang pilihan), k melekat atau berjarak, m atau bn melekat; kemudian unit wang atau peratus.
    `sfx` membezakan nama kumpulan bagi nombor kedua dalam julat."""
    return (r"(?:\s?(?P<sk%(s)s>%(skala)s)\b|(?P<kt%(s)s>[kK])\b|\s(?P<ks%(s)s>[kK])\b|(?P<sm%(s)s>[mM]|bn)\b)?"
            r"(?:\s?(?P<un%(s)s>%(unit)s)\b|\s?(?P<pc%(s)s>%%))?")


class _Corak:
    """Corak imbasan dibina daripada kamus sekali sahaja."""
    def __init__(self):
        def bentuk_jenis(*jenis):
            return {b.casefold() for j in jenis for e in baca.jenis(j) for b in baca.bentuk(e)}
        self.kata_nombor = {}
        for e in baca.jenis("kata bilangan") + baca.jenis("kata skala"):
            for b in baca.bentuk(e):
                self.kata_nombor[b.casefold()] = e
        self.skala = {b.casefold(): Decimal(str(e["nilai"])) for e in baca.jenis("kata skala") if e["peranan"] == "skala"
                      for b in baca.bentuk(e)}
        self.bulan = {b.casefold(): e["nilai"] for e in baca.jenis("nama bulan") for b in baca.bentuk(e)}
        self.unit_wang = bentuk_jenis("unit wang")
        self.unit_peratus = bentuk_jenis("unit peratus")
        self.unit_masa = bentuk_jenis("unit masa")
        self.unit_bilangan = bentuk_jenis("unit bilangan")
        skala = _alt(self.skala)
        unit = _alt(self.unit_wang | self.unit_peratus)
        ms = _alt(b for e in self.kata_nombor.values() if e["bahasa"] == "melayu" for b in baca.bentuk(e))
        en = _alt(b for e in self.kata_nombor.values() if e["bahasa"] == "inggeris" for b in baca.bentuk(e))
        akhir = lambda sfx="": _akhir(sfx) % {"s": sfx, "skala": skala, "unit": unit}
        bulan = _alt(self.bulan)
        self.tarikh = re.compile(
            r"(?<![\w.,\-])(?:(?:19|20)\d{2}-(?:0[1-9]|1[0-2])(?:-(?:0[1-9]|[12]\d|3[01]))?(?![\d\-])"
            r"|\d{1,2}/\d{1,2}/(?:19|20)\d{2}"
            r"|(?:\d{1,2}\s+)?(?:" + bulan + r")\s+(?:19|20)\d{2}\b"
            r"|\d{1,2}:\d{2}(?::\d{2})?"
            r"|\d{1,2}\.\d{2}\s?(?:pagi|petang|malam|am|pm)\b)", re.I)
        self.pfx = re.compile(
            r"(?<![A-Za-z$])(?P<pfx>" + _PFX + r")\s?(?P<num>" + _INT + r")" + akhir() +
            r"(?P<rng>\s+hingga\s+(?:" + _PFX + r"\s?)?(?P<num2>" + _INT + r")" + akhir("2") + r")?(?P<plus>\+)?", re.I)
        self.bare = re.compile(r"(?<![\w.,])(?P<num>" + _INT + r")" + akhir(), re.I)
        sambung_ms = r"(?:\s+(?:dan\s+)?(?:" + ms + r")\b)*"
        sambung_en = r"(?:[\s\-]+(?:and\s+)?(?:" + en + r")\b)*"
        unit_eja = r"(?:\s+(?P<un>" + unit + r")\b)?"
        self.eja_ms = re.compile(r"(?<![A-Za-z])(?P<seq>(?:" + ms + r")\b" + sambung_ms + r")(?!-?\w)" + unit_eja, re.I)
        self.eja_en = re.compile(r"(?<![A-Za-z\-])(?P<seq>(?:" + en + r")\b" + sambung_en + r")(?!-?\w)" + unit_eja, re.I)


@lru_cache(maxsize=1)
def _corak():
    return _Corak()


def _perpuluhan(s):
    """Nilai angka ditaip: "1,200.50" (ribuan), "13,5" (koma perpuluhan Eropah), "1200.50"."""
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", s):
        return Decimal(s.replace(",", ""))
    if re.fullmatch(r"\d+,\d{1,2}", s):
        return Decimal(s.replace(",", "."))
    return Decimal(s.replace(",", ""))


def nilai_eja(token_list, c, longgar=False):
    """Nilai angka dieja daripada senarai perkataan (Melayu atau Inggeris) mengikut peranan dalam kamus. None jika tiada asas nombor.
    `longgar` menerima urutan tanpa asas nombor ("bilion ringgit" ialah satu bilion, "puluh ringgit" ialah sepuluh) bila pemanggil tahu ada
    unit wang atau peratus selepasnya; pintu angka sedia ada dahulu menangkap bentuk ini, jadi ia kekal ditangkap."""
    total, semasa, akhir, ada_asas = Decimal(0), Decimal(0), Decimal(0), False
    for t in token_list:
        e = c.kata_nombor.get(t.casefold())
        if e is None:
            continue  # "dan" atau "and"
        n, p = Decimal(str(e["nilai"])), e["peranan"]
        if p == "asas":
            akhir = n
            semasa += n
            ada_asas = True
        elif p == "puluh":
            if akhir == 0 and longgar:
                akhir, semasa = Decimal(1), semasa + 1
                ada_asas = True
            semasa += akhir * (n - 1)
            akhir = akhir * n
        elif p == "belas":
            semasa += n
            akhir += n
        elif p == "ratus":
            if akhir == 0:
                akhir, semasa = Decimal(1), semasa + 1
                ada_asas = True
            semasa += akhir * (n - 1)
            akhir = akhir * n
        elif p == "skala_se":
            total += n
            ada_asas = True
            akhir = Decimal(0)
        else:  # skala
            ada_asas = ada_asas or longgar
            if semasa == 0 and total > 0:
                total *= n
            else:
                total += (semasa if semasa else Decimal(1)) * n
            semasa, akhir = Decimal(0), Decimal(0)
    return (total + semasa) if ada_asas else None


def _jenis(teks, mula, akhir, c, pfx, unit, pc, mungkin_tahun):
    """Jenis hanya bila ada petunjuk jelas; selainnya None (kod tidak meneka)."""
    if pc or (unit and unit.casefold() in c.unit_peratus):
        return "peratus"
    if pfx or (unit and unit.casefold() in c.unit_wang):
        return "wang"
    m = re.match(r"\s+([A-Za-z]+)", teks[akhir:])
    if m:
        kata = m.group(1).casefold()
        if kata in c.unit_masa:
            return "tempoh"
        if kata in c.unit_bilangan:
            return "bilangan"
    if mungkin_tahun:
        m = re.search(r"([A-Za-z]+)\s*$", teks[:mula])
        if m and m.group(1).casefold() in ("tahun", "year"):
            return "tahun"
    return None


def _skala(g, c, sfx=""):
    """Pengganda skala bagi satu nombor: kata skala, k (seribu), m (sejuta) atau bn (sebilion); 1 jika tiada."""
    if g.get("sk" + sfx):
        return c.skala[g["sk" + sfx].casefold()]
    if g.get("kt" + sfx) or g.get("ks" + sfx):
        return Decimal(1000)
    if g.get("sm" + sfx):
        return Decimal(1000000) if g["sm" + sfx].casefold() == "m" else Decimal(1000000000)
    return Decimal(1)


def _kad_digit(m, teks, c):
    g = m.groupdict()
    nilai = _perpuluhan(g["num"]) * _skala(g, c)
    hingga = _perpuluhan(g["num2"]) * _skala(g, c, "2") if g.get("rng") else None
    perpuluhan = bool(re.search(r"[.,]\d", g["num"]))
    berskala = bool(g.get("sk") or g.get("kt") or g.get("ks") or g.get("sm"))
    # Pintu menangkap bila ada petunjuk wang yang jelas; "5k" atau "5m" melekat tanpa awalan wang atau unit boleh bermaksud bahagian atau meter.
    jelas = bool(g.get("pfx") or g.get("un") or g.get("pc") or g.get("sk") or g.get("ks") or ((g.get("kt") or g.get("sm")) and perpuluhan))
    tahun = not berskala and re.fullmatch(r"(?:19|20)\d{2}", g["num"]) is not None
    jenis = _jenis(teks, m.start(), m.end(), c, g.get("pfx"), g.get("un"), g.get("pc"), tahun)
    return Kad(teks[m.start():m.end()].strip(), m.start(), m.end(), nilai, jenis, nilai_hingga=hingga, tangkap_pintu=jelas)


def _kad_eja(m, teks, c):
    token = re.split(r"[\s\-]+", m.group("seq"))
    nilai = nilai_eja(token, c, longgar=bool(m.group("un")))
    if nilai is None:
        return None
    ada_skala = any(c.kata_nombor.get(t.casefold(), {}).get("peranan") in ("skala", "skala_se") for t in token)
    unit = m.group("un")
    jenis = _jenis(teks, m.start(), m.end(), c, None, unit, None, False)
    return Kad(teks[m.start():m.end()].strip(), m.start(), m.end(), nilai, jenis, tangkap_pintu=bool(unit) or ada_skala)


def kenal(teks, mod="semua"):
    """Senarai `Kad` bagi nombor dalam `teks`, mengikut susunan. mod "semua": setiap nombor; mod "pintu": hanya corak kewangan yang
    jelas (lihat docstring modul). Kad ini bermula dengan dari tidak_diketahui: asal tidak boleh diteka daripada teks bebas."""
    if mod not in ("semua", "pintu"):
        raise ValueError("mod tidak dikenali: %r" % (mod,))
    teks = str(teks or "")
    c = _corak()
    calon = []  # (mula, keutamaan, akhir, kad)
    for m in c.tarikh.finditer(teks):
        calon.append((m.start(), 0, m.end(), Kad(teks[m.start():m.end()].strip(), m.start(), m.end(), None, "tarikh")))
    for keutamaan, corak in ((1, c.pfx), (2, c.bare)):
        for m in corak.finditer(teks):
            calon.append((m.start(), keutamaan, m.end(), _kad_digit(m, teks, c)))
    for corak in (c.eja_ms, c.eja_en):
        for m in corak.finditer(teks):
            k = _kad_eja(m, teks, c)
            if k is not None:
                calon.append((m.start(), 3, m.end(), k))
    calon.sort(key=lambda x: (x[0], x[1], -x[2]))
    hasil, hujung = [], 0
    for mula, _, akhir, kad in calon:
        if mula < hujung:
            continue
        hujung = akhir
        hasil.append(kad)
    if mod == "pintu":
        hasil = [k for k in hasil if k.tangkap_pintu]
    return hasil


def kesan_pintu(teks):
    """Teks nombor kewangan yang jelas (untuk pintu angka), sama bentuk dengan `evidence.find_numbers`."""
    return [k.teks for k in kenal(teks, "pintu")]


def nilai_dalam(teks):
    """Set nilai (Decimal, selepas skala) semua nombor dalam teks, termasuk hujung julat. Untuk mengesahkan nilai yang model petik."""
    out = set()
    for k in kenal(teks, "semua"):
        if k.nilai is not None:
            out.add(k.nilai)
        if k.nilai_hingga is not None:
            out.add(k.nilai_hingga)
    return out


def serasi(kad, jenis_dijangka):
    """Adakah kad boleh menjadi nilai medan berjenis `jenis_dijangka` (wang, bilangan atau tempoh)? Jenis tidak jelas (None) diterima
    kerana ia andaian pengguna yang dilabel; jenis yang jelas tetapi lain (contoh peratus atau tahun bagi harga) ditolak."""
    if kad.jenis is None:
        return True
    if jenis_dijangka == "tempoh":
        return kad.jenis in ("tempoh", "bilangan")
    return kad.jenis == jenis_dijangka


_UNIT_BAKI = re.compile(r"^(?:\s*(?:unit|bulan|sebulan|sehari))*\s*$", re.I)


def nilai_tunggal(teks):
    """Satu nilai bagi carta daripada teks `figure["value"]` (contoh "RM8,210", "60.0%", "1.5 juta", "450 unit sebulan"). Pulang
    (nilai float, unit "RM", "%" atau "") atau None bila bukan SATU nombor (julat, tanda "+", tiada nombor, atau teks lain)."""
    teks = str(teks or "").strip()
    kad = kenal(teks, "semua")
    if len(kad) != 1:
        return None
    k = kad[0]
    if k.nilai is None or k.nilai_hingga is not None or k.teks.endswith("+") or k.jenis in ("tarikh", "tahun"):
        return None
    if not _UNIT_BAKI.match(teks[:k.mula]) or not _UNIT_BAKI.match(teks[k.akhir:]):
        return None
    return float(k.nilai), {"peratus": "%", "wang": "RM"}.get(k.jenis, "")


def kad_figure(fig):
    """Kad bagi satu `figure` (keluaran `evidence.make_figure`). Asal ditentukan oleh status dan sumber yang kod tulis, bukan tekaan:
    user_entered ialah dimasukkan_pengguna, `calc` ialah dikira_kod, selainnya rekod_kb. Tanpa sumber atau status sah, asal tidak diketahui."""
    nilai = str(fig.get("value") or "")
    kad = kenal(nilai, "semua")
    k = kad[0] if len(kad) == 1 else Kad(nilai, 0, len(nilai))
    status = fig.get("status")
    if not fig.get("source") or fig.get("source") == NO_DATA or status not in STATUS:
        return replace(k, dari="tidak_diketahui", status=None)
    if status == "user_entered":
        dari = "dimasukkan_pengguna"
    elif fig.get("calc"):
        dari = "dikira_kod"
    else:
        dari = "rekod_kb"
    tentang = fig.get("tentang")
    return replace(k, dari=dari, status=status, tentang=tentang if tentang in baca.nama_medan() else None)
