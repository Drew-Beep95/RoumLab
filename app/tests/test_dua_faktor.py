"""Ujian 2FA TOTP pada akaun (2026-12-21): hidupkan, log masuk dua langkah, kod pemulihan, matikan, had cubaan dan pangkalan lama."""
import os, re, sqlite3, tempfile, unittest, datetime as dt
from unittest import mock
from app import auth, totp
from app.db import DB
from app.tests import fakes

T0 = dt.datetime(2026, 12, 21, 12, 0, 0)
PW = "kata-laluan-panjang-1"
EMEL = "faz@contoh.my"


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.jam = [1000.0]
        self.lim = auth.RateLimiter(clock=lambda: self.jam[0])
        self.box = auth.Outbox()
        self.key = totp.generate_key()
        for nama, nilai in (("SCRYPT_N", 2 ** 10), ("LOGIN_ATTEMPTS_PER_EMAIL", 100), ("LOGIN_ATTEMPTS_PER_IP", 100)):
            p = mock.patch.object(auth, nama, nilai)
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.db.close()

    def daftar(self, emel=EMEL):
        uid = auth.register_user(self.db, emel, PW, "Faz", fakes.kod_baru(self.db), T0, self.box, self.lim, ip="ip-" + emel)
        auth.verify_email(self.db, re.search(r"t=(\S+)", self.box.messages[-1]["body"]).group(1), T0)
        return uid

    def aktifkan(self, emel=EMEL):
        """Daftar, sahkan emel dan hidupkan 2FA. Pulang (user_id, rahsia, kod pemulihan)."""
        uid = self.daftar(emel)
        secret, _ = auth.begin_totp_setup(self.db, uid, self.key)
        kod = auth.confirm_totp_setup(self.db, uid, totp.code_at(secret, T0), T0, self.lim, self.key)
        return uid, secret, kod

    def masuk(self, kod=None, now=T0, pw=PW):
        return auth.login(self.db, EMEL, pw, now, self.lim, "ip-x", kod, self.key)

    def baris(self, uid):
        return self.db.one("SELECT * FROM users WHERE id=?", (uid,))


class TestHidupkan(Asas):
    def test_rahsia_disimpan_disulitkan_dan_belum_aktif(self):
        uid = self.daftar()
        secret, uri = auth.begin_totp_setup(self.db, uid, self.key)
        r = self.baris(uid)
        self.assertNotIn(secret, r["totp_secret_enc"])
        self.assertEqual(totp.decrypt_secret(r["totp_secret_enc"], self.key), secret)
        self.assertIsNone(r["totp_enabled_at"])
        self.assertFalse(auth.totp_enabled(self.db, uid))
        self.assertIn("secret=" + secret, uri)
        self.assertEqual(self.masuk()[0], auth.LOGIN_OK)  # belum aktif: log masuk biasa

    def test_kod_salah_tidak_mengaktifkan(self):
        uid = self.daftar()
        secret, _ = auth.begin_totp_setup(self.db, uid, self.key)
        with self.assertRaises(auth.AuthError):
            auth.confirm_totp_setup(self.db, uid, "000000" if totp.code_at(secret, T0) != "000000" else "111111", T0, self.lim, self.key)
        self.assertFalse(auth.totp_enabled(self.db, uid))
        self.assertEqual(auth.recovery_codes_left(self.db, uid), 0)

    def test_sahkan_aktifkan_dan_beri_sepuluh_kod_pemulihan(self):
        uid, secret, kod = self.aktifkan()
        self.assertTrue(auth.totp_enabled(self.db, uid))
        self.assertEqual(len(kod), 10)
        self.assertEqual(auth.recovery_codes_left(self.db, uid), 10)
        simpan = " ".join(r["code_hash"] for r in self.db.all("SELECT code_hash FROM recovery_codes"))
        for k in kod:
            self.assertNotIn(k.replace("-", ""), simpan)  # hanya hash disimpan

    def test_tiada_persediaan_menunggu_atau_sudah_aktif(self):
        uid = self.daftar()
        with self.assertRaises(auth.AuthError):
            auth.confirm_totp_setup(self.db, uid, "123456", T0, self.lim, self.key)
        uid2, secret, _ = self.aktifkan("lain@contoh.my")
        with self.assertRaises(auth.AuthError):
            auth.begin_totp_setup(self.db, uid2, self.key)
        with self.assertRaises(auth.AuthError):
            auth.confirm_totp_setup(self.db, uid2, totp.code_at(secret, T0), T0, self.lim, self.key)

    def test_mula_semula_menggantikan_rahsia_menunggu(self):
        uid = self.daftar()
        s1, _ = auth.begin_totp_setup(self.db, uid, self.key)
        s2, _ = auth.begin_totp_setup(self.db, uid, self.key)
        self.assertNotEqual(s1, s2)
        auth.confirm_totp_setup(self.db, uid, totp.code_at(s2, T0), T0, self.lim, self.key)
        self.assertTrue(auth.totp_enabled(self.db, uid))

    def test_akaun_dinyahaktif_tidak_boleh_mula(self):
        uid = self.daftar()
        auth.deactivate_user(self.db, uid, T0)
        with self.assertRaises(auth.AuthError):
            auth.begin_totp_setup(self.db, uid, self.key)

    def test_tanpa_kunci_gagal_dengan_jelas(self):
        uid = self.daftar()
        with mock.patch.dict(os.environ):
            os.environ.pop(totp.KEY_ENV, None)
            with self.assertRaises(totp.TotpError):
                auth.begin_totp_setup(self.db, uid)
        self.assertIsNone(self.baris(uid)["totp_secret_enc"])


