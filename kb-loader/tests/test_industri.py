"""Daftar industri tunggal (kb_loader/industri.json): kunci, nama BM dan English, folder kb-data dan fail dokumen 10 mesti sepadan."""
import glob, os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kb_loader import industri
from kb_loader.config import INDUSTRY_IDS, COUNTRIES
from kb_loader.source import read_source, relabel
from kb_loader.tables import read_rows
from kb_loader.pipeline import run

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
KB = os.path.join(ROOT, "docs", "10-kb")
KBDATA = os.environ.get("APP_KBDATA") or os.path.join(ROOT, "kb-data")


class TestDaftar(unittest.TestCase):
    def test_nombor_berturutan_dan_kunci_unik(self):
        nos = [i["no"] for i in industri.INDUSTRI]
        self.assertEqual(nos, list(range(1, len(nos) + 1)))
        for medan in ("kunci", "nama_bm", "nama_en", "fail_dokumen"):
            nilai = [i[medan] for i in industri.INDUSTRI]
            self.assertEqual(len(nilai), len(set(nilai)), medan)
        folder = [i["folder_data"] for i in industri.INDUSTRI]
        self.assertEqual(len(folder), len(set(folder)))
        for i in industri.INDUSTRI:
            self.assertEqual(i["folder_data"], i["fail_dokumen"][6:-3], "nama folder data dan nama fail dokumen mesti sepadan")
        self.assertEqual(INDUSTRY_IDS, {i["no"]: i["kunci"] for i in industri.INDUSTRI})

    def test_bm_dan_english_ialah_industri_yang_sama(self):
        for bm, en, kunci in (("fesyen", "fashion", "fashion"), ("pembinaan", "construction", "construction"),
                              ("Kecantikan & Penjagaan Kulit", "Beauty and Skincare", "beauty"),
                              ("pendidikan", "Education and Tuition", "education"), ("fnb", "F&B (Food and Beverage)", "fnb")):
            self.assertEqual(industri.kunci_daripada(bm), kunci, bm)
            self.assertEqual(industri.kunci_daripada(en), kunci, en)
        self.assertEqual(industri.kunci_daripada("  Fesyen  "), "fashion")
        self.assertEqual(industri.kunci_daripada("FASHION"), "fashion")

    def test_alias_carian_bukan_nama_industri(self):
        for kata in ("kain", "tudung", "cidb", "kosong", ""):
            self.assertIsNone(industri.kunci_daripada(kata), kata)

    def test_setiap_alias_tidak_kosong_dan_nama_ada_dalam_alias(self):
        for i in industri.INDUSTRI:
            self.assertTrue(i["alias"], i["kunci"])
            self.assertTrue(all(a.strip() and a == a.strip().lower() for a in i["alias"]), i["kunci"])


    def test_sepuluh_industri_paparan(self):
        """Faz 2026-12-27: 12 bahagian KB dipaparkan sebagai 10 industri; tiada bahagian yang hilang atau berganda."""
        ahli = [a for k in industri.KUMPULAN for a in k["ahli"]]
        self.assertEqual((len(industri.KUMPULAN), len(ahli)), (10, len(set(ahli))))
        self.assertEqual(set(industri.NAMES) - set(ahli), {"ecommerce"})  # cara jual, bukan industri
        self.assertEqual([industri.kumpulan(k) for k in ("fragrance", "snack", "ecommerce", "technology", "", None)], ["beauty", "fnb", "", "technology", "", ""])
        self.assertEqual((industri.saudara("fragrance"), industri.saudara("craft")), (["beauty"], []))
        for k in industri.KUMPULAN:
            if k["ahli"]:
                self.assertEqual((k["ahli"][0], k["nama_bm"], k["nama_en"]), (k["kunci"], industri.NAMES[k["kunci"]], next(i["nama_en"] for i in industri.INDUSTRI if i["kunci"] == k["kunci"])))


