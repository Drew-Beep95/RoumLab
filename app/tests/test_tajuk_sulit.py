"""Tajuk ruangan disulitkan (keputusan Faz 2026-12-23): lajur mentah bukan teks biasa, baca dan tulis melalui `access`, migrasi tajuk lama yang boleh diulang,
dan carian tajuk hanya pada ruangan pengguna sendiri."""
import os, sqlite3, tempfile, unittest, datetime as dt
from unittest import mock
from app import access, auth, messages, sulit
from app.db import DB

T0 = dt.datetime(2026, 12, 23, 12, 0, 0)


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T0)
        self.b = auth.add_user(self.db, "b@contoh.my", T0)

    def tearDown(self):
        self.db.close()

    def mentah(self, rid):
        return self.db.one("SELECT title FROM rooms WHERE id=?", (rid,))["title"]


class TestSulit(Asas):
    def test_lajur_mentah_bukan_teks_biasa_dan_boleh_dibaca_semula(self):
        r = access.create_room(self.db, self.a, "Kedai kek rahsia Ali", T0)
        m = self.mentah(r)
        self.assertNotIn("kek", m)
        self.assertNotIn("Ali", m)
        self.assertTrue(m.startswith("gAAAAA"))
        self.assertEqual(sulit.decrypt(m), "Kedai kek rahsia Ali")
        self.assertEqual(access.get_room(self.db, self.a, r)["title"], "Kedai kek rahsia Ali")
        self.assertEqual(access.list_rooms(self.db, self.a)[0]["title"], "Kedai kek rahsia Ali")

    def test_tajuk_dipotong_120_sebelum_disulitkan(self):
        r = access.create_room(self.db, self.a, "x" * 300, T0)
        self.assertEqual(len(access.get_room(self.db, self.a, r)["title"]), 120)

    def test_tanpa_kunci_baca_dan_tulis_tajuk_gagal_tertutup(self):
        r = access.create_room(self.db, self.a, "Rahsia", T0)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV, None)
            with self.assertRaises(sulit.SulitError):
                access.create_room(self.db, self.a, "Baharu", T0)
            with self.assertRaises(sulit.SulitError):
                access.get_room(self.db, self.a, r)
            access.check_room(self.db, self.a, r)  # semakan pemilikan tidak perlu kunci
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM rooms")["c"], 1)

    def test_check_room_403_bagi_bukan_milik_dan_tiada(self):
        r = access.create_room(self.db, self.a, "A", T0)
        for uid, rid in ((self.b, r), (self.a, "tiada")):
            with self.assertRaises(access.Forbidden):
                access.check_room(self.db, uid, rid)