class TestLogMasuk(Asas):
    def setUp(self):
        super().setUp()
        self.uid, self.secret, self.pulih = self.aktifkan()

    def kod(self, now):
        return totp.code_at(self.secret, now)

    def test_tanpa_kod_diminta_kod_dan_tiada_user_id(self):
        self.assertEqual(self.masuk(), (auth.LOGIN_NEEDS_CODE, None))

    def test_login_with_password_tidak_boleh_memintas_2fa(self):
        self.assertIsNone(auth.login_with_password(self.db, EMEL, PW, T0, self.lim, "ip-x"))
        self.assertIsNone(auth.login_with_password(self.db, EMEL, PW, T0, self.lim, "ip-x", "bukan-kod", self.key))
        t1 = T0 + dt.timedelta(seconds=60)
        self.assertEqual(auth.login_with_password(self.db, EMEL, PW, t1, self.lim, "ip-x", self.kod(t1), self.key), self.uid)

    def test_kata_laluan_salah_tidak_mendedahkan_2fa(self):
        self.assertEqual(self.masuk(self.kod(T0), pw="salah-salah-salah"), (auth.LOGIN_FAILED, None))
        self.assertEqual(self.masuk(pw="salah-salah-salah"), (auth.LOGIN_FAILED, None))  # bukan perlu_kod

    def test_kod_betul_masuk_kod_salah_gagal(self):
        t1 = T0 + dt.timedelta(seconds=60)
        betul = self.kod(t1)
        salah = "%06d" % ((int(betul) + 1) % 1000000)
        self.assertEqual(self.masuk(salah, t1), (auth.LOGIN_FAILED, None))
        self.assertEqual(self.masuk(betul, t1), (auth.LOGIN_OK, self.uid))

    def test_kod_tidak_boleh_dipakai_dua_kali(self):
        t1 = T0 + dt.timedelta(seconds=60)
        kod = self.kod(t1)
        self.assertEqual(self.masuk(kod, t1)[0], auth.LOGIN_OK)
        self.assertEqual(self.masuk(kod, t1 + dt.timedelta(seconds=5))[0], auth.LOGIN_FAILED)
        t2 = t1 + dt.timedelta(seconds=30)
        self.assertEqual(self.masuk(self.kod(t2), t2)[0], auth.LOGIN_OK)  # langkah seterusnya diterima

    def test_kod_yang_dipakai_semasa_persediaan_tidak_boleh_dipakai_semula(self):
        self.assertEqual(self.masuk(self.kod(T0), T0)[0], auth.LOGIN_FAILED)

    def test_tetingkap_satu_langkah_sahaja(self):
        t1 = T0 + dt.timedelta(seconds=120)
        depan = totp.hotp(self.secret, totp.step_of(t1) + 1)
        jauh = totp.hotp(self.secret, totp.step_of(t1) + 2)
        self.assertEqual(self.masuk(jauh, t1)[0], auth.LOGIN_FAILED)
        self.assertEqual(self.masuk(depan, t1)[0], auth.LOGIN_OK)

    def test_kod_pemulihan_sekali_guna_dan_toleran_bentuk(self):
        k = self.pulih[0]
        self.assertEqual(self.masuk(k.lower().replace("-", " "))[0], auth.LOGIN_OK)
        self.assertEqual(auth.recovery_codes_left(self.db, self.uid), 9)
        self.assertEqual(self.masuk(k)[0], auth.LOGIN_FAILED)  # sudah dipakai
        self.assertEqual(self.masuk(self.pulih[1])[0], auth.LOGIN_OK)

    def test_kod_pemulihan_bukan_milik_akaun_lain(self):
        uid2, _, pulih2 = self.aktifkan("lain@contoh.my")
        self.assertEqual(self.masuk(pulih2[0])[0], auth.LOGIN_FAILED)
        self.assertEqual(auth.recovery_codes_left(self.db, uid2), 10)

    def test_had_cubaan_kod_dan_pulih_selepas_tetingkap(self):
        for _ in range(auth.TOTP_ATTEMPTS_PER_USER):
            self.assertEqual(self.masuk("000000")[0], auth.LOGIN_FAILED)
        t1 = T0 + dt.timedelta(seconds=60)
        self.assertEqual(self.masuk(self.kod(t1), t1)[0], auth.LOGIN_FAILED)  # kod betul pun ditolak kerana had
        self.jam[0] += auth.LOGIN_ATTEMPT_WINDOW_SECONDS + 1
        self.assertEqual(self.masuk(self.kod(t1), t1)[0], auth.LOGIN_OK)

    def test_kunci_hilang_log_masuk_gagal_tertutup(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(totp.KEY_ENV, None)
            with self.assertRaises(totp.TotpError):
                auth.login(self.db, EMEL, PW, T0, self.lim, "ip-x", "123456")

    def test_set_semula_kata_laluan_tidak_memintas_2fa(self):
        auth.request_password_reset(self.db, EMEL, T0, self.box, self.lim, "ip-y")
        raw = re.search(r"t=(\S+)", self.box.messages[-1]["body"]).group(1)
        auth.reset_password(self.db, raw, "kata-laluan-baharu-77", T0, self.box)
        self.assertEqual(auth.login(self.db, EMEL, "kata-laluan-baharu-77", T0, self.lim, "ip-x", None, self.key), (auth.LOGIN_NEEDS_CODE, None))


class TestMatikanDanJanaSemula(Asas):
    def setUp(self):
        super().setUp()
        self.uid, self.secret, self.pulih = self.aktifkan()
        self.t1 = T0 + dt.timedelta(seconds=60)

    def test_matikan_perlu_kata_laluan_dan_kod(self):
        kod = totp.code_at(self.secret, self.t1)
        with self.assertRaises(auth.AuthError):
            auth.disable_totp(self.db, self.uid, "salah-salah-salah", kod, self.t1, self.lim, self.box, self.key)
        with self.assertRaises(auth.AuthError):
            auth.disable_totp(self.db, self.uid, PW, "000000", self.t1, self.lim, self.box, self.key)
        self.assertTrue(auth.totp_enabled(self.db, self.uid))

    def test_matikan_bersih_dan_beritahu_pemilik(self):
        sebelum = len(self.box.messages)
        auth.disable_totp(self.db, self.uid, PW, totp.code_at(self.secret, self.t1), self.t1, self.lim, self.box, self.key)
        r = self.baris(self.uid)
        self.assertEqual((r["totp_secret_enc"], r["totp_enabled_at"], r["totp_last_step"]), (None, None, None))
        self.assertEqual(auth.recovery_codes_left(self.db, self.uid), 0)
        self.assertEqual(len(self.box.messages), sebelum + 1)
        self.assertEqual(self.box.messages[-1]["to"], EMEL)
        self.assertNotIn(self.secret, self.box.messages[-1]["body"])
        self.assertEqual(self.masuk(None, self.t1), (auth.LOGIN_OK, self.uid))

    def test_matikan_dengan_kod_pemulihan(self):
        auth.disable_totp(self.db, self.uid, PW, self.pulih[2], self.t1, self.lim, self.box, self.key)
        self.assertFalse(auth.totp_enabled(self.db, self.uid))

    def test_matikan_bila_tidak_aktif_ditolak(self):
        uid2 = self.daftar("lain@contoh.my")
        with self.assertRaises(auth.AuthError):
            auth.disable_totp(self.db, uid2, PW, "123456", self.t1, self.lim, self.box, self.key)

    def test_had_cubaan_pada_tindakan_sensitif(self):
        for _ in range(auth.TOTP_ATTEMPTS_PER_USER):
            with self.assertRaises(auth.AuthError):
                auth.disable_totp(self.db, self.uid, "salah-salah-salah", "000000", self.t1, self.lim, self.box, self.key)
        with self.assertRaises(auth.AuthError) as c:
            auth.disable_totp(self.db, self.uid, PW, totp.code_at(self.secret, self.t1), self.t1, self.lim, self.box, self.key)
        self.assertIn("terlalu banyak", str(c.exception))
        self.assertTrue(auth.totp_enabled(self.db, self.uid))

    def test_jana_semula_kod_pemulihan(self):
        self.assertEqual(self.masuk(self.pulih[0])[0], auth.LOGIN_OK)  # guna satu kod dahulu
        baru = auth.regenerate_recovery_codes(self.db, self.uid, PW, totp.code_at(self.secret, self.t1), self.t1, self.lim, self.key)
        self.assertEqual(len(baru), 10)
        self.assertEqual(auth.recovery_codes_left(self.db, self.uid), 10)
        self.assertEqual(self.masuk(self.pulih[1])[0], auth.LOGIN_FAILED)  # kod lama terbatal
        self.assertEqual(self.masuk(baru[0])[0], auth.LOGIN_OK)

    def test_jana_semula_tidak_menerima_kod_pemulihan(self):
        with self.assertRaises(auth.AuthError):
            auth.regenerate_recovery_codes(self.db, self.uid, PW, self.pulih[0], self.t1, self.lim, self.key)
        self.assertEqual(auth.recovery_codes_left(self.db, self.uid), 10)


class TestPangkalan(Asas):
    def test_padam_pengguna_padam_kod_pemulihan(self):
        uid, _, _ = self.aktifkan()
        self.db.execute("DELETE FROM users WHERE id=?", (uid,))
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM recovery_codes")["c"], 0)

    def test_pangkalan_lama_dinaikkan_dengan_lajur_2fa(self):
        with tempfile.TemporaryDirectory() as d:
            fail = os.path.join(d, "lama.db")
            c = sqlite3.connect(fail)
            c.executescript("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);"
                            "INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');")
            c.commit()
            c.close()
            db = DB(fail)
            try:
                cols = {r["name"] for r in db.all("PRAGMA table_info(users)")}
                self.assertTrue({"totp_secret_enc", "totp_enabled_at", "totp_last_step"} <= cols)
                self.assertEqual(db.one("SELECT totp_enabled_at t FROM users")["t"], None)
                self.assertEqual(db.one("SELECT COUNT(*) c FROM recovery_codes")["c"], 0)
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
