"""Pengecam modal yang pengguna sebut dalam soalan (kod sahaja, tiada model, tiada kos token; Faz setuju 2026-12-22).
Hanya angka yang jelas ialah modal diambil: perlu kata penunjuk (modal atau bajet) di sebelah angka. Angka tanpa penunjuk, contohnya harga jualan,
tidak diambil. Jika soalan menyebut dua modal berbeza, ia kabur dan tiada modal diambil. Pulang nombor ringgit (int) atau None."""
import re

_ANGKA = (r"(?:rm\s*)?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|ribu|juta|rb|m\b)?"
          r"(?!\s*(?:bulan|hari|minggu|tahun|orang|peratus|%|jam|unit|biji|pcs))")
_PENUNJUK = r"(?:modal|bajet|budget)"
_SEBELUM = re.compile(_PENUNJUK + r"[^\d\n]{0,25}?" + _ANGKA, re.I)  # "modal rm5,000", "modal saya ada 5k"
_SELEPAS = re.compile(_ANGKA + r"\s+(?:untuk\s+|sebagai\s+)?" + _PENUNJUK, re.I)  # "5k modal", "rm5000 bajet"
_SKALA = {"k": 1000, "ribu": 1000, "rb": 1000, "juta": 1_000_000, "m": 1_000_000}
MAKS = 1_000_000_000
MIN = 100  # di bawah RM100 bukan modal perniagaan (contoh "modal 12 bulan")


def _nilai(angka, skala):
    n = float(angka.replace(",", ""))
    if skala:
        n *= _SKALA[skala.lower()]
    if n < MIN or n > MAKS:
        return None
    return int(round(n))


def cari(teks):
    if not isinstance(teks, str):
        return None
    jumpa = set()
    for pola in (_SEBELUM, _SELEPAS):
        for m in pola.finditer(teks):
            v = _nilai(m.group(1), m.group(2))
            if v is not None:
                jumpa.add(v)
    return jumpa.pop() if len(jumpa) == 1 else None


def tanpa_modal(teks):
    """Soalan tanpa frasa modal, untuk carian data sahaja: perkataan 'modal' dalam soalan mencetus bahagian kos dan menyingkirkan aliran F&B,
    sedangkan pengguna hanya memberi maklumat tentang dirinya. Model tetap melihat soalan asal. Jika tiada modal diambil atau teks jadi kosong, pulang teks asal."""
    if cari(teks) is None:
        return teks
    sisa = teks
    for pola in (_SEBELUM, _SELEPAS):
        sisa = pola.sub(" ", sisa)
    sisa = re.sub(r"\s+", " ", re.sub(r"\b(?:dan|tapi|tetapi|dengan|ada|saya|kami)\s*(?=[,.;?!]|$)", " ", sisa, flags=re.I))
    sisa = re.sub(r"\s+([,.;?!])", r"\1", sisa).strip(" ,.;")
    return sisa if len(sisa.split()) >= 2 else teks
