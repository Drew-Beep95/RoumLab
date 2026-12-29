import csv, glob, re, unittest

HEAD = ["item", "jenis_kos", "peringkat", "industri", "kategori", "menu", "nilai_min", "nilai_max", "unit", "tempoh_data",
        "sumber_url", "tarikh_sumber", "jenis_sumber", "status", "nota"]
STATUS = {"Bersumber", "Anggaran", "Lapuk", "Tiada data"}
PERINGKAT = {"umum", "industri", "kategori", "menu"}
SUMBER = {"Rasmi", "Notis platform", "Media", "Blog", "Agregator", "Laporan pengguna"}
TEMPOH = re.compile(r"^\d{4}(-\d{2})?$")
TARIKH = re.compile(r"^(\d{4}-\d{2}-\d{2}|tarikh tidak diketahui)$")


def rows():
    out = []
    for p in sorted(glob.glob("kb-data/**/*.csv", recursive=True)):
        with open(p, encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            assert r.fieldnames == HEAD, (p, r.fieldnames)
            out += [(p, i + 2, x) for i, x in enumerate(r)]
    return out


class TestKbData(unittest.TestCase):
    """Menyemak bentuk data sahaja: lajur, status, tarikh dan syarat Bersumber.
    Ujian ini tidak membuktikan angka itu benar; itu kerja penyemak bebas
    dan semakan sampel Faz (dokumen 9 bahagian 5.0c)."""

    def test_ada_data(self):
        self.assertGreater(len(rows()), 20)

    def test_medan_sah(self):
        for p, n, x in rows():
            w = "%s baris %d" % (p, n)
            self.assertTrue(x["item"], w)
            self.assertIn(x["status"], STATUS, w)
            self.assertIn(x["peringkat"], PERINGKAT, w)
            if x["status"] == "Tiada data":
                for k in ("nilai_min", "nilai_max", "sumber_url"):
                    self.assertEqual(x[k], "", w)
                continue
            self.assertIn(x["jenis_sumber"], SUMBER, w)
            self.assertTrue(x["sumber_url"].startswith("https://"), w)
            self.assertRegex(x["tarikh_sumber"], TARIKH, w)
            self.assertRegex(x["tempoh_data"], TEMPOH, w)
            self.assertLessEqual(float(x["nilai_min"]), float(x["nilai_max"]), w)
            self.assertTrue(x["unit"], w)

    def test_bersumber_hanya_sumber_kukuh_dengan_tarikh(self):
        for p, n, x in rows():
            if x["status"] == "Bersumber":
                w = "%s baris %d" % (p, n)
                self.assertIn(x["jenis_sumber"], {"Rasmi", "Media", "Notis platform"}, w)
                self.assertNotEqual(x["tarikh_sumber"], "tarikh tidak diketahui", w)

    def test_peringkat_industri_dan_kategori(self):
        for p, n, x in rows():
            w = "%s baris %d" % (p, n)
            if x["peringkat"] == "umum":
                self.assertEqual((x["industri"], x["kategori"], x["menu"]), ("", "", ""), w)
            if x["peringkat"] in ("industri", "kategori", "menu"):
                self.assertTrue(x["industri"], w)
            if x["peringkat"] == "kategori":
                self.assertTrue(x["kategori"], w)
            if x["peringkat"] == "menu":
                self.assertTrue(x["menu"], w)

    def test_tiada_tanda_sengkang_em_atau_en(self):
        for p in glob.glob("kb-data/**/*.*", recursive=True):
            s = open(p, encoding="utf-8").read()
            self.assertNotIn("—", s, p)
            self.assertNotIn("–", s, p)


class TestKecantikanPadanan(unittest.TestCase):
    def test_skincare_padan_kecantikan_sahaja(self):
        from app import kbdata
        data = kbdata.load_rows()
        for q in ("berapa modal jual skincare", "skincare", "harga jual produk skincare"):
            self.assertEqual(kbdata.category_industries(q, data), ["beauty"], q)

    def test_kategori_kecantikan_tidak_bocor_ke_industri_lain(self):
        from app import kbdata
        data = kbdata.load_rows()
        for q in ("modal butik tudung", "modal kedai makan", "kontraktor ubah suai"):
            self.assertNotIn("beauty", kbdata.category_industries(q, data), q)


class TestWangianPadanan(unittest.TestCase):
    def test_minyak_wangi_padan_wangian_sahaja(self):
        from app import kbdata
        data = kbdata.load_rows()
        for q in ("berapa modal jual minyak wangi", "attar", "harga jual perfume"):
            self.assertEqual(kbdata.category_industries(q, data), ["fragrance"], q)

    def test_kategori_wangian_tidak_bocor_ke_industri_lain(self):
        from app import kbdata
        data = kbdata.load_rows()
        for q in ("modal butik tudung", "modal kedai makan", "jual skincare"):
            self.assertNotIn("fragrance", kbdata.category_industries(q, data), q)


class TestDataTerkini(unittest.TestCase):
    """Faz 2026-12-24: enjin memakai bulan terkini sahaja; baris lama kekal dalam CSV sebagai sejarah."""

    def test_bulan_lama_tidak_dipakai(self):
        from app import kbdata
        semua = kbdata.load_rows()
        guna = kbdata.terkini(semua)
        def telur(rs):
            return [r["tempoh_data"] for r in rs if r["item"] == "Telur ayam gred A" and "pricecatcher" in r["sumber_url"]]
        self.assertGreater(len(telur(semua)), 1)
        self.assertEqual(telur(guna), [max(telur(semua))])

    def test_sumber_lain_dan_tiada_data_kekal(self):
        from app import kbdata
        asas = dict.fromkeys(HEAD, "")
        a = dict(asas, item="Gula", sumber_url="https://a", tempoh_data="2026-01", status="Bersumber")
        b = dict(asas, item="Gula", sumber_url="https://b", tempoh_data="2026-09", status="Bersumber")
        c = dict(asas, item="Gula", status="Tiada data")
        self.assertEqual(kbdata.terkini([a, b, c]), [a, b, c])

