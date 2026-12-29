"""Ujian parameter dan kiraan keselamatan kata laluan (keputusan Faz 2026-12-21; OWASP Password Storage Cheat Sheet, NIST SP 800-63B-4)."""
import re, unittest
from app import auth, kekuatan
from app.tests.test_limits import jadual

MIB = 1024 * 1024


class TestKataLaluan(unittest.TestCase):
    def test_parameter_scrypt_memenuhi_minimum_owasp(self):
        self.assertGreaterEqual(auth.SCRYPT_N, 2 ** 17)
        self.assertGreaterEqual(auth.SCRYPT_R, 8)
        self.assertGreaterEqual(auth.SCRYPT_P, 1)
        # had memori hashlib mesti cukup untuk parameter ini
        self.assertGreater(auth.SCRYPT_MAXMEM, kekuatan.scrypt_memory_bytes(auth.SCRYPT_N, auth.SCRYPT_R))

    def test_hash_sebenar_guna_parameter_penuh_dan_boleh_disahkan(self):
        h = auth.hash_password("kata-laluan-panjang-1")
        kind, n, r, p, salt, _ = h.split("$")
        self.assertEqual((kind, int(n), int(r), int(p)), ("scrypt", auth.SCRYPT_N, auth.SCRYPT_R, auth.SCRYPT_P))
        self.assertEqual(len(salt), 32)  # garam 16 bait
        self.assertTrue(auth.verify_password("kata-laluan-panjang-1", h))
        self.assertFalse(auth.verify_password("kata-laluan-panjang-2", h))

    def test_hash_lama_parameter_rendah_masih_boleh_disahkan(self):
        import hashlib
        salt = b"0123456789abcdef"
        lama = hashlib.scrypt(b"kata-laluan-lama-xyz", salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
        stored = "scrypt$%d$%d$%d$%s$%s" % (2 ** 14, 8, 1, salt.hex(), lama.hex())
        self.assertTrue(auth.verify_password("kata-laluan-lama-xyz", stored))

    def test_hash_rosak_ditolak_tanpa_ralat(self):
        for rosak in ("", None, "scrypt$a$b", "bcrypt$1$2$3$aa$bb", "scrypt$x$8$1$zz$yy"):
            self.assertFalse(auth.verify_password("apa-apa", rosak))

    def test_minimum_panjang_ikut_nist_untuk_kata_laluan_satu_faktor(self):
        self.assertEqual(auth.PASSWORD_MIN_LENGTH, 15)
        self.assertGreaterEqual(auth.PASSWORD_MAX_LENGTH, 64)

    def test_nilai_sepadan_dengan_jadual_dokumen_8(self):
        rows = jadual()
        nombor = lambda kunci: int(re.match(r"[\d,]+", rows[kunci]).group(0).replace(",", ""))
        self.assertEqual(nombor("password_min_length"), auth.PASSWORD_MIN_LENGTH)
        self.assertEqual(nombor("scrypt_n"), auth.SCRYPT_N)
        self.assertEqual(nombor("registrations_per_ip_per_day"), auth.REGISTRATIONS_PER_IP_PER_DAY)
        self.assertEqual(nombor("link_requests_per_email_per_hour"), auth.LINK_REQUESTS_PER_EMAIL)

    def test_kiraan_memori_scrypt(self):
        self.assertEqual(kekuatan.scrypt_memory_bytes(2 ** 14, 8), 16 * MIB)
        self.assertEqual(kekuatan.scrypt_memory_bytes(2 ** 17, 8), 128 * MIB)
        self.assertEqual(kekuatan.scrypt_memory_bytes(2 ** 17, 8) // kekuatan.scrypt_memory_bytes(2 ** 14, 8), 8)

    def test_bilangan_hash_serentak_siling_atas(self):
        n, r = auth.SCRYPT_N, auth.SCRYPT_R
        self.assertEqual(kekuatan.max_concurrent_hashes(512 * MIB, n, r), 4)
        self.assertEqual(kekuatan.max_concurrent_hashes(1024 * MIB, n, r), 8)
        self.assertEqual(kekuatan.max_concurrent_hashes(2048 * MIB, n, r), 16)

    def test_bit_ruang_carian_teori(self):
        self.assertAlmostEqual(kekuatan.search_space_bits(8), 52.44, places=2)
        self.assertAlmostEqual(kekuatan.search_space_bits(15), 98.32, places=2)
        self.assertAlmostEqual(kekuatan.search_space_bits(auth.PASSWORD_MIN_LENGTH), 98.32, places=2)
        self.assertAlmostEqual(kekuatan.grover_equivalent_bits(kekuatan.search_space_bits(15)), 49.16, places=2)
        self.assertAlmostEqual(kekuatan.search_space_bits(10, 10), 33.22, places=2)  # 10 digit sahaja


if __name__ == "__main__":
    unittest.main()
