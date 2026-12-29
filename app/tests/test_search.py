import unittest, re
from app.kb import load, INDUSTRY_NAMES
from app.search import search, match_industries, match_sections
from app.record import build_record, NO_DATA

RECORDS = load(as_of="2026-10-01")


class TestSearch(unittest.TestCase):
    def test_semua_industri_ada_nama_dan_alias(self):
        from app.search import INDUSTRY_ALIASES
        inds = {r["industry"] for r in RECORDS if r["type"] == "industry_kb"}
        self.assertEqual(inds, set(INDUSTRY_NAMES))
        self.assertEqual(inds, set(INDUSTRY_ALIASES))

    def test_padan_industri_dan_bahagian(self):
        r = search("berapa modal buka kedai makan", RECORDS)
        self.assertEqual(r["industries"], ["fnb"])
        self.assertEqual(r["sections"], [13])
        self.assertEqual(len(r["records"]), 1)
        self.assertEqual(r["records"][0]["section_no"], 13)

    def test_tiada_bahagian_guna_lalai(self):
        r = search("saya nak buka bisnes kosmetik", RECORDS)
        self.assertEqual(r["industries"], ["beauty"])
        self.assertTrue(r["default_used"])
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 12, 4, 5])  # "nak buka" = niat mula

    def test_tiada_industri_dicatat_tak_terjawab(self):
        r = search("macam mana nak buat aplikasi telefon", RECORDS)
        self.assertTrue(r["unanswered"])
        self.assertEqual(r["records"], [])
        self.assertIn("Industri yang ada", r["message"])

    def test_dua_industri(self):
        r = search("bandingkan kedai makan dengan tuisyen dari segi modal", RECORDS)
        self.assertEqual(set(r["industries"]), {"fnb", "education"})
        self.assertTrue(r["compare"])
        self.assertEqual([x["section_no"] for x in r["records"]], [13, 13])

    def test_rekod_ada_sumber_tarikh_status(self):
        for r in RECORDS:
            if r["type"] != "industry_kb":
                continue
            c = build_record(r)
            self.assertIn(c["status"], {"Bersumber", "Anggaran", "Lapuk", NO_DATA})
            self.assertTrue(c["source"])
            self.assertTrue(c["data_year_month"])

    def test_medan_kosong_jadi_tiada_data(self):
        c = build_record({"id": "x", "industry": "fnb", "section_no": 1, "section_title": "T",
                        "text": "", "status": None})
        self.assertEqual(c["text"], NO_DATA)
        self.assertEqual(c["source"], NO_DATA)
        self.assertEqual(c["status"], NO_DATA)

    def test_rekod_tidak_mereka_angka(self):
        for r in RECORDS:
            if r["type"] != "industry_kb":
                continue
            c = build_record(r)
            src = (r.get("text") or "") + " " + (r.get("meaning") or "") + " " + (r.get("sme_implication") or "")
            for num in re.findall(r"\d[\d,\.]*", c["text"]):
                self.assertIn(num, src)

    def test_padanan_terdekat(self):
        r = search("saya berminat nak jadi tukang masak", RECORDS)
        self.assertEqual(r["industries"], ["fnb"])
        self.assertTrue(r["near"])
        self.assertTrue(all(c["near"] for c in r["records"]))
        r2 = search("macam mana nak jadi contractor", RECORDS)
        self.assertEqual(r2["industries"], ["construction"])
        self.assertTrue(r2["near"])
        r3 = search("modal jadi kontraktor", RECORDS)
        self.assertEqual(r3["industries"], ["construction"])
        self.assertTrue(r3["near"])
        r4 = search("berapa kos pendawaian rumah", RECORDS)
        self.assertEqual(r4["industries"], ["construction"])
        self.assertTrue(r4["near"])

    def test_padanan_tepat_bukan_terdekat(self):
        r = search("modal kedai makan", RECORDS)
        self.assertFalse(r["near"])
        self.assertFalse(r["records"][0]["near"])

    def test_rekod_negara(self):
        r = search("berapa GPD indo", RECORDS)
        self.assertFalse(r["unanswered"])
        self.assertEqual(r["countries"], ["id"])
        self.assertTrue(r["records"][0]["regional"])
        self.assertEqual(r["records"][0]["industry_name"], "Indonesia")

    def test_komoditi_dan_aplikasi_kekal_tak_terjawab(self):
        for q in ("harga besi", "macam mana nak buat aplikasi telefon"):
            self.assertTrue(search(q, RECORDS)["unanswered"], q)

    def test_soalan_nak_buka_praktikal_dahulu(self):
        # F&B guna aliran tiga dimensi: tanya cara jual dahulu, tiada saiz pasaran
        r = search("saya nak buka kedai mee goreng. macam mana?", RECORDS)
        self.assertEqual(r["ask"], "model")
        r = search("saya nak buka bisnes kosmetik", RECORDS)
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 12, 4, 5])
        self.assertNotIn(1, [c["section_no"] for c in r["records"]])

    def test_tanpa_niat_mula_guna_lalai_lama(self):
        r = search("kedai makan", RECORDS)
        self.assertEqual([c["section_no"] for c in r["records"]], [1, 13, 5])

    def test_bahagian_dinyatakan_mengatasi_niat(self):
        r = search("macam mana nak tahu saiz pasaran kedai makan", RECORDS)
        self.assertEqual([c["section_no"] for c in r["records"]], [1])

    def test_perbandingan_bahagian_sama_untuk_kedua_industri_tanpa_jadual(self):
        r = search("bandingkan kedai makan dengan tuisyen dari segi modal", RECORDS)
        self.assertTrue(r["compare"])
        self.assertNotIn("rows", r)
        self.assertEqual([(c["industry"], c["section_no"]) for c in r["records"]], [("fnb", 13), ("education", 13)])

    def test_perbandingan_tanpa_bahagian_guna_rangka_tetap(self):
        r = search("bandingkan kedai makan dengan tuisyen", RECORDS)
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 13, 14, 14, 10, 10, 5, 5])   # bahagian demi bahagian

    def test_tiada_modul_kad_atau_perbandingan_templat(self):
        import importlib
        for m in ("app.card", "app.compare"):
            with self.assertRaises(ImportError):
                importlib.import_module(m)

    def test_satu_industri_dengan_kata_banding_bukan_perbandingan(self):
        r = search("bandingkan modal kedai makan", RECORDS)
        self.assertFalse(r.get("compare"))

    def test_petunjuk_industri_dipakai_hanya_bila_soalan_tiada_industri(self):
        tanpa = search("Terangkan itu", RECORDS, rows=[])
        self.assertTrue(tanpa["unanswered"])
        ada = search("Terangkan itu", RECORDS, rows=[], industry="fashion")
        self.assertFalse(ada["unanswered"])
        self.assertEqual(ada["industries"], ["fashion"])
        # soalan yang sudah memadan industri tidak diubah oleh petunjuk
        self.assertEqual(search("modal kedai makan", RECORDS, rows=[], industry="fashion")["industries"],
                         search("modal kedai makan", RECORDS, rows=[])["industries"])
        # petunjuk tidak sah diabaikan
        self.assertTrue(search("Terangkan itu", RECORDS, rows=[], industry="tiada-industri")["unanswered"])


