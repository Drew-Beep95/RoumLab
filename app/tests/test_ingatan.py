import os, unittest, datetime as dt
from unittest import mock
from app import access, auth, cost, ingatan, messages, persetujuan, pilih_lokasi, profil, sulit
from app.access import Forbidden
from app.db import DB
from app.error_handler import ModelUnavailable
from app.tests.fakes import FakeHaiku

T0 = dt.datetime(2026, 12, 22, 4, 0, 0)
HARGA = cost.Pricing({"haiku": ("1", "1")})
BAIK = "Industri F&B, daerah Petaling.\nModal kedai kopi RM5000.\nSoalan belum selesai: lesen premis."


class TestIngatan(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, {sulit.KEY_ENV: sulit.generate_key()})
        env.start()
        self.addCleanup(env.stop)
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T0)
        self.b = auth.add_user(self.db, "b@contoh.my", T0)
        for u in (self.a, self.b):
            persetujuan.beri(self.db, u, persetujuan.MEMORI, T0)

    def tearDown(self):
        self.db.close()

    def _ruangan(self, uid, tanya="Berapa modal kedai kopi? Modal saya RM5000", jawab="Modal kedai kopi di Petaling bergantung pada lot.", tajuk="R"):
        rid = access.create_room(self.db, uid, tajuk, T0)
        messages.save_message(self.db, uid, rid, "user", tanya, T0)
        messages.save_message(self.db, uid, rid, "assistant", jawab, T0, model="haiku", input_tokens=100, output_tokens=50)
        return rid

    def _tutup(self, uid, rid, balas=BAIK):
        m = FakeHaiku([balas])
        return ingatan.tutup_ruangan(self.db, uid, rid, T0, m, HARGA), m

    def test_tutup_simpan_ringkasan_disulitkan_dan_ruangan_ditutup(self):
        rid = self._ruangan(self.a)
        r, _ = self._tutup(self.a, rid)
        self.assertEqual(r, BAIK)
        mentah = self.db.one("SELECT summary FROM room_summaries WHERE room_id=?", (rid,))["summary"]
        self.assertNotIn("kedai kopi", mentah)
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "closed")

    def test_tanpa_persetujuan_tiada_panggilan_model_dan_tiada_ringkasan(self):
        ingatan.matikan(self.db, self.a, T0)
        rid = self._ruangan(self.a)
        r, m = self._tutup(self.a, rid)
        self.assertIsNone(r)
        self.assertEqual(m.calls, [])
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "closed")
        self.assertIsNone(self.db.one("SELECT 1 FROM room_summaries"))

    def test_ditarik_balik_semasa_model_menulis_tidak_disimpan(self):
        rid = self._ruangan(self.a)

        def model(*_):
            ingatan.matikan(self.db, self.a, T0)
            return BAIK, 10, 5
        self.assertIsNone(ingatan.tutup_ruangan(self.db, self.a, rid, T0, model, HARGA))
        self.assertIsNone(self.db.one("SELECT 1 FROM room_summaries"))

    def test_matikan_memadam_milik_sendiri_sahaja(self):
        for u in (self.a, self.b):
            self._tutup(u, self._ruangan(u))
            pilih_lokasi.ingat_lokasi(self.db, u, "Johor")
        ingatan.matikan(self.db, self.a, T0)
        self.assertEqual([r["user_id"] for r in self.db.all("SELECT user_id FROM room_summaries")], [self.b])
        self.assertIsNone(self.db.one("SELECT last_state FROM users WHERE id=?", (self.a,))["last_state"])
        self.assertEqual(pilih_lokasi.baca_ingatan(self.db, self.b), ("Johor", None))
        self.assertFalse(pilih_lokasi.ingat_lokasi(self.db, self.a, "Johor"))
        self.assertEqual(len(messages.list_messages(self.db, self.a, self.db.one("SELECT id FROM rooms WHERE user_id=?", (self.a,))["id"])), 2)

    def test_ringkasan_sedia_ada_tidak_dibaca_tanpa_persetujuan(self):
        rid = self._ruangan(self.a)
        self._tutup(self.a, rid)
        persetujuan.tarik(self.db, self.a, persetujuan.MEMORI, T0)  # baris masih ada: bacaan sendiri mesti menolak
        self.assertEqual(ingatan.ambil(self.db, self.a, "kedai kopi Petaling")["ringkasan"], [])
        self.assertIsNone(ingatan.terbaru(self.db, self.a))
        self.assertIsNone(ingatan.ringkasan_id(self.db, self.a, rid))

    def test_kos_dicatat_tetapi_bukan_mesej_kuota_dan_token_ruangan_tidak_berubah(self):
        rid = self._ruangan(self.a)
        sebelum = self.db.one("SELECT message_count, tokens_used FROM rooms WHERE id=?", (rid,))
        self._tutup(self.a, rid)
        selepas = self.db.one("SELECT message_count, tokens_used FROM rooms WHERE id=?", (rid,))
        self.assertEqual(tuple(sebelum), tuple(selepas))
        k = self.db.one("SELECT input_tokens, output_tokens FROM daily_costs WHERE model='haiku'")
        self.assertEqual((k["input_tokens"], k["output_tokens"]), (120, 60))

    def test_pengguna_lain_tidak_boleh_menutup_atau_membaca(self):
        rid = self._ruangan(self.a)
        m = FakeHaiku([BAIK])
        with self.assertRaises(Forbidden):
            ingatan.tutup_ruangan(self.db, self.b, rid, T0, m, HARGA)
        self.assertEqual(m.calls, [])
        self._tutup(self.a, rid)
        self.assertEqual(ingatan.ambil(self.db, self.b, "kedai kopi Petaling")["ringkasan"], [])
        self.assertEqual(len(ingatan.ambil(self.db, self.a, "kedai kopi Petaling")["ringkasan"]), 1)

    def test_emel_dan_telefon_tidak_dihantar_dan_tidak_disimpan(self):
        rid = self._ruangan(self.a, tanya="Emel saya ali@contoh.my telefon 012-3456789 modal RM5000 kedai kopi")
        r, m = self._tutup(self.a, rid, "Pengguna ali@contoh.my hubungi 0123456789.\nModal RM5000 untuk kedai kopi.")
        self.assertNotIn("ali@contoh.my", m.calls[0]["user"])
        self.assertNotIn("3456789", m.calls[0]["user"])
        self.assertNotIn("@", r)
        self.assertNotIn("0123456789", r)

    def test_baris_dengan_nombor_yang_tiada_dalam_perbualan_dibuang(self):
        rid = self._ruangan(self.a)
        r, _ = self._tutup(self.a, rid, "Modal kedai kopi RM5000.\nUntung dijangka RM99999 sebulan.\nSoalan belum selesai: lesen.")
        self.assertIn("RM5000", r)
        self.assertNotIn("99999", r)

    def test_sengkang_dibuang_dan_had_baris(self):
        rid = self._ruangan(self.a)
        r, _ = self._tutup(self.a, rid, "\n".join("Baris %s \u2014 kedai kopi" % c for c in "abcdefgh"))
        self.assertNotIn("\u2014", r)
        self.assertEqual(len(r.splitlines()), ingatan.MAKS_BARIS)

    def test_semua_baris_ditolak_ruangan_tetap_ditutup_tanpa_ringkasan(self):
        rid = self._ruangan(self.a)
        r, _ = self._tutup(self.a, rid, "Untung RM88888 pasti.")
        self.assertIsNone(r)
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "closed")
        self.assertIsNone(self.db.one("SELECT 1 FROM room_summaries WHERE room_id=?", (rid,)))

    def test_model_gagal_ruangan_tetap_ditutup(self):
        rid = self._ruangan(self.a)
        m = FakeHaiku([ModelUnavailable("down")])
        self.assertIsNone(ingatan.tutup_ruangan(self.db, self.a, rid, T0, m, HARGA))
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "closed")

    def test_ruangan_tanpa_jawapan_tiada_panggilan_model(self):
        rid = access.create_room(self.db, self.a, "Kosong", T0)
        m = FakeHaiku([BAIK])
        self.assertIsNone(ingatan.tutup_ruangan(self.db, self.a, rid, T0, m, HARGA))
        self.assertEqual(m.calls, [])
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "closed")

    def test_tanpa_kunci_gagal_jelas_dan_ruangan_kekal_aktif(self):
        rid = self._ruangan(self.a)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV)
            with self.assertRaises(sulit.SulitError):
                ingatan.tutup_ruangan(self.db, self.a, rid, T0, FakeHaiku([BAIK]), HARGA)
        self.assertEqual(access.get_room(self.db, self.a, rid)["status"], "active")

    def test_ambil_paling_relevan_dahulu_maks_tiga_dan_tiada_padanan_kosong(self):
        for balas in ("Industri fesyen tudung Kelantan.", "Industri F&B kedai kopi Petaling.", "Industri F&B kedai makan Petaling.",
                      "Industri F&B kafe Petaling.", "Industri tuisyen Johor."):
            self._tutup(self.a, self._ruangan(self.a), balas)
        h = ingatan.ambil(self.db, self.a, "kedai kopi di Petaling")
        self.assertLessEqual(len(h["ringkasan"]), ingatan.MAKS_AMBIL)
        self.assertIn("kopi", h["ringkasan"][0]["teks"])
        self.assertEqual(ingatan.ambil(self.db, self.a, "bagaimana nak daftar SSM")["ringkasan"], [])

    def test_ambil_bawa_profil_dan_blok_prompt_tiada_emel(self):
        profil.save_profile(self.db, self.a, industry="F&B", state="Selangor", district="Petaling")
        self._tutup(self.a, self._ruangan(self.a))
        h = ingatan.ambil(self.db, self.a, "kedai kopi Petaling")
        blok = ingatan.blok_prompt(h)
        self.assertIn("INGATAN PENGGUNA", blok)
        self.assertIn("Petaling", blok)
        self.assertNotIn("contoh.my", blok)
        self.assertEqual(ingatan.blok_prompt({"profil": None, "ringkasan": []}), "")

    def test_padam_ruangan_dan_akaun_memadam_ringkasan(self):
        r1 = self._ruangan(self.a)
        self._tutup(self.a, r1)
        self.db.execute("DELETE FROM rooms WHERE id=?", (r1,))
        self.assertIsNone(self.db.one("SELECT 1 FROM room_summaries WHERE room_id=?", (r1,)))
        r2 = self._ruangan(self.b)
        self._tutup(self.b, r2)
        self.db.execute("DELETE FROM users WHERE id=?", (self.b,))
        self.assertIsNone(self.db.one("SELECT 1 FROM room_summaries WHERE user_id=?", (self.b,)))


if __name__ == "__main__":
    unittest.main()
