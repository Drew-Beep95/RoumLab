import os, unittest, datetime as dt
from unittest import mock
from app import access, auth, messages, profil, quota, sulit, limits as L
from app.db import DB

T0 = dt.datetime(2026, 12, 22, 4, 0, 0)


class TestMessages(unittest.TestCase):
    def setUp(self):
        self.kunci = sulit.generate_key()
        env = mock.patch.dict(os.environ, {sulit.KEY_ENV: self.kunci})
        env.start()
        self.addCleanup(env.stop)
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T0)
        self.b = auth.add_user(self.db, "b@contoh.my", T0)
        self.ra = access.create_room(self.db, self.a, "Ruangan A", T0)
        self.rb = access.create_room(self.db, self.b, "Ruangan B", T0)

    def tearDown(self):
        self.db.close()

    def _tanya(self, uid, rid, masuk=1000, keluar=500):
        messages.save_message(self.db, uid, rid, "user", "Berapa modal kedai kopi?", T0)
        return messages.save_message(self.db, uid, rid, "assistant", "Jawapan.", T0, model="haiku", figures=[{"value": "RM1"}],
                                     suggested_questions=["Kira modal"], location=("Selangor", "Petaling"), location_source="question",
                                     input_tokens=masuk, output_tokens=keluar)

    def test_teks_dan_user_data_disulitkan_dalam_pangkalan(self):
        messages.save_message(self.db, self.a, self.ra, "user", "Modal saya RM5000 untuk kedai kopi", T0, user_data={"modal": 5000})
        mentah = self.db.one("SELECT text, user_data FROM messages WHERE room_id=?", (str(self.ra),))
        self.assertNotIn("kedai kopi", mentah["text"])
        self.assertNotIn("5000", mentah["user_data"])
        m = messages.list_messages(self.db, self.a, self.ra)
        self.assertEqual(m[0]["text"], "Modal saya RM5000 untuk kedai kopi")
        self.assertEqual(m[0]["user_data"], {"modal": 5000})

    def test_tanpa_kunci_mesej_tidak_disimpan(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV, None)
            with self.assertRaises(sulit.SulitError) as c:
                messages.save_message(self.db, self.a, self.ra, "assistant", "j", T0, input_tokens=10, output_tokens=5)
            self.assertIn("MESSAGES_KEY", str(c.exception))
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)
        self.assertEqual(self.db.one("SELECT message_count, tokens_used FROM rooms WHERE id=?", (str(self.ra),))["tokens_used"], 0)

    def test_kunci_tidak_sah_dan_kunci_salah(self):
        with self.assertRaises(sulit.SulitError):
            messages.save_message(self.db, self.a, self.ra, "user", "hai", T0, key="bukan-kunci")
        messages.save_message(self.db, self.a, self.ra, "user", "hai", T0)
        with self.assertRaises(sulit.SulitError):
            messages.list_messages(self.db, self.a, self.ra, key=sulit.generate_key())

    def test_simpan_dan_baca_mesej(self):
        self._tanya(self.a, self.ra)
        m = messages.list_messages(self.db, self.a, self.ra)
        self.assertEqual([x["role"] for x in m], ["user", "assistant"])
        self.assertEqual(m[1]["figures"], [{"value": "RM1"}])
        self.assertEqual((m[1]["location_state"], m[1]["location_district"], m[1]["location_source"]), ("Selangor", "Petaling", "question"))

    def test_pengguna_lain_dapat_403_untuk_semua_fungsi_ruangan(self):
        for fn in (lambda: messages.list_messages(self.db, self.b, self.ra),
                   lambda: messages.save_message(self.db, self.b, self.ra, "user", "hai", T0),
                   lambda: messages.set_room_context(self.db, self.b, self.ra, note="x"),
                   lambda: messages.get_room_context(self.db, self.b, self.ra),
                   lambda: messages.list_messages(self.db, self.b, "tiada-id")):
            with self.assertRaises(access.Forbidden) as cm:
                fn()
            self.assertEqual(cm.exception.status, 403)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)

    def test_pengawal_kaunter_ruangan_sama_dengan_jumlah_mesej(self):
        for masuk, keluar in ((1000, 500), (2000, 700), (3000, 800)):
            self._tanya(self.a, self.ra, masuk, keluar)
        self._tanya(self.b, self.rb, 50, 5)
        s = self.db.one("SELECT SUM(input_tokens+output_tokens) AS t, COUNT(*) AS n FROM messages WHERE room_id=? AND role='assistant'", (self.ra,))
        r = self.db.one("SELECT tokens_used, message_count FROM rooms WHERE id=?", (self.ra,))
        self.assertEqual((r["tokens_used"], r["message_count"]), (s["t"], s["n"]))
        self.assertEqual(r["tokens_used"], 8000)
        self.assertEqual(self.db.one("SELECT tokens_used FROM rooms WHERE id=?", (self.rb,))["tokens_used"], 55)

    def test_mesej_pengguna_tidak_mengira_token_atau_mesej_kuota(self):
        messages.save_message(self.db, self.a, self.ra, "user", "hai", T0)
        r = self.db.one("SELECT tokens_used, message_count, last_message_at FROM rooms WHERE id=?", (self.ra,))
        self.assertEqual((r["tokens_used"], r["message_count"], r["last_message_at"]), (0, 0, None))
        with self.assertRaises(ValueError):
            messages.save_message(self.db, self.a, self.ra, "user", "hai", T0, input_tokens=5)

    def test_kegagalan_separuh_jalan_tidak_meninggalkan_mesej_tanpa_kaunter(self):
        orig = quota.record_usage
        def rosak(*a, **k):
            raise RuntimeError("gagal")
        quota.record_usage = rosak
        try:
            with self.assertRaises(RuntimeError):
                messages.save_message(self.db, self.a, self.ra, "assistant", "j", T0, input_tokens=10, output_tokens=5)
        finally:
            quota.record_usage = orig
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)

    def test_input_tidak_sah(self):
        for kw in ({"role": "admin", "text": "x"}, {"role": "user", "text": "  "}, {"role": "user", "text": "x", "location_source": "gps"},
                   {"role": "assistant", "text": "x", "input_tokens": -1}):
            with self.assertRaises(ValueError):
                messages.save_message(self.db, self.a, self.ra, now=T0, **kw)

    def test_nota_topik_aktif_dan_lokasi_ruangan(self):
        self.assertEqual(messages.get_room_context(self.db, self.a, self.ra), {"note": None, "active_topic": None, "location": (None, None)})
        messages.set_room_context(self.db, self.a, self.ra, note="Kedai kopi, modal RM50k", active_topic="kedai kopi", location=("Selangor", "Petaling"))
        messages.set_room_context(self.db, self.a, self.ra, active_topic="kafe")
        c = messages.get_room_context(self.db, self.a, self.ra)
        self.assertEqual((c["note"], c["active_topic"], c["location"]), ("Kedai kopi, modal RM50k", "kafe", ("Selangor", "Petaling")))
        self.assertEqual(messages.get_room_context(self.db, self.b, self.rb)["note"], None)
        with self.assertRaises(ValueError):
            messages.set_room_context(self.db, self.a, self.ra)
        with self.assertRaises(ValueError):
            messages.set_room_context(self.db, self.a, self.ra, note="x" * (messages.MAX_NOTE + 1))

    def test_lokasi_dan_saiz_json_disahkan(self):
        for lok in (("Selangor",), "Selangor", ("a", "b", "c"), (1, "b"), ("x" * 101, None), ("", None)):
            with self.assertRaises(ValueError):
                messages.set_room_context(self.db, self.a, self.ra, location=lok)
            with self.assertRaises(ValueError):
                messages.save_message(self.db, self.a, self.ra, "user", "hai", T0, location=lok)
        messages.set_room_context(self.db, self.a, self.ra, location=(None, None))
        with self.assertRaises(ValueError):
            messages.save_message(self.db, self.a, self.ra, "assistant", "j", T0, figures=["x" * messages.MAX_JSON])
        with self.assertRaises(ValueError):
            messages.save_message(self.db, self.a, self.ra, "assistant", "j", T0, model="m" * 101)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)

    def test_padam_ruangan_dan_akaun_memadam_mesej(self):
        self._tanya(self.a, self.ra)
        self.db.execute("DELETE FROM rooms WHERE id=?", (self.ra,))
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)
        self._tanya(self.b, self.rb)
        profil.save_profile(self.db, self.b, industry="F&B")
        self.db.execute("DELETE FROM users WHERE id=?", (self.b,))
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM messages")["n"], 0)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM business_profiles")["n"], 0)

    def test_ruangan_penuh_masih_ditolak_oleh_kuota(self):
        self._tanya(self.a, self.ra, L.TOKENS_PER_REGISTERED_ROOM, 0)
        with self.assertRaises(quota.QuotaExceeded):
            quota.check_message(self.db, self.a, self.ra)


