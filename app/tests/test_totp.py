"""Ujian modul TOTP (app/totp.py): vektor ujian rasmi RFC 6238, tetingkap masa, penyulitan Fernet dan kod pemulihan (2FA, 2026-12-21)."""
import base64, os, unittest, datetime as dt
from unittest import mock
from app import totp

EPOCH = dt.datetime(1970, 1, 1)
# RFC 6238 lampiran B: rahsia ASCII "12345678901234567890", SHA-1. Nilai asal 8 digit; 6 digit ialah 6 digit terakhirnya.
RFC_SECRET = base64.b32encode(b"12345678901234567890").decode().rstrip("=")
RFC_VEKTOR = {59: "94287082", 1111111109: "07081804", 1111111111: "14050471", 1234567890: "89005924",
              2000000000: "69279037", 20000000000: "65353130"}


def pada(saat):
    return EPOCH + dt.timedelta(seconds=saat)


class TestTotp(unittest.TestCase):
    def test_vektor_rfc_6238(self):
        for saat, lapan in RFC_VEKTOR.items():
            self.assertEqual(totp.code_at(RFC_SECRET, pada(saat)), lapan[-6:], saat)
            self.assertEqual(totp.hotp(RFC_SECRET, totp.step_of(pada(saat)), 8), lapan, saat)

    def test_rahsia_dijana_rawak_base32_tanpa_pad(self):
        a, b = totp.generate_secret(), totp.generate_secret()
        self.assertNotEqual(a, b)
        self.assertRegex(a, r"^[A-Z2-7]{32}$")  # 20 bait = 160 bit
        self.assertEqual(len(totp._secret_bytes(a)), 20)

    def test_kod_betul_diterima_dan_tetingkap_satu_langkah(self):
        now = pada(1700000000)
        s = totp.step_of(now)
        for langkah, diterima in ((s, True), (s - 1, True), (s + 1, True), (s - 2, False), (s + 2, False)):
            self.assertEqual(totp.match_step(RFC_SECRET, totp.hotp(RFC_SECRET, langkah), now) == langkah, diterima, langkah - s)

    def test_kod_yang_sama_tidak_diterima_dua_kali(self):
        now = pada(1700000000)
        s = totp.step_of(now)
        kod = totp.hotp(RFC_SECRET, s)
        self.assertEqual(totp.match_step(RFC_SECRET, kod, now, last_step=s - 1), s)
        self.assertIsNone(totp.match_step(RFC_SECRET, kod, now, last_step=s))
        self.assertIsNone(totp.match_step(RFC_SECRET, kod, now, last_step=s + 1))

    def test_bentuk_kod_tidak_sah_ditolak(self):
        now = pada(1700000000)
        betul = totp.code_at(RFC_SECRET, now)
        self.assertEqual(totp.match_step(RFC_SECRET, " %s %s " % (betul[:3], betul[3:]), now), totp.step_of(now))  # ruang diabaikan
        for buruk in (None, "", "12345", betul + "0", "abcdef", betul[:5] + "x"):
            self.assertIsNone(totp.match_step(RFC_SECRET, buruk, now), buruk)

    def test_uri_otpauth(self):
        u = totp.otpauth_uri("ABCDEF", "faz@contoh.my")
        self.assertTrue(u.startswith("otpauth://totp/"))
        self.assertIn("secret=ABCDEF", u)
        self.assertIn("issuer=Marketing%20Tools", u)
        self.assertNotIn(" ", u)
        self.assertIn("faz%40contoh.my", u)


class TestPenyulitan(unittest.TestCase):
    def setUp(self):
        self.key = totp.generate_key()

    def test_sulit_dan_buka_semula(self):
        s = totp.generate_secret()
        sulit = totp.encrypt_secret(s, self.key)
        self.assertNotIn(s, sulit)
        self.assertEqual(totp.decrypt_secret(sulit, self.key), s)

    def test_sulit_sama_dua_kali_beri_teks_berbeza(self):
        self.assertNotEqual(totp.encrypt_secret("ABC", self.key), totp.encrypt_secret("ABC", self.key))

    def test_kunci_salah_gagal(self):
        sulit = totp.encrypt_secret("ABC", self.key)
        with self.assertRaises(totp.TotpError):
            totp.decrypt_secret(sulit, totp.generate_key())

    def test_teks_rosak_gagal(self):
        with self.assertRaises(totp.TotpError):
            totp.decrypt_secret("bukan-token-fernet", self.key)

    def test_kunci_tiada_atau_tidak_sah_gagal_dengan_jelas(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(totp.KEY_ENV, None)
            with self.assertRaises(totp.TotpError) as c:
                totp.encrypt_secret("ABC")
            self.assertIn("TOTP_KEY", str(c.exception))
        with self.assertRaises(totp.TotpError):
            totp.encrypt_secret("ABC", "bukan-kunci")

    def test_kunci_dibaca_daripada_persekitaran(self):
        with mock.patch.dict(os.environ, {totp.KEY_ENV: self.key}):
            sulit = totp.encrypt_secret("ABC")
        self.assertEqual(totp.decrypt_secret(sulit, self.key), "ABC")


class TestKodPemulihan(unittest.TestCase):
    def test_sepuluh_kod_unik_bentuk_betul(self):
        kod = totp.new_recovery_codes()
        self.assertEqual(len(kod), totp.RECOVERY_CODE_COUNT)
        self.assertEqual(len(set(kod)), len(kod))
        for k in kod:
            self.assertRegex(k, r"^[2-9A-HJ-NP-Z]{10}$")

    def test_format_dan_normalisasi(self):
        k = "ABCDE23456"
        self.assertEqual(totp.format_recovery_code(k), "ABCDE-23456")
        for variasi in ("ABCDE-23456", "abcde 23456", " abcde23456 "):
            self.assertEqual(totp.normalise_recovery_code(variasi), k)
        for buruk in (None, "", "ABCDE-2345", "ABCDE-23450", "ABCDE-234567"):  # 0 tiada dalam abjad
            self.assertEqual(totp.normalise_recovery_code(buruk), "", buruk)

    def test_hash_tidak_mengandungi_kod(self):
        h = totp.hash_recovery_code("ABCDE23456")
        self.assertNotIn("ABCDE23456", h)
        self.assertEqual(len(h), 64)


if __name__ == "__main__":
    unittest.main()
