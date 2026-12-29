import sqlite3, unittest
from app import sulit
from app.db import DB

# Peraturan 5 (diubah Faz 2026-12-21): emel, hash kata laluan, nama pengguna, nama bisnes, ID sokongan, tarikh daftar dan nyahaktif,
# serta tiga medan 2FA (rahsia TOTP disulitkan, tarikh aktif, langkah kod terakhir; Faz setuju 2FA TOTP dengan Fernet 2026-12-21).
DIBENARKAN_USERS = {"id", "email", "created_at", "verified_at", "last_active_at", "support_id", "password_hash", "display_name",
                    "business_name", "deactivated_at", "totp_secret_enc", "totp_enabled_at", "totp_last_step", "last_state", "last_district"}
DIBENARKAN_RECOVERY = {"id", "user_id", "code_hash", "used_at"}  # kod pemulihan: hash sahaja, tiada kod mentah


class TestDB(unittest.TestCase):
    def setUp(self):
        self.db = DB()

    def tearDown(self):
        self.db.close()

    def cols(self, table):
        return {r["name"] for r in self.db.all("PRAGMA table_info(%s)" % table)}

    def test_jadual_asas_wujud(self):
        names = {r["name"] for r in self.db.all("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"users", "login_tokens", "sessions", "rooms"} <= names)

    def test_pengguna_hanya_medan_dibenarkan_tiada_data_peribadi_lain(self):
        self.assertEqual(self.cols("users"), DIBENARKAN_USERS)

    def test_kod_pemulihan_hanya_hash_dan_tiada_emel(self):
        self.assertEqual(self.cols("recovery_codes"), DIBENARKAN_RECOVERY)

    def test_emel_hanya_dalam_users_dan_login_tokens(self):
        for t in ("sessions", "rooms"):
            self.assertFalse([c for c in self.cols(t) if "mail" in c], t)
        self.assertIn("email", self.cols("users"))
        self.assertIn("email", self.cols("login_tokens"))

    def test_token_disimpan_sebagai_hash_bukan_mentah(self):
        self.assertIn("token_hash", self.cols("login_tokens"))
        self.assertNotIn("token", self.cols("login_tokens"))

    def test_satu_emel_satu_akaun(self):
        self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('1','a@contoh.my','2026-10-22T00:00:00')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('2','a@contoh.my','2026-10-22T00:00:00')")

    def test_padam_pengguna_padam_sesi_dan_ruangan(self):
        self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('1','a@contoh.my','2026-10-22T00:00:00')")
        self.db.execute("INSERT INTO sessions VALUES ('h','1','2027-01-01T00:00:00')")
        self.db.execute("INSERT INTO rooms (id, user_id, title, created_at) VALUES ('r','1','t','2026-10-22T00:00:00')")
        self.db.execute("DELETE FROM users WHERE id='1'")
        self.assertIsNone(self.db.one("SELECT 1 FROM sessions"))
        self.assertIsNone(self.db.one("SELECT 1 FROM rooms"))

    def test_sesi_tanpa_pengguna_ditolak(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO sessions VALUES ('h','tiada','2027-01-01T00:00:00')")

    def test_transaksi_commit_sekali_dan_rollback_bila_gagal(self):
        self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('u1','a@b.my','2026-10-22T00:00:00')")
        with self.assertRaises(RuntimeError):
            with self.db.transaction():
                self.db.execute("UPDATE users SET email='x@b.my' WHERE id='u1'")
                self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('u2','c@d.my','2026-10-22T00:00:00')")
                raise RuntimeError("gagal di tengah")
        self.assertEqual(self.db.one("SELECT email FROM users WHERE id='u1'")["email"], "a@b.my")
        self.assertIsNone(self.db.one("SELECT id FROM users WHERE id='u2'"))
        with self.db.transaction():
            with self.db.transaction():  # disarang: hanya lapisan luar yang commit
                self.db.execute("UPDATE users SET email='y@b.my' WHERE id='u1'")
        self.assertEqual(self.db.one("SELECT email FROM users WHERE id='u1'")["email"], "y@b.my")

    def test_lajur_last_message_at_ada_dan_pangkalan_lama_dinaikkan(self):
        self.assertIn("last_message_at", self.cols("rooms"))
        import os, tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lama.db")
            lama = sqlite3.connect(path)
            lama.executescript("""
CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);
CREATE TABLE rooms (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL,
  created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','closed')),
  message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0);
INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');
INSERT INTO rooms (id, user_id, title, created_at) VALUES ('r','u','lama','2026-10-01T00:00:00');""")
            lama.commit()
            lama.close()
            baru = DB(path)
            try:
                self.assertIn("last_message_at", {r["name"] for r in baru.all("PRAGMA table_info(rooms)")})
                r = baru.one("SELECT title, last_message_at FROM rooms WHERE id='r'")
                self.assertEqual((sulit.decrypt(r["title"]), r["last_message_at"]), ("lama", None))  # tajuk lama disulitkan semasa naik taraf (2026-12-23); isi kekal
            finally:
                baru.close()
            DB(path).close()  # dibuka kali kedua tidak pecah


if __name__ == "__main__":
    unittest.main()
