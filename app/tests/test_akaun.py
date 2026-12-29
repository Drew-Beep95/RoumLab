"""Ujian akaun: daftar, log masuk kata laluan, ID sokongan, nyahaktif dan larangan data peribadi (peraturan 5, 2026-12-21)."""
import re, unittest, datetime as dt
from unittest import mock
from app import auth
from app.db import DB
from app.tests import fakes

T0 = dt.datetime(2026, 12, 21, 12, 0, 0)
PW = "kata-laluan-panjang-1"  # 21 aksara; minimum ialah 15


class TestAkaun(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.lim = auth.RateLimiter(clock=lambda: 1000.0)
        self.box = auth.Outbox()
        self.bil = 0
        kos = mock.patch.object(auth, "SCRYPT_N", 2 ** 10)  # kos rendah supaya ujian laju; parameter sebenar diuji dalam test_kata_laluan.py
        kos.start()
        self.addCleanup(kos.stop)

    def tearDown(self):
        self.db.close()

    def daftar(self, email="Faz@Contoh.my", pw=PW, nama="Faz", sah=True):
        """Daftar (IP berbeza setiap panggilan supaya had IP tidak mengganggu) dan, secara lalai, sahkan emel melalui pautan."""
        self.bil += 1
        uid = auth.register_user(self.db, email, pw, nama, fakes.kod_baru(self.db), T0, self.box, self.lim, ip="ip%d" % self.bil)
        if sah and uid:
            auth.verify_email(self.db, re.search(r"t=(\S+)", self.box.messages[-1]["body"]).group(1), T0)
        return uid

    def test_daftar_simpan_medan_dibenarkan(self):
        uid = self.daftar()
        r = self.db.one("SELECT * FROM users WHERE id=?", (uid,))
        self.assertEqual((r["email"], r["display_name"], r["business_name"]), ("faz@contoh.my", "Faz", None))  # nama bisnes diisi kemudian (save_business)
        self.assertEqual(r["created_at"], "2026-12-21T12:00:00")
        self.assertIsNone(r["deactivated_at"])
        self.assertRegex(r["support_id"], r"^[2-9A-HJ-NP-Z]{8}$")

    def test_kata_laluan_hanya_hash(self):
        uid = self.daftar(pw="rahsia-panjang-9")
        h = self.db.one("SELECT password_hash FROM users WHERE id=?", (uid,))["password_hash"]
        self.assertTrue(h.startswith("scrypt$"))
        self.assertNotIn("rahsia-panjang-9", h)
        self.assertTrue(auth.verify_password("rahsia-panjang-9", h))
        self.assertFalse(auth.verify_password("salah", h))

    def test_hash_berbeza_untuk_kata_laluan_sama(self):
        self.assertNotEqual(auth.hash_password("sama-sama-123"), auth.hash_password("sama-sama-123"))

    def test_emel_berganda_tidak_bocor_dan_pemilik_diberitahu(self):
        self.daftar()
        sebelum = len(self.box.messages)
        self.assertIsNone(self.daftar(email="faz@contoh.my", pw="kata-laluan-lain-99", nama="Penyerang"))
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM users")["c"], 1)
        self.assertEqual(self.db.one("SELECT display_name n FROM users")["n"], "Faz")
        self.assertEqual(len(self.box.messages), sebelum + 1)
        mesej = self.box.messages[-1]
        self.assertEqual(mesej["to"], "faz@contoh.my")
        self.assertNotIn("t=", mesej["body"])
        self.assertTrue(auth.verify_password(PW, self.db.one("SELECT password_hash h FROM users")["h"]))

    def test_had_pendaftaran_per_ip_sehari(self):
        for i in range(auth.REGISTRATIONS_PER_IP_PER_DAY):
            auth.register_user(self.db, "u%d@contoh.my" % i, PW, "U", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="1.2.3.4")
        with self.assertRaises(auth.AuthError):
            auth.register_user(self.db, "lagi@contoh.my", PW, "U", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="1.2.3.4")
        auth.register_user(self.db, "lain@contoh.my", PW, "U", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="5.6.7.8")

    def test_pendaftaran_hantar_pautan_pengesahan_dan_hash_sahaja(self):
        uid = self.daftar(sah=False)
        self.assertIsNone(self.db.one("SELECT verified_at v FROM users WHERE id=?", (uid,))["v"])
        mesej = self.box.messages[-1]
        self.assertEqual(mesej["to"], "faz@contoh.my")
        raw = re.search(r"t=(\S+)", mesej["body"]).group(1)
        r = self.db.one("SELECT token_hash, purpose FROM login_tokens")
        self.assertEqual((r["token_hash"], r["purpose"]), (auth.hash_token(raw), "verify"))
        self.assertNotIn(PW, mesej["body"])

    def test_kata_laluan_dan_nama_tidak_sah_ditolak(self):
        for pw in ("pendek", "x" * 14, "x" * 129, "", None):
            with self.assertRaises(auth.AuthError):
                self.daftar(pw=pw)
        for nama in ("", "   ", None, "a" * 41, "ab\x00c"):
            with self.assertRaises(auth.AuthError):
                self.daftar(nama=nama)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM users")["c"], 0)

    def test_log_masuk_betul_dan_salah(self):
        uid = self.daftar()
        self.assertEqual(auth.login_with_password(self.db, " FAZ@contoh.my ", PW, T0, self.lim), uid)
        self.assertIsNone(auth.login_with_password(self.db, "faz@contoh.my", "salah-salah", T0, self.lim))
        self.assertIsNone(auth.login_with_password(self.db, "tiada@contoh.my", PW, T0, self.lim))
        self.assertIsNone(auth.login_with_password(self.db, "bukan-emel", PW, T0, self.lim))

    def test_log_masuk_ditolak_sebelum_emel_disahkan(self):
        self.daftar(sah=False)
        self.assertIsNone(auth.login_with_password(self.db, "faz@contoh.my", PW, T0, self.lim))
        auth.verify_email(self.db, re.search(r"t=(\S+)", self.box.messages[-1]["body"]).group(1), T0)
        self.assertIsNotNone(auth.login_with_password(self.db, "faz@contoh.my", PW, T0, self.lim))

    def test_akaun_tanpa_kata_laluan_tidak_boleh_masuk(self):
        auth.add_user(self.db, "lama@contoh.my", T0)
        self.assertIsNone(auth.login_with_password(self.db, "lama@contoh.my", "", T0, self.lim))
        self.assertIsNone(auth.login_with_password(self.db, "lama@contoh.my", "apa-apa-saja", T0, self.lim))

    def test_had_cubaan_per_emel(self):
        self.daftar()
        for _ in range(auth.LOGIN_ATTEMPTS_PER_EMAIL):
            auth.login_with_password(self.db, "faz@contoh.my", "salah-salah", T0, self.lim)
        self.assertIsNone(auth.login_with_password(self.db, "faz@contoh.my", PW, T0, self.lim))

    def test_nyahaktif_tolak_log_masuk_sesi_dan_pautan(self):
        uid = self.daftar()
        sesi = auth.create_session(self.db, uid, T0)
        self.assertEqual(auth.validate_session(self.db, sesi, T0), uid)
        auth.deactivate_user(self.db, uid, T0)
        self.assertEqual(self.db.one("SELECT deactivated_at FROM users WHERE id=?", (uid,))["deactivated_at"], "2026-12-21T12:00:00")
        self.assertIsNone(auth.validate_session(self.db, sesi, T0))
        self.assertIsNone(auth.login_with_password(self.db, "faz@contoh.my", PW, T0, self.lim))
        box = auth.Outbox()
        auth.issue_login_token(self.db, "faz@contoh.my", T0, box, self.lim)
        if box.messages:
            raw = re.search(r"t=(\S+)", box.messages[-1]["body"]).group(1)
            self.assertIsNone(auth.redeem_login_token(self.db, raw, T0))

    def test_nyahaktif_dua_kali_kekalkan_tarikh_pertama(self):
        uid = self.daftar()
        auth.deactivate_user(self.db, uid, T0)
        auth.deactivate_user(self.db, uid, T0 + dt.timedelta(days=3))
        self.assertEqual(self.db.one("SELECT deactivated_at FROM users WHERE id=?", (uid,))["deactivated_at"], "2026-12-21T12:00:00")

    def test_id_sokongan_unik_dan_carian_abai_sengkang(self):
        ids = {self.db.one("SELECT support_id s FROM users WHERE id=?", (self.daftar(email="u%d@contoh.my" % i),))["s"] for i in range(20)}
        self.assertEqual(len(ids), 20)
        sid = ids.pop()
        uid = self.db.one("SELECT id FROM users WHERE support_id=?", (sid,))["id"]
        self.assertEqual(auth.find_by_support_id(self.db, auth.format_support_id(sid).lower() + " "), uid)
        self.assertIsNone(auth.find_by_support_id(self.db, "ZZZZ-ZZZZ"))
        self.assertIsNone(auth.find_by_support_id(self.db, ""))

    def test_add_user_juga_dapat_id_sokongan(self):
        uid = auth.add_user(self.db, "dalam@contoh.my", T0)
        self.assertRegex(self.db.one("SELECT support_id s FROM users WHERE id=?", (uid,))["s"], r"^[2-9A-HJ-NP-Z]{8}$")

    def test_tiada_lajur_data_peribadi_terlarang(self):
        cols = {r["name"] for r in self.db.conn.execute("PRAGMA table_info(users)")}
        self.assertEqual(cols, {"id", "email", "created_at", "verified_at", "last_active_at", "support_id", "password_hash",
                                "display_name", "business_name", "deactivated_at", "totp_secret_enc", "totp_enabled_at",
                                "totp_last_step", "last_state", "last_district"})  # 2FA dan ingatan lokasi (nama negeri dan daerah sahaja), dibenarkan Faz 2026-12-21; satu jenis akaun, tiada lajur jenis (Faz 2026-12-23)

    def test_pangkalan_lama_dinaikkan(self):
        import sqlite3, tempfile, os
        p = os.path.join(tempfile.mkdtemp(), "lama.db")
        c = sqlite3.connect(p)
        c.execute("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT)")
        c.execute("INSERT INTO users (id, email, created_at) VALUES ('a','a@b.my','2026-01-01T00:00:00')")
        c.commit(); c.close()
        d = DB(p)
        try:
            cols = {r["name"] for r in d.conn.execute("PRAGMA table_info(users)")}
            self.assertTrue({"support_id", "password_hash", "display_name", "business_name", "deactivated_at"} <= cols)
            self.assertEqual(d.one("SELECT email FROM users")["email"], "a@b.my")
        finally:
            d.close()


if __name__ == "__main__":
    unittest.main()