if __name__ == "__main__":
    unittest.main()


class TestFlow(unittest.TestCase):
    def test_nak_buka_tanya_cara_jual_dahulu(self):
        r = search("nak buka kedai mee goreng", RECORDS)
        self.assertEqual(r["mode"], "flow")
        self.assertEqual(r["ask"], "model")
        self.assertEqual(r["records"], [])
        self.assertIn("Cloud kitchen (sewa)", r["models"])

    def test_model_dipilih_papar_kad_model_itu_sahaja(self):
        r = search("nak buka kedai mee goreng", RECORDS, model="Katering")
        self.assertEqual(r["ask"], "location")
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 12, 5])
        self.assertIn("Katering", r["records"][0]["text"])
        self.assertNotIn("Cafe kecil", r["records"][0]["text"])

    def test_lokasi_langkau_tiada_kad_lokasi(self):
        r = search("nak buka kedai mee goreng", RECORDS, model="Katering", location="langkau")
        self.assertIsNone(r["ask"])
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 12, 5])

    def test_lokasi_dipilih_tambah_kad_negeri_itu(self):
        r = search("nak buka kedai mee goreng", RECORDS, model="Katering", location="Johor")
        self.assertEqual([c["section_no"] for c in r["records"]], [13, 12, 5, 8, 6])
        self.assertIn("Johor", r["records"][-1]["text"])
        self.assertNotIn("Selangor", r["records"][-1]["text"])

    def test_model_dan_negeri_disebut_dalam_soalan(self):
        r = search("nak buka gerai di selangor", RECORDS)
        self.assertEqual((r["model"], r["location"], r["ask"]), ("Gerai pasar malam", "Selangor", None))

    def test_bahagian_dinyatakan_tidak_masuk_aliran(self):
        r = search("berapa modal buka kedai makan", RECORDS)
        self.assertNotEqual(r.get("mode"), "flow")

    def test_industri_lain_belum_guna_aliran(self):
        r = search("saya nak buka bisnes kosmetik", RECORDS)
        self.assertNotEqual(r.get("mode"), "flow")

    def test_fesyen_guna_aliran_dan_perkataan_umum_tidak_pilih_model(self):
        # Faz 2026-12-22: Fesyen masuk aliran; "fashion" dan "online" ialah kata umum, bukan nama model, jadi model ditanya
        for q in ("saya nak buka bisnes tudung", "saya nak buka bisnes fashion"):
            r = search(q, RECORDS)
            self.assertEqual((r.get("mode"), r["ask"], r["model"]), ("flow", "model", None), q)
        r = search("nak buka bisnes tudung", RECORDS, model="Boutique kecil (lot kedai)")
        self.assertEqual((r["model"], r["julat"]), ("Boutique kecil (lot kedai)", {"min": 15000, "max": 40000}))


class TestDepts(unittest.TestCase):
    def test_dokumen_12_sebelas_jabatan_lengkap(self):
        from app.build_command_room import parse_depts
        d = parse_depts()
        self.assertEqual(len(d), 11)
        for x in d:
            self.assertTrue(x["fasa1"] and x["had"] and x["peranan"][0].isupper(), x["name"])
        names = [x["name"] for x in d]
        self.assertEqual(names[2], "Compliance dan Risk")
        self.assertEqual(names[3], "Finance")
        self.assertEqual(names[10], "Accounting")

    def test_bilik_kerja_dijana_daripada_dokumen_12(self):
        from app.build_command_room import html_string, SOURCE
        self.assertIn("const DEPTS = __DEPTS__;", open(SOURCE, encoding="utf-8").read())
        html = html_string()
        self.assertNotIn("__DEPTS__", html)
        self.assertIn('"id": "hr"', html)

    def test_bilik_kerja_data_dan_enjin_dijana(self):
        import datetime
        from app.build_command_room import html_string, SOURCE
        tpl = open(SOURCE, encoding="utf-8").read()
        self.assertIn("const D = __DATA__;", tpl)
        sebelum = datetime.date.today().isoformat()
        html = html_string()
        selepas = datetime.date.today().isoformat()
        self.assertEqual(len(re.findall(r"__[A-Z_]+__", html)), 0)
        self.assertTrue('"as_of": "%s"' % sebelum in html or '"as_of": "%s"' % selepas in html)
