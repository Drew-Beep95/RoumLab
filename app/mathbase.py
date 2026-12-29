"""Asas matematik bersama (dokumen 7 "Spesifikasi format dan pustaka pengiraan"). Semua pengiraan dan pemformatan angka melalui sini:
Decimal sahaja (tidak pernah float), satu tempat untuk pembundaran, format RM, peratus dan unit, dan penolakan input bukan nombor.
Modul ini tulen: tiada model, tiada pangkalan, tiada rangkaian."""
import re
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP

TWO = Decimal("0.01")
ONE = Decimal("0.1")
_NUM_STR = re.compile(r"^\d+(?:\.\d+)?$")
_SIGNED_STR = re.compile(r"^-?\d+(?:\.\d+)?$")


class MathLimit(ArithmeticError):
    """Nilai terlalu besar untuk dibundar atau dipaparkan (lebih kurang 26 digit bulat). Ditangkap di `calc._ok`, `format_spec.resolve` dan
    `projection.compute` lalu dijadikan kegagalan berkod impossible. Dilindungi: input yang melalui `to_decimal` dan format di sini.
    Tidak dilindungi: objek Decimal berhujah melampau (contoh eksponen amat besar) yang diserahkan terus kepada fungsi lain tanpa laluan
    itu, yang boleh menaikkan ralat Decimal asal."""


def to_decimal(value, signed=False):
    """Nombor sebagai Decimal, atau None jika bukan nombor sah (None, bool, NaN, teks bukan nombor, atau jenis selain int, str, Decimal dan float).
    Secara lalai nombor mesti sifar atau lebih (negatif ditolak). `signed=True` ialah mod nombor bertanda: negatif diterima, dipakai hanya
    untuk input yang boleh rugi (contoh untung bersih) atau hasil pengiraan makro; kos, harga dan unit kekal tidak negatif.
    Float (contoh daripada JSON) ditukar melalui teksnya supaya 2.5 kekal 2.5; tiada aritmetik float dibuat di sini."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, str, Decimal, float)):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not (_SIGNED_STR if signed else _NUM_STR).match(value):
            return None
    try:
        d = Decimal(str(value) if isinstance(value, float) else value)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not d.is_finite() or (d < 0 and not signed):
        return None
    return d + 0 if d == 0 else d  # sifar negatif (-0) menjadi 0


def round_half_up(d, places=TWO):
    """Satu-satunya pembundaran biasa (setengah ke atas). `places` ialah Decimal seperti TWO atau ONE. Menaikkan MathLimit jika hasil terlalu besar."""
    try:
        return d.quantize(places, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise MathLimit("nilai terlalu besar untuk dikira atau dipaparkan") from None


def ceil_int(d):
    """Bundar ke atas kepada integer (contoh titik pulang dalam unit)."""
    return int(d.to_integral_value(rounding=ROUND_CEILING))


def _signed(d, body):
    """Format dengan tanda. `d` sudah dibundar; sifar (termasuk -0.00 hasil pembundaran) tidak pernah bertanda."""
    if d == 0:
        return body.format(abs(d))
    return "-" + body.format(abs(d)) if d < 0 else body.format(d)


def rm(d):
    """Format ringgit dua tempat perpuluhan dengan koma ribuan, contoh RM1,350.00; negatif ditulis -RM300.00; sifar selepas bundar ialah RM0.00."""
    return _signed(round_half_up(d, TWO), "RM{:,.2f}")


def pct(d):
    """Format peratus satu tempat perpuluhan, contoh 60.0%. `d` sudah dalam peratus (60 bermaksud 60%). Sifar selepas bundar ialah 0.0%."""
    return _signed(round_half_up(d, ONE), "{:,.1f}%")


def units(d):
    """Format bilangan: bundar dua tempat perpuluhan dahulu, kemudian integer dengan koma ribuan jika hasilnya bulat (7.999 menjadi 8),
    jika tidak dua tempat perpuluhan."""
    q = round_half_up(d, TWO)
    if q == q.to_integral_value():
        return "{:,}".format(int(q))
    return _signed(q, "{:,.2f}")


def months(d):
    """Format tempoh dalam bulan, dua tempat perpuluhan dengan koma ribuan, contoh 0.95 bulan; sifar selepas bundar tidak bertanda."""
    return _signed(round_half_up(d, TWO), "{:,.2f} bulan")


def number(d):
    """Format nombor biasa dua tempat perpuluhan dengan koma ribuan (tanpa unit)."""
    return _signed(round_half_up(d, TWO), "{:,.2f}")


FORMATTERS = {"rm": rm, "pct": pct, "units": units, "months": months, "number": number}
