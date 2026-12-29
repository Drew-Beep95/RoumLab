"""Ujian pautan emel: pengesahan emel dan set semula kata laluan (dokumen 8 bahagian 2.2 dan 5.2; OWASP Forgot Password Cheat Sheet)."""
import os, re, sqlite3, tempfile, unittest, datetime as dt
from unittest import mock
from app import auth
from app.db import DB
from app.tests import fakes

T0 = dt.datetime(2026, 12, 21, 12, 0, 0)
PW = "kata-laluan-panjang-1"
PW2 = "kata-laluan-baharu-22"
EMEL = "faz@contoh.my"


class TestPautan(unittest.TestCase):
    def setUp(self):
        kos = mock.patch.object(auth, "SCRYPT_N", 2 ** 10)  # kos rendah supaya ujian laju
        kos.start()
        self.addCleanup(kos.stop)
        self.db = DB()
        self.addCleanup(self.db.close)
        self.box = auth.Outbox()
        self.lim = auth.RateLimiter(clock=lambda: 1000.0)
        self.uid = auth.register_user(self.db, EMEL, PW, "Faz", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="a")

    def raw(self, indeks=-1):
        return re.search(r"t=(\S+)", self.box.messages[indeks]["body"]).group(1)

    def sah(self):
        auth.verify_email(self.db, self.raw(0), T0)

    def minta_set_semula(self, now=T0, emel=EMEL):
        return auth.request_password_reset(self.db, emel, now, self.box, self.lim, ip="b")

    # pengesahan emel
    def test_pengesahan_berjaya_dan_hanya_sekali(self):
        raw = self.raw()
        self.assertEqual(auth.verify_email(self.db, raw, T0), self.uid)
        self.assertEqual(self.db.one("SELECT verified_at v FROM users")["v"], "2026-12-21T12:00:00")
        self.assertIsNone(auth.verify_email(self.db, raw, T0))

    def test_pautan_pengesahan_tamat_selepas_24_jam(self):
        raw = self.raw()
        self.assertIsNone(auth.verify_email(self.db, raw, T0 + dt.timedelta(hours=24, seconds=1)))
        self.assertIsNone(self.db.one("SELECT verified_at v FROM users")["v"])

    def test_token_tujuan_lain_tidak_boleh_dipakai(self):
        verify = self.raw()
        self.minta_set_semula()
        reset = self.raw()
        self.assertIsNone(auth.verify_email(self.db, reset, T0))
        self.assertIsNone(auth.reset_password(self.db, verify, PW2, T0, self.box))
        self.assertIsNone(auth.redeem_login_token(self.db, reset, T0))
        self.assertIsNone(auth.redeem_login_token(self.db, verify, T0))
        # token yang ditolak kerana tujuan salah tidak dihabiskan
        self.assertEqual(auth.verify_email(self.db, verify, T0), self.uid)
        self.assertIsNotNone(auth.reset_password(self.db, reset, PW2, T0, self.box))

    def test_hantar_semula_pautan_membatalkan_pautan_lama(self):
        lama = self.raw()
        self.assertTrue(auth.request_verification(self.db, EMEL, T0, self.box, self.lim, ip="b"))
        baru = self.raw()
        self.assertNotEqual(lama, baru)
        self.assertIsNone(auth.verify_email(self.db, lama, T0))
        self.assertEqual(auth.verify_email(self.db, baru, T0), self.uid)

    def test_hantar_semula_tiada_emel_untuk_akaun_disahkan_tiada_atau_dinyahaktif(self):
        self.sah()
        n = len(self.box.messages)
        self.assertFalse(auth.request_verification(self.db, EMEL, T0, self.box, self.lim, ip="b"))
        self.assertFalse(auth.request_verification(self.db, "tiada@contoh.my", T0, self.box, self.lim, ip="b"))
        self.assertEqual(len(self.box.messages), n)
        lain = auth.register_user(self.db, "lain@contoh.my", PW, "Lain", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="c")
        auth.deactivate_user(self.db, lain, T0)
        n = len(self.box.messages)
        self.assertFalse(auth.request_verification(self.db, "lain@contoh.my", T0, self.box, self.lim, ip="c"))
        self.assertEqual(len(self.box.messages), n)

    def test_had_permintaan_pautan_per_emel(self):
        hasil = [auth.request_verification(self.db, EMEL, T0, self.box, self.lim, ip="ip%d" % i) for i in range(auth.LINK_REQUESTS_PER_EMAIL + 2)]
        self.assertEqual(hasil.count(True), auth.LINK_REQUESTS_PER_EMAIL)
        hasil = [self.minta_set_semula() for _ in range(3)]  # set semula berkongsi had pautan emel yang sama
        self.assertEqual(hasil, [False] * 3)

    # set semula kata laluan
    def test_set_semula_emel_tiada_senyap_tiada_token_tiada_emel(self):
        n, t = len(self.box.messages), self.db.one("SELECT COUNT(*) c FROM login_tokens")["c"]
        self.assertFalse(self.minta_set_semula(emel="tiada@contoh.my"))
        self.assertEqual((len(self.box.messages), self.db.one("SELECT COUNT(*) c FROM login_tokens")["c"]), (n, t))

    def test_set_semula_berjaya_tukar_kata_laluan_tamat_sesi_dan_beritahu_pemilik(self):
        self.sah()
        sesi = auth.create_session(self.db, self.uid, T0)
        self.assertTrue(self.minta_set_semula())
        mesej = self.box.messages[-1]
        self.assertEqual(mesej["to"], EMEL)
        raw = self.raw()
        r = self.db.one("SELECT token_hash, purpose FROM login_tokens WHERE purpose='reset'")
        self.assertEqual(r["token_hash"], auth.hash_token(raw))
        self.assertEqual(auth.reset_password(self.db, raw, PW2, T0, self.box), self.uid)
        self.assertIsNone(auth.validate_session(self.db, sesi, T0))
        self.assertIsNone(auth.login_with_password(self.db, EMEL, PW, T0, self.lim))
        self.assertEqual(auth.login_with_password(self.db, EMEL, PW2, T0, self.lim), self.uid)
        notis = self.box.messages[-1]
        self.assertEqual(notis["to"], EMEL)
        self.assertNotIn("t=", notis["body"])
        self.assertNotIn(PW2, notis["body"])
        self.assertNotIn(PW2, self.db.one("SELECT password_hash h FROM users")["h"])
        self.assertIsNone(auth.reset_password(self.db, raw, PW2, T0, self.box))  # sekali guna

    def test_set_semula_mengesahkan_emel_yang_belum_disahkan(self):
        self.minta_set_semula()
        auth.reset_password(self.db, self.raw(), PW2, T0, self.box)
        self.assertEqual(self.db.one("SELECT verified_at v FROM users")["v"], "2026-12-21T12:00:00")
        self.assertEqual(auth.login_with_password(self.db, EMEL, PW2, T0, self.lim), self.uid)

    def test_set_semula_membatalkan_semua_pautan_tertunggak(self):
        verify = self.raw()
        auth.issue_login_token(self.db, EMEL, T0, self.box, self.lim)  # pautan log masuk lama (hanya jika pengguna wujud)
        login = self.raw()
        self.minta_set_semula()
        auth.reset_password(self.db, self.raw(), PW2, T0, self.box)
        self.assertIsNone(auth.verify_email(self.db, verify, T0))
        self.assertIsNone(auth.redeem_login_token(self.db, login, T0))

    def test_pautan_set_semula_baharu_membatalkan_yang_lama(self):
        self.minta_set_semula()
        lama = self.raw()
        self.minta_set_semula()
        baru = self.raw()
        self.assertIsNone(auth.reset_password(self.db, lama, PW2, T0, self.box))
        self.assertEqual(auth.reset_password(self.db, baru, PW2, T0, self.box), self.uid)

    def test_pautan_set_semula_tamat_selepas_24_jam(self):
        self.minta_set_semula()
        self.assertIsNone(auth.reset_password(self.db, self.raw(), PW2, T0 + dt.timedelta(hours=25), self.box))

    def test_kata_laluan_baharu_tidak_sah_tidak_menghabiskan_pautan(self):
        self.minta_set_semula()
        raw = self.raw()
        for buruk in ("pendek", "x" * 129, "", None):
            with self.assertRaises(auth.AuthError):
                auth.reset_password(self.db, raw, buruk, T0, self.box)
        self.assertEqual(auth.reset_password(self.db, raw, PW2, T0, self.box), self.uid)

    def test_akaun_dinyahaktif_tidak_boleh_set_semula(self):
        self.minta_set_semula()
        raw = self.raw()
        auth.deactivate_user(self.db, self.uid, T0)
        n = len(self.box.messages)
        self.assertFalse(self.minta_set_semula())
        self.assertEqual(len(self.box.messages), n)
        self.assertIsNone(auth.reset_password(self.db, raw, PW2, T0, self.box))
        self.assertTrue(auth.verify_password(PW, self.db.one("SELECT password_hash h FROM users")["h"]))

    def test_token_tidak_dikenali_ditolak(self):
        self.assertIsNone(auth.reset_password(self.db, "bukan-token", PW2, T0, self.box))
        self.assertIsNone(auth.verify_email(self.db, "", T0))

    def test_pangkalan_lama_token_tanpa_tujuan_kekal_pautan_log_masuk(self):
        p = os.path.join(tempfile.mkdtemp(), "lama.db")
        c = sqlite3.connect(p)
        c.execute("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT)")
        c.execute("CREATE TABLE login_tokens (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, expires_at TEXT NOT NULL, used_at TEXT)")
        c.execute("INSERT INTO users (id, email, created_at) VALUES ('a','a@b.my','2026-12-01T00:00:00')")
        c.execute("INSERT INTO login_tokens (email, token_hash, expires_at) VALUES ('a@b.my', ?, '2027-01-01T00:00:00')", (auth.hash_token("lama"),))
        c.commit(); c.close()
        d = DB(p)
        try:
            self.assertIn("purpose", {r["name"] for r in d.conn.execute("PRAGMA table_info(login_tokens)")})
            self.assertIsNone(auth.verify_email(d, "lama", T0))
            self.assertEqual(auth.redeem_login_token(d, "lama", T0), "a")
        finally:
            d.close()


if __name__ == "__main__":
    unittest.main()
