"""Ujian modul lokasi GPS (app/lokasi.py, geo-data/): integriti data, padanan koordinat ke daerah, had yang diketahui dan privasi (2026-12-21)."""
import ast, csv, hashlib, os, unittest
from app import lokasi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEO = os.path.join(ROOT, "geo-data")
TIADA_POLIGON = {"W.P. Putrajaya", "Membakut", "Gedong", "Lingga", "Pantu", "Sebuyau", "Siburan"}
SHA_GEOJSON = "fba4e24c997582ab1ccf5a45df3d2004519c83a5d4c77ef7af27e6e86749d365"  # sama seperti geo-data/README.md


def titik_dalam(poly):
    """Titik dalam sebuah poligon: tengah segmen mendatar paling lebar pada beberapa aras y."""
    luar = poly[0]
    ys = [p[1] for p in luar]
    y0, y1 = min(ys), max(ys)
    terbaik = None
    for k in range(1, 20):
        y = y0 + (y1 - y0) * k / 20.0
        xs = []
        j = len(luar) - 1
        for i in range(len(luar)):
            (xi, yi), (xj, yj) = luar[i][:2], luar[j][:2]
            if (yi > y) != (yj > y):
                xs.append((xj - xi) * (y - yi) / (yj - yi) + xi)
            j = i
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            if terbaik is None or b - a > terbaik[0]:
                terbaik = (b - a, (a + b) / 2.0, y)
    if terbaik and lokasi._dalam_poligon(terbaik[1], terbaik[2], poly):
        return terbaik[2], terbaik[1]  # (latitud, longitud)
    return None


class TestData(unittest.TestCase):
    def test_csv_166_daerah_16_negeri(self):
        with open(os.path.join(GEO, "daerah-dosm.csv"), encoding="utf-8", newline="") as f:
            baris = list(csv.DictReader(f))
        self.assertEqual(len(baris), 166)
        self.assertEqual(len({(b["negeri"], b["daerah"]) for b in baris}), 166)
        self.assertEqual(len({b["daerah"] for b in baris}), 166)
        self.assertEqual(len({b["negeri"] for b in baris}), 16)

    def test_jenis_padanan_154_tepat_5_alias_7_tiada(self):
        d = lokasi.senarai_daerah()
        jumlah = {}
        for x in d:
            jumlah[x.padanan] = jumlah.get(x.padanan, 0) + 1
        self.assertEqual(jumlah, {"tepat": 154, "alias": 5, "tiada": 7})

    def test_tujuh_daerah_tiada_poligon(self):
        self.assertEqual({d.daerah for d in lokasi.daerah_tanpa_poligon()}, TIADA_POLIGON)
        enam_baharu = {d.daerah for d in lokasi.senarai_daerah() if d.tahun_mula == 2025}
        self.assertEqual(enam_baharu, TIADA_POLIGON - {"W.P. Putrajaya"})

    def test_semua_poligon_dipetakan_sekali(self):
        data = lokasi._muat()
        nama = [d.daerah for d, _, _, _ in data["fitur"]]
        self.assertEqual(len(nama), 159)
        self.assertEqual(len(set(nama)), 159)

    def test_geojson_tidak_berubah(self):
        with open(lokasi.GEOJSON, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), SHA_GEOJSON)

    def test_atribusi_dan_lesen_dalam_readme(self):
        with open(os.path.join(GEO, "README.md"), encoding="utf-8") as f:
            teks = f.read()
        self.assertIn(SHA_GEOJSON, teks)
        for perlu in ("CC BY 3.0", "geoBoundaries", "citypopulation.de", "Data source: Department of Statistics Malaysia", "Runfola"):
            self.assertIn(perlu, teks)
        for d in TIADA_POLIGON - {"W.P. Putrajaya"}:
            self.assertIn(d, teks)
        self.assertIn("Putrajaya", teks)


