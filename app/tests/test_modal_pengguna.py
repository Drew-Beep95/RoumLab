"""Pengecam modal dan simpanan modal ruangan (dibina 2026-12-22; dokumen 2 bahagian 4.6 dan dokumen 8)."""
import unittest
from app import messages, modal_pengguna, sulit
from app.tests.test_saluran_mesej import Asas


class TestCari(unittest.TestCase):
    def test_bentuk_yang_dikenal(self):
        for teks, nilai in (("modal RM5,000", 5000), ("modal saya ada 5k", 5000), ("bajet 10 ribu", 10000), ("5k modal", 5000),
                            ("ada modal 2.5 juta", 2500000), ("modal rm 12,500 untuk gerai", 12500), ("budget rm3000", 3000)):
            self.assertEqual(modal_pengguna.cari(teks), nilai, teks)

    def test_tiada_modal_tiada_tekaan(self):
        for teks in ("harga jual RM8", "nak buka kedai", "modal 0", "modal 12 bulan", "bajet 50 orang", "", None, 5, "rm5000 sahaja"):
            self.assertIsNone(modal_pengguna.cari(teks), teks)

    def test_dua_modal_berbeza_kabur(self):
        self.assertIsNone(modal_pengguna.cari("modal rm3000 tapi bajet rm5000"))
        self.assertEqual(modal_pengguna.cari("modal rm3000, bajet rm3,000"), 3000)  # sama nilai tidak kabur

    def test_had_atas(self):
        self.assertIsNone(modal_pengguna.cari("modal 99999999999"))


class TestTanpaModal(unittest.TestCase):
    def test_frasa_modal_dibuang_untuk_carian(self):
        self.assertEqual(modal_pengguna.tanpa_modal("nak buka kedai makan katering, modal saya RM3,000"), "nak buka kedai makan katering")
        self.assertEqual(modal_pengguna.tanpa_modal("modal saya RM3,000 nak buka katering"), "nak buka katering")

    def test_tiada_modal_atau_teks_jadi_kosong_kekal_asal(self):
        self.assertEqual(modal_pengguna.tanpa_modal("nak buka katering"), "nak buka katering")
        self.assertEqual(modal_pengguna.tanpa_modal("modal RM5000"), "modal RM5000")
        self.assertEqual(modal_pengguna.tanpa_modal("modal rm3000 tapi bajet rm5000"), "modal rm3000 tapi bajet rm5000")


class TestSimpanModalRuangan(Asas):
    def test_simpan_dan_baca_disulitkan(self):
        self.assertIsNone(messages.get_room_capital(self.db, self.a, self.room))
        messages.set_room_capital(self.db, self.a, self.room, 8000)
        self.assertEqual(messages.get_room_capital(self.db, self.a, self.room), 8000)
        mentah = self.db.one("SELECT user_capital FROM rooms WHERE id=?", (str(self.room),))["user_capital"]
        self.assertNotIn("8000", mentah)  # disulitkan, bukan teks biasa
        self.assertEqual(sulit.decrypt(mentah), "8000")

    def test_kosongkan_dan_nilai_tidak_sah(self):
        messages.set_room_capital(self.db, self.a, self.room, 8000)
        messages.set_room_capital(self.db, self.a, self.room, None)
        self.assertIsNone(messages.get_room_capital(self.db, self.a, self.room))
        for buruk in (0, -5, 1.5, "8000", True):
            with self.assertRaises(ValueError):
                messages.set_room_capital(self.db, self.a, self.room, buruk)

    def test_pengguna_lain_tidak_boleh_baca_atau_tulis(self):
        messages.set_room_capital(self.db, self.a, self.room, 8000)
        with self.assertRaises(messages.Forbidden):
            messages.get_room_capital(self.db, self.b, self.room)
        with self.assertRaises(messages.Forbidden):
            messages.set_room_capital(self.db, self.b, self.room, 1)


if __name__ == "__main__":
    unittest.main()
