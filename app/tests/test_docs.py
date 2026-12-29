"""Semakan automatik dokumen: peta dokumen, tanda sengkang, rujukan silang, baris jadual. Dijalankan bersama ujian lain supaya kesilapan basi dikesan sebelum commit."""
import glob, os, re, unittest
from app import kamus

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
PARTS = sorted(glob.glob(os.path.join(ROOT, "docs", "10-kb", "*.md")))  # dokumen 10 dipecah: satu fail bagi setiap bahagian
READMES = [os.path.join(ROOT, "README.md")] + glob.glob(os.path.join(ROOT, "*", "README.md"))
LOG_DOCS = {"01-ringkasan-dan-keputusan.md", "14-log-keputusan.md", "15-arkib-log-keputusan.md", "16-log-keputusan-halaman-2.md"}
MAX_DOC_BYTES = 60000


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def number(p):
    return int(os.path.basename(p).split("-")[0])


class TestDocs(unittest.TestCase):
    def test_peta_dokumen_sepadan_dengan_fail(self):
        d1 = read(os.path.join(ROOT, "docs", "01-ringkasan-dan-keputusan.md"))
        peta = {int(m.group(1)) for m in re.finditer(r"^\| (\d+) \| ", d1.split("## 1.")[0], flags=re.M)}
        self.assertEqual(peta, {number(p) for p in DOCS}, "peta dokumen dalam dokumen 1 tidak sepadan dengan fail dalam docs/")
        self.assertIn("ada %d dokumen" % len(DOCS), d1)

    def test_tiada_sengkang_panjang_atau_sederhana(self):
        for p in DOCS + PARTS + READMES:
            self.assertEqual(re.findall("[–—]", read(p)), [], p)

    def test_rujukan_dokumen_bahagian_wujud(self):
        heads = {}
        for p in DOCS:
            heads[number(p)] = {m.group(1).rstrip(".") for m in re.finditer(r"^#{2,4} (\d+(?:\.\d+)?[a-z]?)[. ]", read(p), flags=re.M)}
        for p in PARTS:  # tajuk bahagian dokumen 10 kini dalam fail docs/10-kb/
            heads[10] |= {m.group(1).rstrip(".") for m in re.finditer(r"^#{2,4} (\d+(?:\.\d+)?[a-z]?)[. ]", read(p), flags=re.M)}
        bad = []
        for p in DOCS:
            for m in re.finditer(r"dokumen (\d+) bahagian (\d+(?:\.\d+)?[a-z]?)", read(p)):
                n, sec = int(m.group(1)), m.group(2)
                if n in heads and sec not in heads[n]:
                    bad.append("%s -> dokumen %d bahagian %s" % (os.path.basename(p), n, sec))
        self.assertEqual(bad, [])

    def test_baris_jadual_log_ditutup(self):
        d1 = read(os.path.join(ROOT, "docs", "01-ringkasan-dan-keputusan.md"))
        bad = [l[:60] for l in d1.splitlines() if re.match(r"^\| 20\d\d-\d\d-\d\d \|", l) and not l.rstrip().endswith("|")]
        self.assertEqual(bad, [])


class TestKonsistensi(unittest.TestCase):
    """Semakan yang pasti salah bila gagal: nombor berganda, angka berbeza antara dokumen, frasa basi."""

    def test_nombor_ujian_dokumen_9_tidak_berganda(self):
        d9 = read(os.path.join(ROOT, "docs", "09-laporan-kualiti-dan-ujian.md"))
        sec = d9.split("### 4.1 Ujian fungsi")[1].split("### 4.1a")[0]
        nums = [int(m.group(1)) for m in re.finditer(r"^\| (\d+) \|", sec, flags=re.M)]
        dup = sorted({n for n in nums if nums.count(n) > 1})
        self.assertEqual(dup, [], "nombor ujian berganda dalam dokumen 9: %s" % dup)

    def test_bilangan_soalan_peguam_sama_di_semua_tempat(self):
        d4 = read(os.path.join(ROOT, "docs", "04-undang-undang-dan-privasi.md"))
        part = d4.split("### Soalan untuk peguam")[1].split("## Peraturan tetap")[0] + d4.split("### Soalan tambahan untuk peguam")[1].split("###")[0]
        total = max(int(m.group(1)) for m in re.finditer(r"^(\d+)\. ", part, flags=re.M))
        for p in DOCS:
            for m in re.finditer(r"(\d+) soalan (?:untuk )?peguam|senarai (\d+) soalan", read(p)):
                n = int(m.group(1) or m.group(2))
                self.assertEqual(n, total, "%s menyebut %d soalan peguam, sepatutnya %d" % (os.path.basename(p), n, total))

    def test_bajet_lama_ditanda_digantikan(self):
        for p in DOCS:
            for l in read(p).splitlines():
                if "USD 30 sebulan" in l:
                    self.assertTrue("diganti" in l or "gantian" in l, "%s: bajet lama tanpa tanda digantikan: %s" % (os.path.basename(p), l[:70]))

    def test_bajet_semasa_ada_dalam_dokumen_utama(self):
        for n in ("03", "07", "08", "09", "12"):
            p = glob.glob(os.path.join(ROOT, "docs", n + "-*.md"))[0]
            self.assertIn("USD 100", read(p), os.path.basename(p))

    def test_readme_bilangan_dokumen(self):
        m = re.search(r"dokumen 1 hingga (\d+)", read(os.path.join(ROOT, "README.md")))
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), len(DOCS))

    def test_frasa_basi_tidak_muncul_semula(self):
        basi = [frasa for frasa, _ in kamus.frasa_basi()]  # senarai frasa basi tinggal dalam kamus produk, satu tempat
        for p in DOCS + PARTS + READMES:
            t = read(p)
            for f in basi:
                # dokumen 1, 14 dan 15 memetik frasa lama sebagai sejarah dalam baris log
                if f in t and os.path.basename(p) not in LOG_DOCS:
                    self.fail("%s mengandungi frasa basi: %s" % (os.path.basename(p), f))

    def test_saiz_dokumen_muat_dibaca_sekali(self):
        # alat Read (kira-kira 25,000 token) dan project_write gagal pada dokumen 112 KB (2026-11-14)
        # dokumen 10 dipecah kepada docs/10-kb/ (2026-11-17) supaya tiada dokumen dikecualikan daripada had ini
        for p in DOCS + PARTS:
            self.assertLessEqual(os.path.getsize(p), MAX_DOC_BYTES, "%s melebihi %d bait; belah dokumen itu" % (os.path.basename(p), MAX_DOC_BYTES))

    def test_indeks_dokumen_10_menyenaraikan_setiap_fail_bahagian(self):
        indeks = read(os.path.join(ROOT, "docs", "10-pangkalan-pengetahuan.md"))
        self.assertTrue(PARTS, "docs/10-kb/ kosong")
        for p in PARTS:
            self.assertIn("`%s`" % os.path.basename(p), indeks, "indeks dokumen 10 tidak menyebut %s" % os.path.basename(p))
        for nama in re.findall(r"`(10-\d\d-[a-z-]+\.md)`", indeks):
            self.assertIn(nama, {os.path.basename(p) for p in PARTS}, "indeks menyebut fail yang tiada: " + nama)
