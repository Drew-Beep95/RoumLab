"""Pilihan lokasi oleh pengguna: senarai, GPS dan simpan (dibina 2026-12-22)."""
import unittest
from app import auth, lokasi, messages, persetujuan, pilih_lokasi, pilih_tempat, profil, quota
from app.db import DB
from app.access import Forbidden
from app.tests.test_saluran_mesej import SEKARANG


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.b = auth.add_user(self.db, "b@contoh.my", SEKARANG)
        for u in (self.a, self.b):
            persetujuan.beri(self.db, u, persetujuan.MEMORI, SEKARANG)
        self.room = quota.start_room(self.db, self.a, "ujian", SEKARANG)

    def tearDown(self):
        self.db.close()


class TestPilihan(unittest.TestCase):
    def test_enam_belas_negeri_dan_seratus_enam_puluh_enam_daerah(self):
        p = pilih_tempat.pilihan()
        self.assertEqual(len(p), 16)
        self.assertEqual(sum(len(x["daerah"]) for x in p), 166)
        self.assertEqual([x["negeri"] for x in p], sorted(x["negeri"] for x in p))
        kedah = next(x for x in p if x["negeri"] == "Kedah")
        self.assertIn("Kota Setar", kedah["daerah"])

    def test_setiap_pilihan_lulus_pengesahan_tegas(self):
        for x in pilih_tempat.pilihan():
            for d in x["daerah"]:
                self.assertEqual(pilih_lokasi.sahkan(x["negeri"], d), (x["negeri"], d))


class TestGps(unittest.TestCase):
    def test_koordinat_dipadankan_dan_perlu_disahkan(self):
        r = pilih_tempat.gps(6.12, 100.37, True)
        self.assertTrue(r["ok"])
        self.assertEqual((r["negeri"], r["daerah"], r["perlu_disahkan"]), ("Kedah", "Kota Setar", True))
        self.assertIn("Kota Setar", r["message"])
        self.assertNotIn("100.37", str(r))  # koordinat tidak dipulangkan semula

    def test_tanpa_persetujuan_koordinat_tidak_disentuh(self):
        for nilai in (False, None, "ya", 1):
            r = pilih_tempat.gps(6.12, 100.37, nilai)
            self.assertEqual((r["ok"], r["reason"]), (False, "persetujuan"))

    def test_koordinat_tidak_sah_atau_luar_malaysia_diminta_pilih_senarai(self):
        for lat, lon in (("x", 1), (None, None), (float("nan"), 1), (95, 0), (51.5, -0.12), (True, False)):
            r = pilih_tempat.gps(lat, lon, True)
            self.assertFalse(r["ok"], (lat, lon))
            self.assertIn("senarai", r["message"])

    def test_gps_tidak_menyimpan_apa_apa(self):
        db = DB()
        try:
            a = auth.add_user(db, "a@contoh.my", SEKARANG)
            pilih_tempat.gps(6.12, 100.37, True)
            self.assertIsNone(pilih_lokasi.baca_ingatan(db, a))
        finally:
            db.close()


class TestSimpanRuangan(Asas):
    def ruangan(self):
        return messages.get_room_context(self.db, self.a, self.room)["location"]

    def test_pilihan_disimpan_sebagai_lokasi_ruangan_sahaja(self):
        self.assertEqual(pilih_tempat.simpan_ruangan(self.db, self.a, self.room, "Kedah", "Kota Setar"), ("Kedah", "Kota Setar"))
        self.assertEqual(self.ruangan(), ("Kedah", "Kota Setar"))
        self.assertIsNone(pilih_lokasi.baca_ingatan(self.db, self.a))

    def test_negeri_sahaja_dibenarkan_dan_profil_tidak_berubah(self):
        pilih_tempat.simpan_ruangan(self.db, self.a, self.room, "Johor")
        self.assertEqual(self.ruangan(), ("Johor", None))
        self.assertIsNone(profil.get_profile(self.db, self.a))  # profil bisnes tidak diubah oleh pilihan ruangan

    def test_nama_tidak_sah_ditolak_tanpa_menukar_apa_apa(self):
        pilih_tempat.simpan_ruangan(self.db, self.a, self.room, "Perak")
        for negeri, daerah in (("Atlantis", None), ("Kedah", "Ipoh"), (None, None), ("", None), (None, "Kota Setar")):
            with self.assertRaises(lokasi.LokasiError, msg=(negeri, daerah)):
                pilih_tempat.simpan_ruangan(self.db, self.a, self.room, negeri, daerah)
        self.assertEqual(self.ruangan(), ("Perak", None))

    def test_ruangan_pengguna_lain_ditolak(self):
        with self.assertRaises(Forbidden):
            pilih_tempat.simpan_ruangan(self.db, self.b, self.room, "Kedah")
        self.assertEqual(self.ruangan(), (None, None))

    def test_pilihan_dalam_ruangan_dipakai_oleh_soalan_seterusnya(self):
        pilih_tempat.simpan_ruangan(self.db, self.a, self.room, "Selangor")
        bilik = messages.get_room_context(self.db, self.a, self.room)["location"]
        hasil = pilih_lokasi.pilih_lokasi("nak buka kedai makan", bilik=bilik)
        self.assertEqual((hasil.negeri, hasil.sumber), ("Selangor", "room"))


class TestSimpanProfil(Asas):
    def test_lokasi_bisnes_disimpan_dalam_profil(self):
        self.assertEqual(pilih_tempat.simpan_profil(self.db, self.a, "Sabah", "Kota Kinabalu"), ("Sabah", "Kota Kinabalu"))
        p = profil.get_profile(self.db, self.a)
        self.assertEqual((p["state"], p["district"]), ("Sabah", "Kota Kinabalu"))

    def test_nama_tidak_sah_ditolak(self):
        with self.assertRaises(lokasi.LokasiError):
            pilih_tempat.simpan_profil(self.db, self.a, "Sabah", "Ipoh")
        self.assertIsNone(profil.get_profile(self.db, self.a))


if __name__ == "__main__":
    unittest.main()
