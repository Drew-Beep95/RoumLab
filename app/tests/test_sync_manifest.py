import json, os, re, shutil, tempfile, unittest
from app import sync_manifest as sm


class TestSyncManifest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "docs", "10-kb"))
        os.makedirs(os.path.join(self.root, "nota"))
        self.manifest = os.path.join(self.root, "docs", "sync-manifest.json")

    def tearDown(self):
        shutil.rmtree(self.root)

    def fail(self, rel, teks):
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
            f.write(teks)

    def test_belum_disalin_kemudian_selaras_kemudian_berubah(self):
        self.fail("docs/01-a.md", "satu")
        self.fail("docs/10-kb/10-01-fnb.md", "dua")
        self.assertEqual(set(sm.laporan(self.root, {}).values()), {"belum disalin"})
        sm.tulis(root=self.root, path=self.manifest)
        rekod = sm.baca_manifest(self.manifest)
        self.assertEqual(set(sm.laporan(self.root, rekod).values()), {"selaras"})
        self.fail("docs/10-kb/10-01-fnb.md", "dua diubah")
        h = sm.laporan(self.root, rekod)
        self.assertEqual(h["docs/10-kb/10-01-fnb.md"], "berubah")
        self.assertEqual(h["docs/01-a.md"], "selaras")

    def test_fail_dipadam_dilapor(self):
        self.fail("docs/01-a.md", "satu")
        sm.tulis(root=self.root, path=self.manifest)
        os.remove(os.path.join(self.root, "docs", "01-a.md"))
        self.assertEqual(sm.laporan(self.root, sm.baca_manifest(self.manifest)), {"docs/01-a.md": "dipadam dalam repo"})

    def test_tulis_sebahagian_fail_sahaja(self):
        self.fail("docs/01-a.md", "satu")
        self.fail("nota/nota-x-2026-11-17.md", "dua")
        sm.tulis(["docs/01-a.md"], root=self.root, path=self.manifest)
        h = sm.laporan(self.root, sm.baca_manifest(self.manifest))
        self.assertEqual(h, {"docs/01-a.md": "selaras", "nota/nota-x-2026-11-17.md": "belum disalin"})
        with self.assertRaises(ValueError):
            sm.tulis(["README.md"], root=self.root, path=self.manifest)

    def test_nama_berganda_ditolak_kerana_berlanggar_dalam_project(self):
        self.fail("docs/10-kb/x.md", "satu")
        self.fail("nota/x.md", "dua")
        with self.assertRaises(ValueError):
            sm.laporan(self.root, {})

    def test_laluan_project(self):
        self.assertEqual(sm.project_path("docs/10-kb/10-01-fnb.md"), "claude/10-01-fnb.md")

    def test_manifest_sebenar_sah(self):
        for rel, c in sm.baca_manifest().items():
            self.assertTrue(os.path.exists(os.path.join(sm.ROOT, rel)), rel)
            self.assertRegex(c["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(c["bait"], 0)
        names = [os.path.basename(r) for r in sm.fail_disalin()]
        self.assertEqual(len(names), len(set(names)), "nama fail berganda akan berlanggar dalam Project")


if __name__ == "__main__":
    unittest.main()