class TestCari(unittest.TestCase):
    def test_bandar_utama(self):
        kes = {(3.1390, 101.6869): "W.P. Kuala Lumpur", (1.4927, 103.7414): "Johor Bahru", (1.5535, 110.3593): "Kuching",
               (5.9804, 116.0735): "Kota Kinabalu", (5.4141, 100.3288): "Timur Laut", (3.8077, 103.3260): "Kuantan",
               (5.2831, 115.2308): "W.P. Labuan", (4.5975, 101.0758): "Kinta"}
        for (la, lo), nama in kes.items():
            p = lokasi.cari(la, lo)
            self.assertIsNotNone(p, nama)
            self.assertEqual(p.daerah, nama)
            self.assertTrue(p.perlu_disahkan)

    def test_negeri_dalam_padanan_sepadan_dengan_csv(self):
        p = lokasi.cari(1.4927, 103.7414)
        self.assertEqual((p.daerah, p.negeri), ("Johor Bahru", "Johor"))

    def test_setiap_daerah_berpoligon_memulangkan_dirinya(self):
        gagal, bertindih = [], 0
        for d, _, polys, _ in lokasi._muat()["fitur"]:
            titik = [t for t in (titik_dalam(p) for p in polys) if t]
            self.assertTrue(titik, "tiada titik dalam untuk %s" % d.daerah)
            la, lo = titik[0]
            p = lokasi.cari(la, lo)
            if p is None or p.daerah != d.daerah:
                # dibenarkan hanya bila poligon bertindih, dan bertindih mesti ditanda
                if not (p and p.bertindih):
                    gagal.append(d.daerah)
            elif p.bertindih:
                bertindih += 1
        self.assertEqual(gagal, [])

    def test_had_diketahui_putrajaya_jatuh_ke_sepang(self):
        # Putrajaya tiada poligon (sempadan 2020): titik pusatnya dipadankan ke daerah jiran. Ujian ini mengunci had itu; pengguna mesti sahkan.
        p = lokasi.cari(2.9264, 101.6964)
        self.assertEqual(p.daerah, "Sepang")
        self.assertTrue(p.perlu_disahkan)
        self.assertFalse(lokasi.ada_poligon("W.P. Putrajaya"))

    def test_luar_malaysia_dan_laut_tiada_padanan(self):
        for la, lo in ((1.3521, 103.8198), (-6.2, 106.8), (4.0, 108.0), (13.75, 100.5), (0.0, 0.0), (89.0, 179.0)):
            self.assertIsNone(lokasi.cari(la, lo), (la, lo))

    def test_input_tidak_sah_ditolak(self):
        for la, lo in ((None, 101.0), (3.0, None), ("3.1", 101.0), (3.0, "101"), (True, 101.0), (float("nan"), 101.0), (3.0, float("inf")),
                       (91, 101.0), (3.0, 181), (-91, 0), ([3.0], 101.0)):
            with self.assertRaises(lokasi.LokasiError, msg=repr((la, lo))):
                lokasi.cari(la, lo)

    def test_integer_diterima(self):
        self.assertIsNone(lokasi.cari(0, 0))
        self.assertIsNone(lokasi.cari(3, 101))  # Selat Melaka
        self.assertEqual((lokasi.cari(4, 102).daerah, lokasi.cari(4, 102).negeri), ("Lipis", "Pahang"))
        self.assertEqual(lokasi.cari(5, 102).negeri, "Kelantan")

    def test_teks_sahkan(self):
        t = lokasi.teks_sahkan(lokasi.cari(1.4927, 103.7414))
        self.assertIn("Johor Bahru", t)
        self.assertIn("Johor", t)
        self.assertIn("Betul?", t)

    def test_teks_sahkan_wilayah_persekutuan_sebut_nama_sekali(self):
        t = lokasi.teks_sahkan(lokasi.cari(3.139, 101.687))
        self.assertEqual(t.count("W.P. Kuala Lumpur"), 1)


