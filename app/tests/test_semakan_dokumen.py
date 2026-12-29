"""Ujian semakan dokumen (app/kamus/dokumen.py): kod membaiki yang mekanikal dan hanya menanda ejaan untuk disemak. Ini ujian pertama
dalam senarai binaan kamus dan asas ujian ejaan peraturan 9. Penapis sengkang dipakai semula daripada app/style.py."""
import glob, os, unittest
from app import style
from app.kamus import baca, dokumen

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EM, EN = chr(0x2014), chr(0x2013)  # dibina daripada kod supaya fail ujian ini sendiri tiada sengkang em atau en


class TestPembaikanMekanikal(unittest.TestCase):
    def test_sengkang_em_dan_en_dibaiki_guna_penapis_style(self):
        t = "Kos RM5 %s RM8 sebulan.\nPilihan A %s ringan %s murah." % (EN, EM, EM)
        h = dokumen.semak(t)
        self.assertFalse(style.has_dash(h.teks))
        self.assertEqual(h.teks, "\n".join(style.strip_dashes(b) for b in t.split("\n")))  # hasil sama dengan style.strip_dashes
        self.assertEqual([x[:2] for x in h.dibaiki], [(1, "sengkang"), (2, "sengkang")])
        self.assertIn("RM5 hingga RM8", h.teks)

    def test_penanda_senarai_dan_kod_tidak_disentuh(self):
        t = "- item satu %s dua\n1. langkah %s tiga\n```\nkod %s mentah\n```\nGuna `a %s b` di sini %s ya." % (EM, EM, EM, EM, EM)
        h = dokumen.semak(t)
        baris = h.teks.split("\n")
        self.assertTrue(baris[0].startswith("- item satu"))
        self.assertTrue(baris[1].startswith("1. langkah"))
        self.assertEqual(baris[3], "kod %s mentah" % EM)  # dalam blok berpagar
        self.assertIn("`a %s b`" % EM, baris[5])  # kod sebaris
        self.assertFalse(style.has_dash(baris[5].replace("`a %s b`" % EM, "")))
        self.assertEqual(len(h.dibaiki), 3)

    def test_teks_bersih_tidak_berubah(self):
        t = "# Tajuk\n\n- Bersumber, Anggaran dan Lapuk.\n| a | b |\n|---|---|\n| 2024-12 | e-commerce |\n"
        h = dokumen.semak(t)
        self.assertEqual((h.teks, h.dibaiki), (t, []))

    def test_frasa_basi_dengan_gantian_dibaiki_tanpa_gantian_ditanda(self):
        h = dokumen.semak("Ini model lama kita.")
        self.assertEqual(h.teks, "Ini model lama kita.")  # tiada gantian tetap: tidak diubah
        self.assertEqual([(x.perkataan, x.baris) for x in h.disemak], [("model lama", 1)])
        asal = baca._DATA["frasa_basi"]
        baca._DATA["frasa_basi"] = [{"frasa": "kadnya", "ganti": "kad itu"}]
        try:
            h = dokumen.semak("Lihat kadnya sekarang.")
            self.assertEqual(h.teks, "Lihat kad itu sekarang.")
            self.assertEqual(h.dibaiki, [(1, "frasa basi", "kadnya", "kad itu")])
        finally:
            baca._DATA["frasa_basi"] = asal


class TestTandaEjaanUntukDisemak(unittest.TestCase):
    def test_salah_eja_perkataan_kamus_ditanda_tidak_dibaiki(self):
        t = "Label Bersumbr dan dimasukan pengguna serta anggarann."
        h = dokumen.semak(t)
        self.assertEqual(h.teks, t)  # ejaan TIDAK dibaiki oleh kod
        ditanda = {x.perkataan: x.cadangan for x in h.disemak}
        self.assertEqual(ditanda, {"Bersumbr": "Bersumber", "dimasukan": "Dimasukkan pengguna", "anggarann": "Anggaran"})

    def test_perkataan_betul_tidak_ditanda(self):
        h = dokumen.semak("Bersumber, Anggaran, Lapuk, pelanggan, permulaan, dimasukkan pengguna dan jualan.")
        self.assertEqual(h.disemak, [])

    def test_nama_medan_salah_ditanda_dan_betul_tidak(self):
        h = dokumen.semak("Medan unit_prise dan unit_price serta `unit_prize` dalam kod.")
        self.assertEqual([(x.perkataan, x.cadangan) for x in h.disemak], [("unit_prise", "unit_price")])

    def test_perkataan_pendek_dan_lazim_tidak_ditanda(self):
        h = dokumen.semak("Bukan model tetapi bulan modal.")  # bukan/bulan dan model/modal berbeza satu huruf tetapi sah
        self.assertEqual(h.disemak, [])

    def test_korpus_menyisih_perkataan_sah_yang_lazim(self):
        t = "Cadangan cadangan cadangan Bersumbr"
        tanpa = {x.perkataan for x in dokumen.semak("Cadangan lain.").disemak}
        self.assertIn("Cadangan", tanpa)  # tanpa korpus, "cadangan" berbeza satu huruf daripada "cawangan"
        korpus = dokumen.kumpul_korpus("cadangan " * 5)
        h = dokumen.semak("Cadangan lain dan Bersumbr.", korpus)
        self.assertEqual([x.perkataan for x in h.disemak], ["Bersumbr"])

    def test_perkataan_sama_berturut_ditanda(self):
        h = dokumen.semak("Ini ini ialah ujian.\nVoyage voyage-3 sah.")
        self.assertEqual([(x.baris, x.sebab) for x in h.disemak], [(1, "perkataan sama berturut-turut")])

    def test_nombor_baris_betul_dan_kod_diabaikan(self):
        h = dokumen.semak("baris satu\n```\nBersumbr\n```\n`Bersumbr` dan Bersumbr")
        self.assertEqual([x.baris for x in h.disemak], [5])


class TestDokumenSebenar(unittest.TestCase):
    """Dokumen repo (docs, nota dan README) ialah sasaran sebenar. Ejaan am tidak diuji (kamus am belum dibina); yang diuji ialah
    tiada pembaikan mekanikal tertunggak dan tiada nama medan yang salah eja."""
    FAIL = sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")) + glob.glob(os.path.join(ROOT, "nota", "*.md"))
                  + glob.glob(os.path.join(ROOT, "*", "README.md")) + [os.path.join(ROOT, "README.md")])

    def test_tiada_pembaikan_mekanikal_tertunggak_dan_nama_medan_betul(self):
        teks = {}
        for p in self.FAIL:
            with open(p, encoding="utf-8") as f:
                teks[p] = f.read()
        korpus = dokumen.kumpul_korpus(*teks.values())
        for p, t in teks.items():
            h = dokumen.semak(t, korpus)
            nama = os.path.relpath(p, ROOT)
            self.assertEqual(h.dibaiki, [], "%s: ada pembaikan mekanikal tertunggak" % nama)
            self.assertEqual([x for x in h.disemak if "nama medan" in x.sebab], [], nama)

    def test_ada_dokumen_untuk_disemak(self):
        self.assertGreater(len(self.FAIL), 10)


if __name__ == "__main__":
    unittest.main()