class TestProfil(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T0)
        self.b = auth.add_user(self.db, "b@contoh.my", T0)

    def tearDown(self):
        self.db.close()

    def test_simpan_kemas_kini_dan_asingan_pengguna(self):
        self.assertIsNone(profil.get_profile(self.db, self.a))
        profil.save_profile(self.db, self.a, "F&B", "Selangor", "Petaling", "kedua-dua", ["B40", "M40"], 3)
        profil.save_profile(self.db, self.a, "F&B", "Selangor", "Klang", "online", ["M40"], 4)
        p = profil.get_profile(self.db, self.a)
        self.assertEqual((p["district"], p["channels"], p["target_customers"], p["years_in_business"]), ("Klang", "online", ["M40"], 4))
        self.assertIsNone(profil.get_profile(self.db, self.b))
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM business_profiles")["n"], 1)

    def test_input_tidak_sah(self):
        for kw in ({"channels": "kedai"}, {"target_customers": ["B50"]}, {"target_customers": []}, {"years_in_business": -1},
                   {"years_in_business": True}, {"industry": " "}):
            with self.assertRaises(ValueError):
                profil.save_profile(self.db, self.a, **kw)
        with self.assertRaises(ValueError):
            profil.save_profile(self.db, "tiada", industry="F&B")


class TestMigrasi(unittest.TestCase):
    def test_pangkalan_lama_dinaikkan(self):
        import sqlite3, tempfile, os
        d = tempfile.mkdtemp()
        p = os.path.join(d, "lama.db")
        c = sqlite3.connect(p)
        c.executescript("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);"
                        "CREATE TABLE rooms (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL, created_at TEXT NOT NULL,"
                        " status TEXT NOT NULL DEFAULT 'active', message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0);")
        c.commit(); c.close()
        db = DB(p)
        cols = {r["name"] for r in db.all("PRAGMA table_info(rooms)")}
        self.assertTrue({"note", "active_topic", "location_state", "location_district"} <= cols)
        jadual = {r["name"] for r in db.all("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"messages", "business_profiles"} <= jadual)
        db.close()
        DB(p).close()  # kali kedua tidak gagal


if __name__ == "__main__":
    unittest.main()
