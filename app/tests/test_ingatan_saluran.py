"""Sambungan Memory Agent ke saluran soalan: ringkasan ruangan lain dipakai hanya bila pengguna memintanya (memori setiap ruangan, Faz 2026-12-27)."""
import unittest
from app import access, ingatan, messages, persetujuan, quota
from app.tests.fakes import FakeHaiku, good_reply
from app.tests.test_saluran_mesej import Asas, HARGA, SEKARANG

RINGKAS = "Industri F&B, daerah Petaling.\nModal kedai kopi RM5000.\nSoalan belum selesai: lesen premis."
Q = "nak buka kedai makan katering di Petaling"  # cara jual disebut: tiada soalan aliran dan negeri sudah dinyatakan


class Sambung(Asas):
    def sedia_ringkasan(self, uid=None):
        uid = uid or self.a
        lama = access.create_room(self.db, uid, "lama", SEKARANG)
        messages.save_message(self.db, uid, lama, "user", "Modal kedai kopi di Petaling RM5000", SEKARANG)
        messages.save_message(self.db, uid, lama, "assistant", "Jawapan tentang kedai kopi di Petaling.", SEKARANG, model="haiku", input_tokens=10, output_tokens=5)
        ingatan.tutup_ruangan(self.db, uid, lama, SEKARANG, FakeHaiku([RINGKAS]), HARGA)
        return lama

    def setUp(self):
        super().setUp()
        for u in self.db.all("SELECT id FROM users"):
            persetujuan.beri(self.db, u["id"], persetujuan.MEMORI, SEKARANG)
        import os
        from unittest import mock
        from app import sulit
        env = mock.patch.dict(os.environ, {sulit.KEY_ENV: sulit.generate_key()})
        env.start()
        self.addCleanup(env.stop)

    def bilik_baharu(self):
        self.room = quota.start_room(self.db, self.a, "baharu", SEKARANG)
        return self.room


class TestTawaran(Sambung):
    def test_tiada_ringkasan_tiada_tawaran(self):
        r = self.tanya(Q)
        self.assertTrue(r["ok"], r)
        self.assertNotIn("Mahu sambung", r["text"])

    def test_ruangan_baharu_tidak_ditawarkan_dan_tidak_menerima_ringkasan(self):
        self.sedia_ringkasan()
        self.bilik_baharu()
        h = FakeHaiku([good_reply()])
        r = self.tanya(Q, h)
        self.assertNotIn("Mahu sambung", r["text"])
        self.assertNotIn("RM5000", h.calls[0]["user"])
        self.assertIsNone(ingatan.baca_keadaan(self.db, self.a, self.room)[0])

    def test_setuju_dijawab_kod_tanpa_model_dan_ringkasan_dipakai_selepas_itu(self):
        lama = self.sedia_ringkasan()
        self.bilik_baharu()
        self.tanya(Q)
        ingatan.tetapkan_keadaan(self.db, self.a, self.room, "tawar", lama)  # tawaran dibuat sebelum 2026-12-27
        haiku = FakeHaiku([])
        r = self.tanya("sambung", haiku)
        self.assertTrue(r["ok"], r)
        self.assertEqual(haiku.calls, [])
        self.assertIn("Modal kedai kopi RM5000", r["text"])
        self.assertEqual(ingatan.baca_keadaan(self.db, self.a, self.room)[0], "guna")
        h2 = FakeHaiku([good_reply()])
        self.tanya("berapa kos lesen premis kedai makan katering di Petaling", h2)
        self.assertIn("Modal kedai kopi RM5000", h2.calls[0]["user"])

    def test_tolak_tidak_tanya_lagi_dan_ringkasan_tidak_dihantar(self):
        lama = self.sedia_ringkasan()
        self.bilik_baharu()
        self.tanya(Q)
        ingatan.tetapkan_keadaan(self.db, self.a, self.room, "tawar", lama)
        h = FakeHaiku([good_reply()])
        r = self.tanya("berapa kos lesen premis kedai makan katering di Petaling", h)
        self.assertNotIn("Mahu sambung", r["text"])
        self.assertEqual(ingatan.baca_keadaan(self.db, self.a, self.room)[0], "tolak")
        self.assertNotIn("Modal kedai kopi RM5000", h.calls[0]["user"])
        r2 = self.tanya("kos sewa kedai makan katering di Petaling")
        self.assertNotIn("Mahu sambung", r2["text"])

    def test_sebut_perkara_lama_guna_terus_tanpa_tanya(self):
        self.sedia_ringkasan()
        self.bilik_baharu()
        h = FakeHaiku([good_reply()])
        r = self.tanya("sambung soalan minggu lepas tentang kedai makan katering di Petaling", h)
        self.assertNotIn("Mahu sambung", r["text"])
        self.assertIn("Modal kedai kopi RM5000", h.calls[0]["user"])

    def test_pengguna_lain_tidak_nampak_ringkasan(self):
        self.sedia_ringkasan(self.b)
        self.bilik_baharu()
        h = FakeHaiku([good_reply()])
        r = self.tanya("sambung soalan minggu lepas tentang kedai makan katering di Petaling", h)
        self.assertNotIn("Mahu sambung", r["text"])
        self.assertNotIn("Modal kedai kopi RM5000", h.calls[0]["user"])

    def test_pengesan_setuju_dan_diminta(self):
        for s in ("ya", "Boleh", "sambung", "ok jom"):
            self.assertTrue(ingatan.setuju(s), s)
        self.assertFalse(ingatan.setuju("tidak"))
        self.assertFalse(ingatan.setuju("ya tapi saya nak tanya pasal lesen premis kedai makan di Johor"))
        self.assertTrue(ingatan.diminta("sambung minggu lepas"))
        self.assertTrue(ingatan.diminta("ikut perbualan kita minggu lepas"))
        for s in ("berapa kos sewa", "semalam saya jual 20 bungkus", "sebelum ini saya kerja kilang", "bulan lepas untung RM300"):
            self.assertFalse(ingatan.diminta(s), s)


if __name__ == "__main__":
    unittest.main()
