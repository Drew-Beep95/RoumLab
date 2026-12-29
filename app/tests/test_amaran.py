"""Tahap amaran: dikira kod sepenuhnya, sebab berangka daripada kod, bahasa selamat (dibina 2026-12-22)."""
import re
import unittest
from app import amaran, safety

BAIK = ["sourced", "estimate", "sourced"]
M = {"min": 5000, "max": 15000}


def tahap(h):
    return h["risiko"]["tahap"], h["boleh_ditangani"]["tahap"], h["kesesuaian"]["tahap"]


class TestAmbang(unittest.TestCase):
    def test_modal_di_bawah_julat_risiko_tinggi_dan_kurang_sesuai(self):
        self.assertEqual(tahap(amaran.nilai(BAIK, 3000, M)), ("tinggi", "perlu tambah sumber", "kurang sesuai"))

    def test_modal_kurang_daripada_separuh_minimum_belum_boleh_ditangani(self):
        self.assertEqual(tahap(amaran.nilai(BAIK, 2000, M)), ("tinggi", "belum", "kurang sesuai"))

    def test_sempadan_separuh_minimum_dikira_boleh_ditampung(self):
        self.assertEqual(amaran.nilai(BAIK, 2500, M)["boleh_ditangani"]["tahap"], "perlu tambah sumber")
        self.assertEqual(amaran.nilai(BAIK, 2499, M)["boleh_ditangani"]["tahap"], "belum")

    def test_modal_dalam_julat_sederhana_dan_sempadan_dimasukkan(self):
        for m in (5000, 10000, 15000):
            self.assertEqual(tahap(amaran.nilai(BAIK, m, M)), ("sederhana", "boleh", "sesuai"), m)

    def test_modal_melebihi_julat_risiko_rendah(self):
        self.assertEqual(tahap(amaran.nilai(BAIK, 15001, M)), ("rendah", "boleh", "sesuai"))

    def test_sukar_dipulihkan_menaikkan_satu_tahap_dan_berhenti_di_tinggi(self):
        self.assertEqual(amaran.nilai(BAIK, 20000, M, boleh_dipulih=False)["risiko"]["tahap"], "sederhana")
        self.assertEqual(amaran.nilai(BAIK, 8000, M, boleh_dipulih=False)["risiko"]["tahap"], "tinggi")
        self.assertEqual(amaran.nilai(BAIK, 3000, M, boleh_dipulih=False)["risiko"]["tahap"], "tinggi")
        self.assertEqual(amaran.nilai(BAIK, 8000, M, boleh_dipulih=True)["risiko"]["tahap"], "sederhana")

    def test_lesen_perlu_mengubah_boleh_ditangani_sahaja(self):
        h = amaran.nilai(BAIK, 8000, M, perlu_lesen=True)
        self.assertEqual(tahap(h), ("sederhana", "perlu tambah sumber", "sesuai"))
        self.assertIn("lesen", h["boleh_ditangani"]["sebab"])


class TestBelumCukupMaklumat(unittest.TestCase):
    def test_terlalu_banyak_tiada_data_atau_lapuk(self):
        for st in (["tiada data", "tiada data", "sourced"], ["stale", "tiada data"], [], None):
            h = amaran.nilai(st, 3000, M)
            self.assertEqual(tahap(h), (amaran.BELUM,) * 3, st)

    def test_tepat_separuh_tiada_data_dikira_kurang(self):
        self.assertEqual(amaran.nilai(["sourced", "tiada data"], 8000, M)["risiko"]["tahap"], amaran.BELUM)
        self.assertEqual(amaran.nilai(["sourced", "sourced", "tiada data"], 8000, M)["risiko"]["tahap"], "sederhana")

    def test_modal_tiada_atau_tidak_sah(self):
        for modal in (None, -1, "8000", True):
            h = amaran.nilai(BAIK, modal, M)
            self.assertEqual(tahap(h), (amaran.BELUM,) * 3, modal)
        self.assertIn("RM5,000 hingga RM15,000", amaran.nilai(BAIK, None, M)["risiko"]["sebab"])

    def test_model_tiada_atau_rosak_tidak_ditekaan(self):
        for model in (None, {}, {"min": 5000}, {"min": "a", "max": 1}):
            self.assertEqual(tahap(amaran.nilai(BAIK, 8000, model)), (amaran.BELUM,) * 3, model)


class TestSebabDanBahasa(unittest.TestCase):
    def kes(self):
        out = []
        for modal in (None, 1000, 3000, 8000, 20000):
            for dipulih in (None, False):
                for lesen in (None, True):
                    for st in (BAIK, ["tiada data"]):
                        out.append(amaran.nilai(st, modal, M, "estimate", dipulih, lesen))
        return out

    def teks(self, h):
        return [h["risiko"]["sebab"], h["boleh_ditangani"]["sebab"], h["kesesuaian"]["sebab"], h["tindakan"], h["petunjuk"]]

    def test_semua_teks_lulus_penapis_bahasa_dan_nasihat(self):
        for h in self.kes():
            for t in self.teks(h):
                self.assertTrue(safety.check_advice(t).ok, t)

    def test_tiada_dash_dan_tahap_dalam_senarai_sah(self):
        for h in self.kes():
            for t in self.teks(h):
                self.assertNotRegex(t, "[\u2013\u2014]")
            self.assertIn(h["risiko"]["tahap"], amaran.TAHAP + (amaran.BELUM,))
            self.assertIn(h["boleh_ditangani"]["tahap"], ("boleh", "perlu tambah sumber", "belum", amaran.BELUM))
            self.assertIn(h["kesesuaian"]["tahap"], ("sesuai", "kurang sesuai", amaran.BELUM))
            self.assertEqual(h["petunjuk"], amaran.PETUNJUK)

    def test_angka_dalam_sebab_hanya_daripada_input(self):
        h = amaran.nilai(BAIK, 3000, M, "estimate")
        nombor = set(re.findall(r"RM[\d,]+", " ".join(self.teks(h))))
        self.assertEqual(nombor, {"RM3,000", "RM5,000", "RM15,000"})

    def test_status_anggaran_dan_lapuk_disebut_dan_kod_tidak_sah_diabaikan(self):
        self.assertIn("(Anggaran)", amaran.nilai(BAIK, 3000, M, "estimate")["risiko"]["sebab"])
        self.assertIn("(lapuk)", amaran.nilai(BAIK, 3000, M, "stale")["risiko"]["sebab"])
        self.assertNotIn("(", amaran.nilai(BAIK, 3000, M, "sourced")["risiko"]["sebab"])
        self.assertNotIn("(", amaran.nilai(BAIK, 3000, M, "rekaan")["risiko"]["sebab"])

    def test_tindakan_mengikut_keadaan(self):
        self.assertIn("modal lebih kecil", amaran.nilai(BAIK, 1000, M)["tindakan"])
        self.assertIn("pre-mortem", amaran.nilai(BAIK, 20000, M, boleh_dipulih=False)["tindakan"])
        self.assertIn("lesen", amaran.nilai(BAIK, 20000, M, perlu_lesen=True)["tindakan"])
        self.assertIn("ujian jual kecil", amaran.nilai(BAIK, 8000, M)["tindakan"])


if __name__ == "__main__":
    unittest.main()
