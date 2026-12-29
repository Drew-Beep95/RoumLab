"""Lokasi GPS ke daerah (keputusan Faz 2026-12-21; sumber dan had dalam geo-data/README.md dan nota/nota-sempadan-gps-2026-12-21.md).
Menukar koordinat (latitud, longitud) kepada daerah dan negeri DOSM dengan fail sempadan tempatan geoBoundaries, menggunakan pustaka standard sahaja:
tiada panggilan ke perkhidmatan luar, tiada pangkalan data, tiada log. Koordinat hanya dipakai di dalam fungsi `cari` dan tidak disimpan; yang dipulangkan
ialah nama daerah dan negeri sahaja. Teks persetujuan PDPA bagi lokasi belum ditulis (menunggu Faz), jadi modul ini belum boleh didedahkan kepada pengguna.
Hasil GPS sentiasa `perlu_disahkan`: pengguna menyemak dan boleh memilih daerah lain daripada `senarai_daerah()`. Tujuh daerah DOSM tiada poligon (W.P. Putrajaya
dan enam daerah baharu 2025), jadi titik di kawasan itu dipulangkan sebagai daerah jiran; daerah itu hanya boleh dipilih secara manual dan data peringkat negeri
dipakai sebagai jatuh balik (`ada_poligon` palsu)."""
import csv, json, math, os
from collections import namedtuple

GEO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "geo-data")
GEOJSON = os.path.join(GEO_DIR, "geoBoundaries-MYS-ADM2_simplified.geojson")
CSV_DAERAH = os.path.join(GEO_DIR, "daerah-dosm.csv")

TEKS_SAHKAN = "Kami kesan lokasi anda di daerah {tempat}. Betul? Anda boleh memilih daerah lain daripada senarai."

Daerah = namedtuple("Daerah", "negeri daerah tahun_mula nama_poligon padanan")
Padanan = namedtuple("Padanan", "daerah negeri perlu_disahkan bertindih")


class LokasiError(ValueError):
    pass


_cache = {}


def _bbox(polys):
    xs = [p[0] for poly in polys for p in poly[0]]
    ys = [p[1] for poly in polys for p in poly[0]]
    return (min(xs), min(ys), max(xs), max(ys))


def _muat():
    if _cache:
        return _cache
    with open(CSV_DAERAH, encoding="utf-8", newline="") as f:
        daerah = [Daerah(r["negeri"], r["daerah"], int(r["tahun_mula"]), r["nama_poligon"], r["padanan"]) for r in csv.DictReader(f)]
    ikut_poligon = {d.nama_poligon: d for d in daerah if d.nama_poligon}
    with open(GEOJSON, encoding="utf-8") as f:
        ciri = json.load(f)["features"]
    fitur = []
    for c in ciri:
        g = c["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        nama = c["properties"]["shapeName"]
        if nama not in ikut_poligon:
            raise LokasiError("poligon %s tiada dalam daerah-dosm.csv" % nama)
        bb = _bbox(polys)
        fitur.append((ikut_poligon[nama], bb, polys, (bb[2] - bb[0]) * (bb[3] - bb[1])))
    _cache.update(daerah=daerah, fitur=fitur,
                  bbox=(min(x[1][0] for x in fitur), min(x[1][1] for x in fitur), max(x[1][2] for x in fitur), max(x[1][3] for x in fitur)))
    return _cache


def _dalam_cincin(x, y, cincin):
    dalam = False
    j = len(cincin) - 1
    for i in range(len(cincin)):
        xi, yi = cincin[i][0], cincin[i][1]
        xj, yj = cincin[j][0], cincin[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            dalam = not dalam
        j = i
    return dalam


def _dalam_poligon(x, y, poly):
    return _dalam_cincin(x, y, poly[0]) and not any(_dalam_cincin(x, y, lubang) for lubang in poly[1:])


def _nombor(nilai, nama, had):
    if isinstance(nilai, bool) or not isinstance(nilai, (int, float)) or not math.isfinite(nilai) or abs(nilai) > had:
        raise LokasiError("%s tidak sah" % nama)
    return float(nilai)


def cari(latitud, longitud):
    """Pulang `Padanan` bagi koordinat, atau None jika di luar Malaysia atau di laut (pengguna kemudian memilih daripada senarai).
    Input yang bukan nombor sebenar atau di luar julat bumi melempar LokasiError. Koordinat tidak disimpan atau dilog."""
    lat = _nombor(latitud, "latitud", 90)
    lon = _nombor(longitud, "longitud", 180)
    data = _muat()
    x0, y0, x1, y1 = data["bbox"]
    if not (x0 <= lon <= x1 and y0 <= lat <= y1):
        return None
    padan = []
    for d, bb, polys, luas in data["fitur"]:
        if bb[0] <= lon <= bb[2] and bb[1] <= lat <= bb[3] and any(_dalam_poligon(lon, lat, p) for p in polys):
            padan.append((luas, d.daerah, d.negeri))
    if not padan:
        return None
    padan.sort()
    return Padanan(padan[0][1], padan[0][2], True, len(padan) > 1)


def teks_sahkan(padanan):
    """Wilayah Persekutuan: nama daerah sama dengan negeri, jadi disebut sekali sahaja."""
    tempat = padanan.daerah if padanan.daerah == padanan.negeri else "%s, %s" % (padanan.daerah, padanan.negeri)
    return TEKS_SAHKAN.format(tempat=tempat)


def senarai_daerah():
    """Semua daerah DOSM 2026 (166), disusun mengikut negeri dan daerah, untuk pilihan manual pengguna."""
    return sorted(_muat()["daerah"], key=lambda d: (d.negeri, d.daerah))


def daerah_tanpa_poligon():
    return [d for d in senarai_daerah() if not d.nama_poligon]


def cari_nama(nama):
    """Cari daerah DOSM mengikut nama (huruf besar atau kecil tidak dibezakan). Pulang `Daerah` atau None."""
    sasaran = str(nama or "").strip().lower()
    for d in _muat()["daerah"]:
        if d.daerah.lower() == sasaran:
            return d
    return None


def ada_poligon(nama):
    """Benar jika GPS boleh mengesan daerah itu; palsu bermakna hanya negeri dipakai sebagai jatuh balik. Nama tidak dikenali melempar LokasiError."""
    d = cari_nama(nama)
    if d is None:
        raise LokasiError("daerah tidak dikenali")
    return bool(d.nama_poligon)
