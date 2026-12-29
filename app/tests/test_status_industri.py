import os, unittest
from app import status_industri as si


class TestStatusIndustri(unittest.TestCase):
    def test_jadual_dalam_dokumen_1_sama_dengan_kod(self):
        with open(si.DOC1, encoding="utf-8") as f:
            teks = f.read()
        self.assertEqual(teks.count(si.MULA), 1)
        dalam = teks.split(si.MULA)[1].split(si.TAMAT)[0].strip("\n")
        self.assertEqual(dalam, si.jadual(), "jalankan: python3 -m app.status_industri --tulis")

    def test_satu_baris_bagi_setiap_industri_dan_jumlah_betul(self):
        from kb_loader.industri import INDUSTRI
        baris = [l for l in si.jadual().splitlines() if l.startswith("| ")]
        self.assertEqual(len(baris), 1 + len(INDUSTRI) + 1)  # tajuk, industri, jumlah (baris pemisah |---| tidak bermula "| ")
        data = [[c.strip() for c in l.strip("|").split("|")] for l in baris[1:-1]]
        jumlah = [c.strip() for c in baris[-1].strip("|").split("|")]
        self.assertEqual(int(jumlah[4]), sum(int(r[4]) for r in data))
        self.assertEqual(int(jumlah[4]), sum(int(jumlah[k]) for k in (5, 6, 7, 8)))


if __name__ == "__main__":
    unittest.main()
