"""Terma dan Dasar Privasi (`web/src/undang.js`): kedua-dua bahasa sepadan, penerima luar negara dinyatakan, dan draf tidak boleh ditanda terbit tanpa pengendali dan emel."""
import re, unittest
from app import limits
from app.tests.test_rules import read


class TestUndang(unittest.TestCase):
    def setUp(self):
        self.t = read("web", "src", "undang.js")
        self.bm = re.findall(r"\n    bm: \{(.*?)\n    \},", self.t, re.S)
        self.en = re.findall(r"\n    en: \{(.*?)\n    \},", self.t, re.S)

    def test_dua_bahasa_sama_bentuk(self):
        self.assertEqual((len(self.bm), len(self.en)), (2, 2))
        for a, b in zip(self.bm, self.en):
            self.assertEqual([re.match(r" *", x).end() for x in a.splitlines()], [re.match(r" *", x).end() for x in b.splitlines()])

    def test_penerima_dinyatakan(self):
        for t in (self.bm[0], self.en[0]):
            for nama in ("Anthropic", "Railway", "Voyage AI"):
                self.assertIn(nama, t)

    def test_tiada_sengkang(self):
        self.assertNotRegex(self.t, "[\u2013\u2014]")

    def test_versi_terbit_perlu_pengendali_dan_emel(self):
        if not limits.PRIVACY_NOTICE_VERSION.startswith("draf"):
            self.assertNotIn('SYARIKAT = ""', self.t)
            self.assertNotIn('EMEL = ""', self.t)
