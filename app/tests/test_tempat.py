"""Penduduk dan belanja isi rumah mengikut kawasan (geo-data/penduduk-belanja-2024.csv, OpenDOSM)."""
import csv, os, unittest

FAIL = os.path.join(os.path.dirname(__file__), "..", "..", "geo-data", "penduduk-belanja-2024.csv")


class Tempat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(FAIL, encoding="utf-8", newline="") as f:
            cls.r = list(csv.DictReader(f))

    def test_liputan(self):
        """222 parlimen, 600 DUN; hanya 13 parlimen Wilayah Persekutuan tiada DUN."""
        self.assertEqual(len({x["kod_parlimen"] for x in self.r}), 222)
        self.assertEqual(sum(bool(x["dun"]) for x in self.r), 600)
        tiada = [x for x in self.r if not x["dun"]]
        self.assertEqual((len(tiada), {x["negeri"][:4] for x in tiada}), (13, {"W.P."}))
        self.assertEqual(len({(x["negeri"], x["kod_parlimen"], x["kod_dun"]) for x in self.r}), len(self.r))

    def test_nilai_munasabah(self):
        """Jumlah penduduk menyamai Malaysia 2024 dalam data itu, dan tiada nilai kosong."""
        self.assertTrue(all(int(x["penduduk"]) > 1000 and 1000 < int(x["belanja_isi_rumah_rm"]) < 30000 for x in self.r))
        self.assertAlmostEqual(sum(int(x["penduduk"]) for x in self.r) / 1e6, 34.1, 0)


if __name__ == "__main__":
    unittest.main()
