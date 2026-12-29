"""Tahap amaran dalam saluran soalan (dibina 2026-12-22; dokumen 2 bahagian 4.6)."""
import unittest
from app import messages, quota
from app.tests.fakes import FakeHaiku, good_reply
from app.tests.test_lokasi_saluran import ALIRAN, Lokasi
from app.tests.test_saluran_mesej import SEKARANG

TAJUK = "Petunjuk modal anda:"


class TestAmaranSaluran(Lokasi):
    def test_modal_disebut_amaran_dipaparkan_sebelum_disclaimer(self):
        r, _ = self.tanya_aliran(ALIRAN + ", modal saya RM3,000")
        self.assertIn(TAJUK, r["text"])
        self.assertIn("Risiko:", r["text"])
        self.assertIn("Boleh ditangani:", r["text"])
        self.assertIn("Kesesuaian:", r["text"])
        self.assertIn("bukan jaminan dan bukan nasihat", r["text"])
        self.assertEqual(messages.get_room_capital(self.db, self.a, self.room), 3000)
        self.assertNotIn("\u2014", r["text"])
        self.assertNotIn("\u2013", r["text"])

    def test_tiada_modal_tiada_amaran(self):
        r, _ = self.tanya_aliran()
        self.assertNotIn(TAJUK, r["text"])
        self.assertIsNone(messages.get_room_capital(self.db, self.a, self.room))

    def test_soalan_susulan_guna_modal_terakhir(self):
        self.tanya_aliran(ALIRAN + ", modal RM3,000")
        r, _ = self.tanya_aliran(ALIRAN)
        self.assertIn(TAJUK, r["text"])
        r2, _ = self.tanya_aliran(ALIRAN + ", modal baharu RM50,000")
        self.assertEqual(messages.get_room_capital(self.db, self.a, self.room), 50000)
        self.assertIn(TAJUK, r2["text"])

    def test_bukan_aliran_tiada_amaran_tetapi_modal_disimpan(self):
        r = self.tanya("Berapa modal buka pusat tuisyen? Modal saya RM20,000")
        self.assertTrue(r["ok"], r)
        self.assertNotIn(TAJUK, r["text"])
        self.assertEqual(messages.get_room_capital(self.db, self.a, self.room), 20000)

    def test_modal_tidak_dalam_mesej_ruangan_lain(self):
        self.tanya_aliran(ALIRAN + ", modal RM3,000")
        lain = quota.start_room(self.db, self.a, "lain", SEKARANG)
        self.assertIsNone(messages.get_room_capital(self.db, self.a, lain))


class TestJulatAliran(unittest.TestCase):
    def test_julat_model_dan_lesen_dibawa_dari_kb(self):
        from app import data_agent, kb
        d = data_agent.fetch("nak buka kedai makan katering", kb.load(), industry=None, location="langkau")
        self.assertEqual(d["julat"], {"min": 3000, "max": 10000})
        self.assertTrue(d["lesen"])
        self.assertIn(d["status_julat"], ("Anggaran", "Bersumber", "Lapuk"))

    def test_bukan_aliran_tiada_julat(self):
        from app import data_agent, kb
        d = data_agent.fetch("Berapa modal buka kedai makan?", kb.load(), industry=None, location="langkau")
        self.assertIsNone(d["julat"])
        self.assertFalse(d["lesen"])


if __name__ == "__main__":
    unittest.main()
