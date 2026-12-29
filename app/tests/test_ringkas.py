"""Ujian aliran kerja (Lampiran B dokumen 12) dan indeks ringkas jabatan: had saiz, pemilik sah, cap segar (Faz setuju 2026-10-22)."""
import os, re, shutil, tempfile, unittest

from app import portal, ringkas
from app.build_command_room import parse_depts, DOC12, html_string

DEPTS = parse_depts()
NAMES = {d["name"]: d["id"] for d in DEPTS}


class TestAliran(unittest.TestCase):
    def test_lampiran_b_ada_aliran_dengan_titik_berurutan_dan_pemilik_sah(self):
        flows = portal.parse_flows(DOC12, NAMES)
        self.assertGreaterEqual(len(flows), 1)
        for f in flows:
            self.assertEqual([t["no"] for t in f["titik"]], list(range(1, len(f["titik"]) + 1)))
            for t in f["titik"]:
                self.assertIn(t["pemilik_id"], NAMES.values())
                self.assertTrue(t["tujuan"] and t["bukti"], "%s/%d" % (f["id"], t["no"]))

    def test_lampiran_b_tidak_dianggap_jabatan(self):
        self.assertEqual(len(DEPTS), 11)

    def test_titik_tidak_berurutan_ditolak(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "x.md")
            open(p, "w", encoding="utf-8").write("## Lampiran B. x\n\n### B.1 Uji\n\n| No | Titik | Pemilik | Tujuan | Bukti |\n|---|---|---|---|---|\n| 1 | a | CTO | t | b |\n| 3 | c | CTO | t | b |\n")
            with self.assertRaises(ValueError):
                portal.parse_flows(p, NAMES)
        finally:
            shutil.rmtree(d)

    def test_pemilik_bukan_jabatan_ditolak(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "x.md")
            open(p, "w", encoding="utf-8").write("## Lampiran B. x\n\n### B.1 Uji\n\n| No | Titik | Pemilik | Tujuan | Bukti |\n|---|---|---|---|---|\n| 1 | a | Orang Lain | t | b |\n")
            with self.assertRaises(ValueError):
                portal.parse_flows(p, NAMES)
        finally:
            shutil.rmtree(d)


class TestIndeks(unittest.TestCase):
    def setUp(self):
        self.idx = ringkas.build_all(DOC12)

    def test_setiap_jabatan_ada_indeks_dalam_had_saiz(self):
        self.assertEqual(set(self.idx), set(NAMES.values()))
        for did, text in self.idx.items():
            self.assertLessEqual(len(text), ringkas.MAKS, did)
            self.assertIn("docs/12", text)
            self.assertRegex(text, r"cap [0-9a-f]{8}")

    def test_titik_dipegang_muncul_dalam_indeks_pemilik(self):
        for f in portal.parse_flows(DOC12, NAMES):
            for t in f["titik"]:
                self.assertIn("%s/%d" % (f["id"], t["no"]), self.idx[t["pemilik_id"]])

    def test_indeks_tiada_sengkang_em_atau_en(self):
        for text in self.idx.values():
            self.assertEqual(re.findall("[\\u2013\\u2014]", text), [])

    def test_indeks_boleh_dijana_semula_sama(self):
        self.assertEqual(self.idx, ringkas.build_all(DOC12))

    def test_cap_berubah_bila_dokumen_berubah(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "12.md")
            src = open(DOC12, encoding="utf-8").read()
            open(p, "w", encoding="utf-8").write(src)
            sama = ringkas.build_all(p)["cto"]
            open(p, "w", encoding="utf-8").write(src.replace("Jaga `app/` dan pemuat KB", "Jaga `app/` dan pemuat KB serta ujian"))
            beza = ringkas.build_all(p)["cto"]
            self.assertEqual(sama, self.idx["cto"])
            self.assertNotEqual(re.search(r"cap (\w{8})", sama).group(1), re.search(r"cap (\w{8})", beza).group(1))
        finally:
            shutil.rmtree(d)

    def test_indeks_melebihi_had_ditolak(self):
        with mock_maks(50):
            with self.assertRaises(ValueError):
                ringkas.build_all(DOC12)

    def test_fail_indeks_lapuk_dikesan_dan_segar_tidak(self):
        d = tempfile.mkdtemp()
        try:
            for did, text in self.idx.items():
                open(os.path.join(d, did + ".md"), "w", encoding="utf-8").write("Dijana x\n" + text + "\n")
            self.assertEqual(ringkas.stale_files(d, DOC12), [])
            f = os.path.join(d, "cto.md")
            open(f, "w", encoding="utf-8").write(open(f, encoding="utf-8").read().replace("cap ", "cap 0", 1)[:-0 or None])
            self.assertEqual(ringkas.stale_files(d, DOC12), ["cto"])
        finally:
            shutil.rmtree(d)

    def test_folder_belum_dijana_bukan_isu(self):
        self.assertEqual(ringkas.stale_files(os.path.join(tempfile.gettempdir(), "tiada-folder-indeks-xyz"), DOC12), [])


class TestBilikKerjaIndeks(unittest.TestCase):
    def test_indeks_dan_aliran_tertanam_dalam_bilik_kerja(self):
        html = html_string()
        for tanda in ('"indeks"', '"arahanJabatan"'):
            self.assertIn(tanda, html)
        self.assertIn("Indeks CTO | docs/12 bahagian 2", html)


class mock_maks:
    def __init__(self, n):
        self.n = n

    def __enter__(self):
        self.old = ringkas.MAKS
        ringkas.MAKS = self.n

    def __exit__(self, *a):
        ringkas.MAKS = self.old


if __name__ == "__main__":
    unittest.main()
