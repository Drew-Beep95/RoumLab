import re, unittest, datetime as dt
from app import auth
from app.db import DB

T0 = dt.datetime(2026, 10, 22, 12, 0, 0)


class TestAuth(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.box = auth.Outbox()
        self.lim = auth.RateLimiter(clock=lambda: 1000.0)
        self.uid = auth.add_user(self.db, "  Faz@Contoh.my ", T0)

    def tearDown(self):
        self.db.close()

    def token(self):
        return re.search(r"t=(\S+)", self.box.messages[-1]["body"]).group(1)

    def test_emel_dinormalkan_dan_satu_akaun_satu_emel(self):
        self.assertEqual(auth.add_user(self.db, "faz@contoh.my", T0), self.uid)
        self.assertEqual(self.db.one("SELECT email FROM users")["email"], "faz@contoh.my")

    def test_emel_tidak_sah_ditolak(self):
        for bad in ("", "tiada-at", "a@b", "a b@c.my", None):
            with self.assertRaises(auth.AuthError):
                auth.add_user(self.db, bad, T0)

    def test_pautan_dihantar_dan_hanya_hash_disimpan(self):
        self.assertTrue(auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim))
        raw = self.token()
        row = self.db.one("SELECT token_hash, expires_at FROM login_tokens")
        self.assertNotEqual(row["token_hash"], raw)
        self.assertEqual(row["token_hash"], auth.hash_token(raw))
        self.assertEqual(row["expires_at"], "2026-10-23T12:00:00")

    def test_emel_tidak_berdaftar_senyap_tiada_emel_dihantar(self):
        self.assertFalse(auth.issue_login_token(self.db, "orang@contoh.my", T0, self.box, self.lim))
        self.assertEqual(self.box.messages, [])
        self.assertIsNone(self.db.one("SELECT 1 FROM login_tokens"))

    def test_token_sekali_guna(self):
        auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim)
        raw = self.token()
        self.assertEqual(auth.redeem_login_token(self.db, raw, T0 + dt.timedelta(minutes=5)), self.uid)
        self.assertIsNone(auth.redeem_login_token(self.db, raw, T0 + dt.timedelta(minutes=6)))
        self.assertIsNotNone(self.db.one("SELECT verified_at FROM users WHERE verified_at IS NOT NULL"))

    def test_token_tamat_selepas_24_jam(self):
        auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim)
        raw = self.token()
        self.assertIsNone(auth.redeem_login_token(self.db, raw, T0 + dt.timedelta(hours=24)))

    def test_token_palsu_ditolak(self):
        self.assertIsNone(auth.redeem_login_token(self.db, "palsu", T0))
        self.assertIsNone(auth.redeem_login_token(self.db, "", T0))

    def test_sesi_30_hari(self):
        raw = auth.create_session(self.db, self.uid, T0)
        self.assertNotEqual(self.db.one("SELECT id FROM sessions")["id"], raw)
        self.assertEqual(auth.validate_session(self.db, raw, T0 + dt.timedelta(days=29, hours=23)), self.uid)
        self.assertIsNone(auth.validate_session(self.db, raw, T0 + dt.timedelta(days=30)))

    def test_sesi_palsu_dan_tamat_sesi(self):
        self.assertIsNone(auth.validate_session(self.db, "palsu", T0))
        self.assertIsNone(auth.validate_session(self.db, None, T0))
        raw = auth.create_session(self.db, self.uid, T0)
        auth.end_session(self.db, raw)
        self.assertIsNone(auth.validate_session(self.db, raw, T0))

    def test_had_cubaan_bagi_setiap_emel(self):
        hasil = [auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim) for _ in range(auth.LOGIN_ATTEMPTS_PER_EMAIL + 2)]
        self.assertEqual(hasil.count(True), auth.LOGIN_ATTEMPTS_PER_EMAIL)
        self.assertEqual(len(self.box.messages), auth.LOGIN_ATTEMPTS_PER_EMAIL)

    def test_had_cubaan_bagi_setiap_ip_dan_tetingkap_gelongsor(self):
        jam = [1000.0]
        lim = auth.RateLimiter(window=60, clock=lambda: jam[0])
        for i in range(auth.LOGIN_ATTEMPTS_PER_IP):
            self.assertTrue(lim.allow("ip", "1.2.3.4", auth.LOGIN_ATTEMPTS_PER_IP))
        self.assertFalse(lim.allow("ip", "1.2.3.4", auth.LOGIN_ATTEMPTS_PER_IP))
        self.assertTrue(lim.allow("ip", "5.6.7.8", auth.LOGIN_ATTEMPTS_PER_IP))
        jam[0] += 61
        self.assertTrue(lim.allow("ip", "1.2.3.4", auth.LOGIN_ATTEMPTS_PER_IP))

    def test_ip_tidak_disimpan_dalam_pangkalan(self):
        auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim, ip="203.0.113.9")
        dump = " ".join(str(tuple(r)) for t in ("users", "login_tokens", "sessions", "rooms") for r in self.db.all("SELECT * FROM %s" % t))
        self.assertNotIn("203.0.113.9", dump)

    def test_buang_token_dan_sesi_tamat(self):
        auth.issue_login_token(self.db, "faz@contoh.my", T0, self.box, self.lim)
        auth.create_session(self.db, self.uid, T0)
        self.assertEqual(auth.purge_expired(self.db, T0 + dt.timedelta(days=31)), 2)
        self.assertIsNone(self.db.one("SELECT 1 FROM login_tokens"))
        self.assertIsNone(self.db.one("SELECT 1 FROM sessions"))


if __name__ == "__main__":
    unittest.main()