class TestFailDokumen(unittest.TestCase):
    def test_fail_dalam_folder_sepadan_dengan_daftar(self):
        ada = sorted(os.path.basename(p) for p in glob.glob(os.path.join(KB, "*.md")))
        jangka = ["10-00-templat-dan-proses.md"] + [i["fail_dokumen"] for i in industri.INDUSTRI] + ["10-13-serantau-dan-rangka-kerja.md"]
        self.assertEqual(ada, sorted(jangka))
        self.assertEqual(jangka, sorted(jangka), "susunan nama fail mesti sama dengan susunan gabungan")

    def test_setiap_fail_industri_bermula_dengan_tajuk_industri_yang_betul(self):
        for i in industri.INDUSTRI:
            with open(os.path.join(KB, i["fail_dokumen"]), encoding="utf-8") as f:
                teks = f.read()
            tajuk = re.findall(r"^## INDUSTRY (\d+):", teks, flags=re.M)
            self.assertEqual(tajuk, [str(i["no"])], i["fail_dokumen"])
            self.assertTrue(teks.startswith("## INDUSTRY %d:" % i["no"]), i["fail_dokumen"])
            self.assertEqual(len(re.findall(r"^### \d+\. ", teks, flags=re.M)), 16, i["fail_dokumen"])

    def test_gabungan_menghasilkan_semua_rekod(self):
        res = run(read_source(KB), "2026-10-01")
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["summary"]["by_type"]["industry_kb"], 16 * len(industri.INDUSTRI))
        self.assertEqual(res["summary"]["by_type"]["regional"], len(COUNTRIES))

    def test_ralat_menunjuk_ke_fail_sebenar(self):
        teks = read_source(KB)
        baris = teks.split("\n")
        n = next(k for k, l in enumerate(baris, 1) if l.startswith("## INDUSTRY 12:"))
        self.assertEqual(relabel("baris %d: contoh" % (n + 2), KB), "10-12-pembinaan.md baris 3: contoh")
        self.assertEqual(relabel("baris 5: contoh", KB), "10-00-templat-dan-proses.md baris 5: contoh")


class TestFolderData(unittest.TestCase):
    def test_folder_kb_data_ada_dalam_daftar(self):
        folder = sorted(d for d in os.listdir(KBDATA) if os.path.isdir(os.path.join(KBDATA, d)))
        daftar = {i["folder_data"]: i["kunci"] for i in industri.INDUSTRI}
        for d in folder:  # folder dibuat bila data kos tiba; folder tanpa daftar ialah silap
            self.assertIn(d, daftar, "folder kb-data/%s tiada dalam industri.json" % d)
            self.assertEqual(industri.kunci_daripada(d), daftar[d])

    def test_semua_baris_csv_dalam_folder_industri_sendiri(self):
        rows, errors = read_rows(KBDATA)
        self.assertEqual(errors, [])
        self.assertTrue(all(r["industri"] == "" or r["industri"] in industri.NAMES for r in rows))

    def test_lajur_industri_dalam_bm_diterima_dan_folder_salah_ditolak(self):
        import shutil, tempfile
        sumber = os.path.join(KBDATA, "fesyen", "fesyen-pakaian-umum-butik.csv")
        t = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(t, "fesyen"))
            with open(sumber, encoding="utf-8-sig", newline="") as f:
                teks = f.read()
            self.assertIn(",fashion,", teks)
            with open(os.path.join(t, "fesyen", "a.csv"), "w", encoding="utf-8", newline="") as f:
                f.write(teks.replace(",fashion,", ",Fesyen,"))
            rows, errors = read_rows(t)
            self.assertEqual(errors, [])
            self.assertEqual({r["industri"] for r in rows if r["industri"]}, {"fashion"})
            os.makedirs(os.path.join(t, "fnb"))
            with open(os.path.join(t, "fnb", "b.csv"), "w", encoding="utf-8", newline="") as f:
                f.write(teks.replace(",fashion,", ",fashion,"))
            _, errors = read_rows(t)
            self.assertTrue(any("tidak sepadan dengan folder" in e for e in errors))
            with open(os.path.join(t, "fesyen", "a.csv"), "w", encoding="utf-8", newline="") as f:
                f.write(teks.replace(",fashion,", ",bukan industri,"))
            _, errors = read_rows(t)
            self.assertTrue(any("industri tidak dikenali" in e for e in errors))
        finally:
            shutil.rmtree(t)


if __name__ == "__main__":
    unittest.main()
