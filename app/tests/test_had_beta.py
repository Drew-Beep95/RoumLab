"""Had akaun semasa beta tertutup (Faz setuju 2026-12-22): pendaftaran ditolak sopan bila penuh, tanpa mendedahkan emel berdaftar."""
import unittest, datetime as dt
from unittest import mock
from app import auth, limits
from app.db import DB

T0 = dt.datetime(2026, 12, 22, 12, 0, 0)
KATA = "kata laluan yang panjang dan unik 2026"


class TestHadBeta(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.box = auth.Outbox()
        self.lim = auth.RateLimiter(clock=lambda: 1000.0)

    def tearDown(self):
        self.db.close()

    def daftar(self, emel, sah=True):
        uid = auth.register_user(self.db, emel, KATA, "Nama", None, T0, self.box, self.lim, ip="ip-" + emel)
        if uid and sah:
            auth.verify_email(self.db, self.pautan(), T0)
        return uid

    def pautan(self):
        return self.box.messages[-1]["body"].split("t=")[1].split()[0]

    def test_bawah_had_berjaya(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 2):
            self.assertTrue(self.daftar("a@contoh.my"))
            self.assertTrue(self.daftar("b@contoh.my"))

    def test_pada_had_ditolak_dengan_mesej_manusiawi_dan_tiada_akaun_atau_emel_baharu(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 1):
            self.daftar("a@contoh.my")
            sebelum = len(self.box.messages)
            with self.assertRaises(auth.RegistrationFull) as r:
                self.daftar("b@contoh.my")
            self.assertEqual(str(r.exception), auth.RegistrationFull.MESSAGE)
            self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM users")["n"], 1)
            self.assertEqual(len(self.box.messages), sebelum)

    def test_emel_sedia_ada_mendapat_jawapan_sama_bila_penuh(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 1):
            self.daftar("a@contoh.my")
            with self.assertRaises(auth.RegistrationFull) as baharu:
                self.daftar("b@contoh.my")
            with self.assertRaises(auth.RegistrationFull) as lama:
                self.daftar("a@contoh.my")
            self.assertEqual(str(baharu.exception), str(lama.exception))

    def test_akaun_belum_sah_tidak_dikira_tetapi_pengesahan_disekat_bila_penuh(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 1):
            self.daftar("a@contoh.my", sah=False)
            pautan_a = self.pautan()
            self.assertTrue(self.daftar("b@contoh.my"))
            with self.assertRaises(auth.RegistrationFull):
                auth.verify_email(self.db, pautan_a, T0)
            self.assertIsNone(self.db.one("SELECT verified_at FROM users WHERE email='a@contoh.my'")["verified_at"])
        with mock.patch.object(limits, "BETA_USER_CAP", 2):
            self.assertTrue(auth.verify_email(self.db, pautan_a, T0))  # pautan tidak hangus

    def test_set_semula_kata_laluan_tidak_memintas_had(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 1):
            self.daftar("a@contoh.my", sah=False)
            auth.request_password_reset(self.db, "a@contoh.my", T0, self.box, self.lim, ip="x")
            token = self.pautan()
            self.daftar("b@contoh.my")
            auth.reset_password(self.db, token, KATA + " baharu", T0, self.box)
            self.assertIsNone(self.db.one("SELECT verified_at FROM users WHERE email='a@contoh.my'")["verified_at"])

    def test_tiada_had_bila_none_dan_ia_subkelas_authError(self):
        self.assertTrue(issubclass(auth.RegistrationFull, auth.AuthError))
        with mock.patch.object(limits, "BETA_USER_CAP", None):
            self.assertTrue(self.daftar("a@contoh.my"))


if __name__ == "__main__":
    unittest.main()
