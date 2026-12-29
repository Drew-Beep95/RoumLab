"""Satu gambar yang pengguna lampirkan dalam sembang (Faz setuju 2026-12-27; dokumen 11 bahagian 4). Akaun Kuasa Penuh sahaja.
Skrin mengecilkan gambar dan menghantarnya sebagai JPEG. Fail ini mengesahkannya dan membuang maklumat tersembunyi (EXIF, lokasi GPS, komen).
Gambar hanya dalam ingatan sementara dijawab: tidak ditulis ke pangkalan data, cakera atau log."""
import base64, binascii, math

MAKS_TEKS = 2800000  # aksara base64 (kira-kira 2 MB); skrin menghantar kira-kira 0.3 hingga 1 MB
MAKS_TEPI = 2576  # piksel; tepi paling panjang yang dibaca model tanpa dikecilkan (dokumentasi Vision Anthropic, disemak 2026-12-27)
MAKS_TOKEN = 4784  # had token satu gambar menurut halaman yang sama
TANDA = "[1 gambar dilampirkan. Gambar tidak disimpan.]"  # ditulis di hujung soalan yang disimpan; skrin menggantikannya dengan ikon
SALAH = "Gambar ini tidak boleh dibaca. Cuba gambar JPG atau PNG yang lain."
BESAR = "Gambar ini terlalu besar. Cuba gambar yang lebih kecil."
_SAIZ = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}  # penanda JPEG yang membawa tinggi dan lebar
_KEKAL = {0xE0, 0xEE}  # APP0 (JFIF) dan APP14 (warna); APP lain dan komen dibuang


class GambarError(ValueError):
    pass


def bersihkan(b):
    """(JPEG tanpa maklumat tersembunyi, lebar, tinggi)."""
    if b[:2] != b"\xff\xd8":
        raise GambarError(SALAH)
    out, i, saiz = [b"\xff\xd8"], 2, None
    while True:
        while b[i:i + 2] == b"\xff\xff":  # bait pengisi
            i += 1
        if len(b) < i + 4 or b[i] != 0xFF:
            raise GambarError(SALAH)
        tanda, n = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if n < 2 or len(b) < i + 2 + n:
            raise GambarError(SALAH)
        if tanda in _SAIZ and n >= 7:
            saiz = int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        if tanda == 0xDA:
            tamat = b.rfind(b"\xff\xd9")
            if not saiz or not all(saiz) or tamat < i:
                raise GambarError(SALAH)
            return b"".join(out) + b[i:tamat + 2], saiz[0], saiz[1]
        if not (0xE0 <= tanda <= 0xEF and tanda not in _KEKAL or tanda == 0xFE):
            out.append(b[i:i + 2 + n])
        i += 2 + n


def token(lebar, tinggi):
    return min(MAKS_TOKEN, math.ceil(lebar / 28) * math.ceil(tinggi / 28))


def sahkan(teks):
    """{"data", "token"} daripada base64 yang skrin hantar. GambarError dengan ayat untuk pengguna jika tidak sah."""
    if not isinstance(teks, str) or not teks:
        raise GambarError(SALAH)
    if len(teks) > MAKS_TEKS:
        raise GambarError(BESAR)
    try:
        b = base64.b64decode(teks, validate=True)
    except (binascii.Error, ValueError):
        raise GambarError(SALAH) from None
    b, lebar, tinggi = bersihkan(b)
    if max(lebar, tinggi) > MAKS_TEPI:
        raise GambarError(BESAR)
    return {"data": base64.b64encode(b).decode(), "token": token(lebar, tinggi)}


def blok(g):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": g["data"]}}
