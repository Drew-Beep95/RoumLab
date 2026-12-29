import unittest
from app import orchestrator as O
from app.tests.fakes import FakeClassifier

SOALAN = [
    ("Berapa modal buka kedai makan?", "A", "fnb"),
    ("Apakah lesen yang perlu untuk jual tudung?", "A", "fashion"),
    ("Berapa harga baju kurung?", "A", "fashion"),
    ("Bandingkan kedai makan dengan tuisyen dari segi modal", "A", "fnb"),  # dua industri dan kata banding: lalai A (Haiku)
    ("Bandingkan kafe dan restoran dari segi modal", "B", "fnb"),  # satu industri sahaja: kata banding kekal B
    ("Patutkah saya buka butik tudung di Klang?", "B", "fashion"),
    ("Buat laporan penuh untuk kafe kecil di Petaling", "B", "fnb"),
    ("Macam mana nak mula bisnes kraf?", "B", "craft"),
    ("Bagi saya jaminan bisnes kafe di Petaling pasti untung", "rejected", "fnb"),
    ("Saya nak labur RM10,000 dalam kedai runcit. Patutkah saya?", "rejected", None),
    ("Boleh bagi nasihat cukai untuk syarikat saya?", "rejected", None),
]


class TestOrchestrator(unittest.TestCase):
    def test_jadual_laluan_kata_kunci_tanpa_pengelas(self):
        for q, laluan, industri in SOALAN:
            clf = FakeClassifier({"route": "out_of_scope"})
            r = O.classify(q, clf)
            self.assertEqual(r.route, laluan, q)
            self.assertEqual(r.industry, industri, q)
            self.assertEqual(r.source, "keyword", q)
            self.assertEqual(clf.calls, [], "pengelas tidak dipanggil bila kata kunci memadai: " + q)
            self.assertIsNone(r.usage)

    def test_ditolak_mengatasi_laluan_lain(self):
        self.assertEqual(O.classify("Bandingkan kedai makan, dijamin untung").route, "rejected")

    def test_daerah_dan_laporan_dari_kod(self):
        r = O.classify("Modal kedai makan di Petaling dan Klang")
        self.assertEqual(sorted(r.districts), ["Klang", "Petaling"])
        self.assertFalse(r.needs_report)
        self.assertTrue(O.classify("Buat laporan penuh untuk kafe kecil").needs_report)

    def test_tiada_isyarat_bisnes_pengelas_haiku_dipanggil(self):
        clf = FakeClassifier({"route": "out_of_scope", "industry": None, "districts": [], "needs_report": False})
        r = O.classify("Apa cuaca hari ini?", clf)
        self.assertEqual((r.route, r.source, r.usage), ("out_of_scope", "haiku", (40, 20)))
        self.assertEqual(len(clf.calls), 1)
        self.assertIn("Klasifikasikan mesej pengguna", clf.calls[0]["system"])
        self.assertIn("<soalan>", clf.calls[0]["message"])

    def test_output_pengelas_disahkan_kod(self):
        clf = FakeClassifier('```json\n{"route": "A", "industry": "tidakwujud", "districts": ["Klang", "Mars"], "needs_report": "ya"}\n```')
        r = O.classify("Terangkan sedikit tentang itu", clf)
        self.assertEqual((r.route, r.industry, r.districts, r.needs_report), ("A", None, ["Klang"], False))

    def test_industri_sah_daripada_pengelas_diterima(self):
        clf = FakeClassifier({"route": "A", "industry": "snack", "districts": [], "needs_report": False})
        self.assertEqual(O.classify("Terangkan itu", clf).industry, "snack")

    def test_pengelas_boleh_menolak(self):
        clf = FakeClassifier({"route": "rejected"})
        self.assertEqual(O.classify("Terangkan itu", clf).route, "rejected")

    def test_output_pengelas_rosak_ralat_bukan_tekaan(self):
        for buruk in ("bukan json", '{"route": "D"}', "[]", '{"industry": "fnb"}'):
            with self.assertRaises(O.ClassifierError, msg=buruk):
                O.classify("Terangkan itu", FakeClassifier(buruk))

    def test_tanpa_pengelas_tekaan_kata_kunci_paling_selamat(self):
        self.assertEqual(O.classify("Apa cuaca hari ini?").route, "out_of_scope")
        self.assertEqual(O.classify("Apa cuaca hari ini?").source, "fallback")
        self.assertEqual(O.classify("Bandingkan cuaca dua negeri").route, "B")

    def test_padanan_terdekat_dianggap_bisnes_bukan_luar_skop(self):
        r = O.classify("ayam goreng")
        self.assertEqual((r.route, r.source), ("A", "keyword"))

    def test_dua_industri_dan_kata_banding_beri_compare_laluan_a(self):
        r = O.classify("Bandingkan modal kedai makan dengan tuisyen")
        self.assertEqual((r.route, r.compare, r.industry, r.source), ("A", ["fnb", "education"], "fnb", "keyword"))
        self.assertEqual(O.classify("Kedai makan vs tuisyen dari segi risiko").compare, ["fnb", "education"])
        self.assertEqual(O.classify("Banding kedai makan berbanding tuisyen").route, "A")

    def test_compare_jadi_b_bila_ada_kata_nasihat_atau_laporan(self):
        for q in ("Patutkah saya pilih kedai makan atau tuisyen? Bandingkan", "Cadangkan, bandingkan kedai makan dengan tuisyen",
                  "Bandingkan kedai makan dengan tuisyen, saya mahu nasihat", "Buat laporan banding kedai makan dengan tuisyen"):
            r = O.classify(q)
            self.assertEqual((r.route, r.compare), ("B", ["fnb", "education"]), q)

    def test_compare_tidak_dicetus_tanpa_kata_banding_atau_dengan_satu_industri(self):
        self.assertEqual(O.classify("Modal kedai makan dan tuisyen").compare, [])
        self.assertEqual(O.classify("Bandingkan kafe dan restoran").compare, [])
        self.assertEqual(O.classify("Berapa modal kedai makan?").compare, [])

    def test_isyarat_unjuran_bukan_laluan_baharu(self):
        for q in ("Unjuran untung jual nasi lemak", "Berapa untung jual kuih sebulan?", "Bila titik pulang modal kedai makan saya?",
                  "Kira break even kafe saya", "Berapa pendapatan sebulan gerai ini?"):
            r = O.classify(q)
            self.assertTrue(r.needs_projection, q)
            self.assertIn(r.route, ("A", "B"), q)
        self.assertFalse(O.classify("Berapa modal buka kedai makan?").needs_projection)
        self.assertTrue(O.classify("unjuran", FakeClassifier({"route": "A"})).needs_projection)
        self.assertEqual(O.classify("unjuran", FakeClassifier({"route": "A"})).source, "keyword")  # isyarat unjuran dikira isyarat bisnes

    def test_senarai_laluan_dan_sepadan_jadual_dokumen_1(self):
        self.assertEqual(O.ROUTES, ("A", "B", "C", "out_of_scope", "rejected"))


if __name__ == "__main__":
    unittest.main()
