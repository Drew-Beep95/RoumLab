import unittest
from app.kb import load
from app.search import search
from app import kamus, kbdata
from app.context import build_context, row_line

RECORDS = load(as_of="2026-10-01")
ROWS = kbdata.load_rows()


class TestKbDataEngine(unittest.TestCase):
    def test_baris_csv_dimuat(self):
        self.assertGreater(len(ROWS), 100)
        self.assertIn("Cloud kitchen", kbdata.categories(ROWS))

    def test_kategori_disebut_jumpa_baris_dan_industri(self):
        r = search("kos sewa pod cloud kitchen", RECORDS)
        self.assertEqual(r["industries"], ["fnb"])
        self.assertGreater(r["data_rows_total"], 0)
        self.assertTrue(all(x["jenis_kos"] == "kos operasi" for x in r["data_rows"]))
        self.assertTrue(any(x["kategori"] == "Cloud kitchen" for x in r["data_rows"]))

    def test_soalan_kos_papar_baris_data_sahaja(self):
        r = search("komisen grabfood cloud kitchen", RECORDS)
        self.assertEqual(r["records"], [])
        self.assertFalse(r["default_used"])
        r = search("kos sewa pod cloud kitchen bahagian risiko", RECORDS)
        self.assertEqual([c["section_no"] for c in r["records"]], [5])

    def test_komisen_platform_dilabel_dan_tidak_dipalsukan(self):
        r = search("komisen grabfood cloud kitchen", RECORDS)
        rows = [x for x in r["data_rows"] if x["jenis_kos"] == "yuran platform"]
        self.assertTrue(rows)
        for x in rows:
            self.assertIn(x["status"], {"Bersumber", "Anggaran", "Lapuk", "Tiada data"})
            if x["status"] == "Tiada data":
                self.assertEqual(x["nilai_min"], "")

    def test_soalan_umum_tanpa_kategori_atau_jenis_kos_tiada_baris(self):
        r = search("kedai makan", RECORDS)
        self.assertEqual(r["data_rows"], [])

    def test_had_baris_dan_jumlah_sebenar(self):
        r = search("cloud kitchen", RECORDS)
        self.assertLessEqual(len(r["data_rows"]), kbdata.MAX_ROWS)
        self.assertGreaterEqual(r["data_rows_total"], len(r["data_rows"]))

    def test_konteks_model_bawa_status_sumber_dan_tiada_data(self):
        r = search("kos sewa pod cloud kitchen", RECORDS)
        txt = build_context(r)
        self.assertIn("[Anggaran]", txt)
        self.assertIn("sumber", txt)
        nodata = [x for x in ROWS if x["status"] == "Tiada data"][0]
        self.assertIn("tiada data", row_line(nodata))
        # Hanya baris nilai; nota (teks bebas, boleh ada tarikh) bukan nilai.
        self.assertNotRegex(row_line(nodata).split("\n  Nota:")[0], r"\d+ hingga")

    def test_konteks_kosong_jika_tiada_apa(self):
        self.assertEqual(build_context({"records": [], "data_rows": []}), "tiada data")


if __name__ == "__main__":
    unittest.main()


class TestAuditFixes(unittest.TestCase):
    def test_menu_tidak_bocor_antara_kategori(self):
        from app import kbdata
        rows = kbdata.load_rows()
        menu_cats = {r["kategori"] for r in rows if r["peringkat"] == "menu"}
        if menu_cats:
            other = [c for c in kbdata.categories(rows) if c not in menu_cats]
            if other:
                out, _ = kbdata.find_rows("kos " + other[0].lower(), rows, ["fnb"])
                self.assertTrue(all(r["peringkat"] != "menu" or r["kategori"] == other[0] for r in out))

    def test_loader_buang_bom_dan_semak_lajur(self):
        import tempfile, os
        from app import kbdata
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "a.csv"), "w", encoding="utf-8-sig", newline="") as f:
            f.write(",".join(kbdata.REQUIRED) + "\n" + "x," + ",".join([" "] * (len(kbdata.REQUIRED) - 1)) + "\n")
        self.assertEqual(kbdata.load_rows(d)[0]["item"], "x")
        with open(os.path.join(d, "b.csv"), "w", encoding="utf-8", newline="") as f:
            f.write("item,jenis_kos\nx,y\n")
        with self.assertRaises(ValueError):
            kbdata.load_rows(d)

    def test_pembiayaan_dan_alias_fnb(self):
        from app import kbdata
        self.assertIn("pembiayaan", kbdata.COST_KEYWORDS)
        from app.search import INDUSTRY_ALIASES
        for w in ("pasar malam", "grabfood", "dapur awan"):
            self.assertIn(w, INDUSTRY_ALIASES["fnb"])
        self.assertNotIn("elektrik", __import__("app.search", fromlist=["x"]).NEAR_ALIASES["services"])