class TestGeometri(unittest.TestCase):
    """Fail sebenar tiada poligon berlubang, jadi algoritma diuji dengan bentuk buatan."""
    KOTAK = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    LUBANG = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]

    def test_kotak_biasa(self):
        poly = [self.KOTAK]
        self.assertTrue(lokasi._dalam_poligon(5, 5, poly))
        for x, y in ((-1, 5), (11, 5), (5, -1), (5, 11)):
            self.assertFalse(lokasi._dalam_poligon(x, y, poly))

    def test_lubang_dikecualikan(self):
        poly = [self.KOTAK, self.LUBANG]
        self.assertFalse(lokasi._dalam_poligon(5, 5, poly))
        self.assertTrue(lokasi._dalam_poligon(2, 5, poly))
        self.assertTrue(lokasi._dalam_poligon(8, 5, poly))

    def test_bentuk_cekung(self):
        huruf_l = [[0, 0], [10, 0], [10, 3], [3, 3], [3, 10], [0, 10], [0, 0]]
        self.assertTrue(lokasi._dalam_poligon(1, 8, [huruf_l]))
        self.assertTrue(lokasi._dalam_poligon(8, 1, [huruf_l]))
        self.assertFalse(lokasi._dalam_poligon(8, 8, [huruf_l]))


class TestSenarai(unittest.TestCase):
    def test_senarai_166_tersusun(self):
        d = lokasi.senarai_daerah()
        self.assertEqual(len(d), 166)
        self.assertEqual([(x.negeri, x.daerah) for x in d], sorted((x.negeri, x.daerah) for x in d))

    def test_cari_nama_dan_ada_poligon(self):
        self.assertEqual(lokasi.cari_nama("siburan").negeri, "Sarawak")
        self.assertEqual(lokasi.cari_nama(" KUCHING ").daerah, "Kuching")
        self.assertIsNone(lokasi.cari_nama("tiada"))
        self.assertIsNone(lokasi.cari_nama(None))
        self.assertTrue(lokasi.ada_poligon("Kuching"))
        self.assertFalse(lokasi.ada_poligon("Siburan"))
        with self.assertRaises(lokasi.LokasiError):
            lokasi.ada_poligon("tiada")

    def test_alias_lima_nama_berbeza(self):
        alias = {d.daerah: d.nama_poligon for d in lokasi.senarai_daerah() if d.padanan == "alias"}
        self.assertEqual(alias, {"Kulai": "Kulaijaya", "Tangkak": "Ledang", "Nabawan": "Nabawan / Persiangan",
                                 "W.P. Kuala Lumpur": "Kuala Lumpur", "W.P. Labuan": "Labuan"})


class TestPrivasi(unittest.TestCase):
    """Koordinat tidak disimpan dan tiada panggilan keluar: modul hanya mengimport pustaka standard tertentu dan hanya membaca fail."""
    def setUp(self):
        with open(os.path.join(ROOT, "app", "lokasi.py"), encoding="utf-8") as f:
            self.pokok = ast.parse(f.read())

    def test_import_terhad(self):
        modul = set()
        for n in ast.walk(self.pokok):
            if isinstance(n, ast.Import):
                modul |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                modul.add(n.module.split(".")[0])
        self.assertEqual(modul, {"csv", "json", "math", "os", "collections"})

    def test_fail_dibuka_untuk_baca_sahaja_dan_tiada_log_atau_cetak(self):
        for n in ast.walk(self.pokok):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                self.assertNotIn(n.func.id, {"print", "exec", "eval"})
                if n.func.id == "open":
                    mod = [a.value for a in n.args[1:2] if isinstance(a, ast.Constant)] + [k.value.value for k in n.keywords if k.arg == "mode"]
                    self.assertEqual(mod, [], "open() mesti mod baca lalai")

    def test_cari_tidak_menyimpan_koordinat_dalam_cache(self):
        lokasi.cari(3.1390, 101.6869)  # pastikan cache sudah dimuat
        sebelum = hashlib.sha256(repr(lokasi._cache).encode()).hexdigest()  # hash sahaja: elak mencetak seluruh cache bila ujian gagal
        for la, lo in ((1.4927, 103.7414), (5.9804, 116.0735), (-6.2, 106.8)):
            lokasi.cari(la, lo)
        self.assertEqual(hashlib.sha256(repr(lokasi._cache).encode()).hexdigest(), sebelum)
        self.assertEqual(set(lokasi._cache), {"daerah", "fitur", "bbox"})


if __name__ == "__main__":
    unittest.main()