class TestMigrasi(unittest.TestCase):
    def buat_lama(self, d):
        path = os.path.join(d, "lama.db")
        lama = sqlite3.connect(path)
        lama.executescript("""
CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);
CREATE TABLE rooms (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL,
  created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','closed')),
  message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0);
INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');
INSERT INTO rooms (id, user_id, title, created_at) VALUES ('r1','u','Tajuk lama satu','2026-10-01T00:00:00');
INSERT INTO rooms (id, user_id, title, created_at) VALUES ('r2','u','Tajuk lama dua','2026-10-02T00:00:00');""")
        lama.commit()
        lama.close()
        return path

    def test_tajuk_lama_disulitkan_dan_migrasi_boleh_diulang(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.buat_lama(d)
            db = DB(path)  # kunci ada dalam persekitaran ujian
            try:
                mentah = {r["id"]: r["title"] for r in db.all("SELECT id, title FROM rooms")}
                for t in mentah.values():
                    self.assertTrue(t.startswith("gAAAAA"))
                    self.assertNotIn("lama", t)
                self.assertEqual({r["title"] for r in access.list_rooms(db, "u")}, {"Tajuk lama satu", "Tajuk lama dua"})
                self.assertEqual(db.encrypt_legacy_room_titles(), 0)  # kali kedua: tiada penyulitan berganda
                self.assertEqual({r["id"]: r["title"] for r in db.all("SELECT id, title FROM rooms")}, mentah)
            finally:
                db.close()
            DB(path).close()
            baru = DB(path)
            try:
                self.assertEqual(access.get_room(baru, "u", "r1")["title"], "Tajuk lama satu")
            finally:
                baru.close()

    def test_campuran_lama_dan_sudah_disulitkan_hanya_yang_lama_disentuh(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.buat_lama(d)
            sudah = sulit.encrypt("Sudah sulit")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(sulit.KEY_ENV, None)
                tanpa = DB(path)  # tiada kunci: tiada migrasi, tajuk kekal
                try:
                    self.assertEqual(tanpa.one("SELECT title FROM rooms WHERE id='r1'")["title"], "Tajuk lama satu")
                    with self.assertRaises(sulit.SulitError):
                        access.get_room(tanpa, "u", "r1")  # gagal tertutup, bukan teks biasa
                    tanpa.execute("UPDATE rooms SET title=? WHERE id='r2'", (sudah,))
                finally:
                    tanpa.close()
            db = DB(path)
            try:
                self.assertEqual({r["id"]: r["title"] for r in access.list_rooms(db, "u")}, {"r1": "Tajuk lama satu", "r2": "Sudah sulit"})
                self.assertEqual(db.encrypt_legacy_room_titles(), 0)
            finally:
                db.close()

    def test_kunci_lain_tidak_menyulit_dua_kali(self):
        db = DB()
        try:
            uid = auth.add_user(db, "z@contoh.my", T0)
            lain = sulit.encrypt("dari kunci lain", sulit.generate_key())
            db.execute("INSERT INTO rooms (id, user_id, title, created_at) VALUES ('x',?,?,?)", (uid, lain, "2026-10-01T00:00:00"))
            self.assertEqual(db.encrypt_legacy_room_titles(), 0)
            self.assertEqual(db.one("SELECT title FROM rooms WHERE id='x'")["title"], lain)
        finally:
            db.close()


class TestCarian(Asas):
    def setUp(self):
        super().setUp()
        self.r1 = access.create_room(self.db, self.a, "Kedai Kek Ali", T0)
        self.r2 = access.create_room(self.db, self.a, "Ramalan jualan", T0 + dt.timedelta(minutes=1))
        self.rb = access.create_room(self.db, self.b, "Kedai kek Bob", T0)

    def test_padanan_abaikan_huruf_besar_dan_hanya_ruangan_sendiri(self):
        self.assertEqual([r["id"] for r in access.search_rooms(self.db, self.a, "KEK")], [self.r1])
        self.assertEqual([r["id"] for r in access.search_rooms(self.db, self.b, "kek")], [self.rb])
        self.assertEqual(access.search_rooms(self.db, self.a, "Bob"), [])

    def test_ruangan_orang_lain_tidak_pernah_muncul_dan_get_ialah_403(self):
        for q in ("", "kedai", "Bob", "%", "' OR '1'='1"):
            self.assertNotIn(self.rb, [r["id"] for r in access.search_rooms(self.db, self.a, q)])
        with self.assertRaises(access.Forbidden):
            access.get_room(self.db, self.a, self.rb)

    def test_carian_tajuk_sahaja_bukan_isi_mesej(self):
        messages.save_message(self.db, self.a, self.r2, "user", "soalan tentang durian", T0)
        self.assertEqual(access.search_rooms(self.db, self.a, "durian"), [])

    def test_kosong_memulangkan_semua_terbaharu_dahulu_dan_dihadkan_100(self):
        self.assertEqual([r["id"] for r in access.search_rooms(self.db, self.a, "")], [self.r2, self.r1])
        self.assertEqual([r["id"] for r in access.search_rooms(self.db, self.a, None)], [self.r2, self.r1])
        for i in range(150):
            access.create_room(self.db, self.a, "Lagi %d" % i, T0 + dt.timedelta(minutes=2 + i))
        self.assertEqual(len(access.search_rooms(self.db, self.a, "")), access.SEARCH_LIMIT)
        self.assertEqual(len(access.search_rooms(self.db, self.a, "lagi")), 100)
        self.assertEqual(access.SEARCH_LIMIT, 100)

    def test_hasil_ada_tajuk_dinyahsulit(self):
        h = access.search_rooms(self.db, self.a, "ramalan")[0]
        self.assertEqual((h["title"], h["status"]), ("Ramalan jualan", "active"))


if __name__ == "__main__":
    unittest.main()