class TestNotaDipaparkan(unittest.TestCase):
    def test_nota_masuk_konteks_model(self):
        from app.context import row_line
        rows = kbdata.load_rows()
        r = next(x for x in rows if x["nota"])
        self.assertIn(r["nota"], row_line(r))


class TestNamaBiasaKeKategori(unittest.TestCase):
    def test_modal_kafe_dapat_baris_kafe(self):
        rows = kbdata.load_rows()
        out, total = kbdata.find_rows("modal kafe", rows, ["fnb"])
        self.assertTrue(any(r["kategori"] == "Cafe kecil" for r in out))

    def test_alias_lain(self):
        rows = kbdata.load_rows()
        for q, cat in (("sewa pasar malam", "Gerai pasar malam"), ("kos dapur awan", "Cloud kitchen"), ("modal warung", "Kedai makan kecil")):
            out, _ = kbdata.find_rows(q, rows, ["fnb"])
            self.assertTrue(any(r["kategori"] == cat for r in out), q)

    def test_alias_ada_kategori_sebenar(self):
        cats = set(kbdata.categories(kbdata.load_rows()))
        self.assertTrue(set(kamus.CATEGORY_ALIASES) <= cats)


class TestAliasFesyen(unittest.TestCase):
    def cats(self, q):
        out, _ = kbdata.find_rows(q, kbdata.load_rows(), ["fashion"])
        return {r["kategori"] for r in out if r["kategori"]}

    def test_butik_dan_tudung_dapat_kedua_kategori(self):
        self.assertEqual(self.cats("modal buka butik tudung dan baju kurung"), {"Pakaian muslim dan tudung", "Pakaian umum dan butik"})

    def test_upah_jahit_baju_kurung_dapat_baris_upah_jahit(self):
        out, _ = kbdata.find_rows("berapa upah jahit baju kurung", kbdata.load_rows(), ["fashion"])
        self.assertTrue(any(r["kategori"] == "Pakaian muslim dan tudung" and r["item"].startswith("Upah jahit") for r in out))

    def test_alias_lain(self):
        for q, cat in (("harga tudung", "Pakaian muslim dan tudung"), ("sewa kedai pakaian", "Pakaian umum dan butik"),
                       ("modal abaya", "Pakaian muslim dan tudung"), ("kos kedai baju", "Pakaian umum dan butik")):
            self.assertIn(cat, self.cats(q), q)

    def test_carian_penuh_memulangkan_baris_fesyen_dan_industri_fashion(self):
        r = search("modal buka butik tudung", RECORDS)
        self.assertEqual(r["industries"], ["fashion"])
        self.assertGreater(r["data_rows_total"], 0)
        self.assertTrue(any(x["industri"] == "fashion" for x in r["data_rows"]))

    def test_kata_umum_tidak_tersalah_padan(self):
        for q in ("tudung saji kedai makan", "butik kek", "modal buka butik kek", "sewa butik hotel", "tudung"):
            self.assertEqual(self.cats(q), set(), q)

    def test_kata_umum_dipadan_bila_ada_jenis_kos(self):
        self.assertIn("Pakaian muslim dan tudung", self.cats("modal tudung"))
        self.assertIn("Pakaian umum dan butik", self.cats("sewa butik"))

    def test_alias_kos_ada_kategori_sebenar(self):
        cats = set(kbdata.categories(kbdata.load_rows()))
        self.assertTrue(set(kamus.CATEGORY_ALIASES_COST) <= cats)

    def test_alias_fesyen_tidak_bocor_ke_fnb(self):
        out, _ = kbdata.find_rows("modal cloud kitchen", kbdata.load_rows(), ["fnb"])
        self.assertFalse(any(r["industri"] == "fashion" for r in out))


class TestKedaiMakanUmum(unittest.TestCase):
    def test_modal_kedai_makan_dapat_kategori_kedai_makan_kecil(self):
        out, _ = kbdata.find_rows("saya nak buka kedai makan, berapa modal", kbdata.load_rows(), ["fnb"])
        self.assertTrue(any(r["kategori"] == "Kedai makan kecil" for r in out))

    def test_kedai_makan_tanpa_kos_kekal_umum(self):
        out, _ = kbdata.find_rows("kedai makan", kbdata.load_rows(), ["fnb"])
        self.assertEqual(out, [])


class TestSusunanSpesifikDahulu(unittest.TestCase):
    def test_baris_kategori_sebelum_industri(self):
        from app import kbdata
        rows = [
            {"item": "a", "jenis_kos": "bahan mentah", "peringkat": "industri", "industri": "fnb", "kategori": "", "menu": ""},
            {"item": "b", "jenis_kos": "bahan mentah", "peringkat": "kategori", "industri": "fnb", "kategori": "Cafe kecil", "menu": ""},
        ]
        out, total = kbdata.find_rows("bahan mentah cafe kecil", rows, ["fnb"])
        self.assertEqual([r["item"] for r in out], ["b", "a"])
        self.assertEqual(total, 2)
