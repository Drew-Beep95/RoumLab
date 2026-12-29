"""Senarai kemajuan tunggal: docs/feature_list.json mesti sepadan dengan 9 langkah binaan dalam dokumen 9 bahagian 5."""
import glob, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestProgress(unittest.TestCase):
    def test_sembilan_langkah_sepadan_dokumen_9(self):
        doc = open(glob.glob(os.path.join(ROOT, "docs", "09-*.md"))[0], encoding="utf-8").read()
        bahagian = doc.split("## 5. Semakan sebelum buka kepada awam")[1].split("\n###")[0]
        langkah = re.findall(r"^(\d+)\. ", bahagian, re.M)
        data = json.load(open(os.path.join(ROOT, "docs", "feature_list.json"), encoding="utf-8"))
        ids = [str(f["id"]) for f in data["features"]]
        self.assertEqual(langkah, ids, "langkah dalam dokumen 9 bahagian 5 tidak sepadan dengan feature_list.json")
        self.assertEqual(len(ids), 9)

    def test_status_ialah_boolean(self):
        data = json.load(open(os.path.join(ROOT, "docs", "feature_list.json"), encoding="utf-8"))
        for f in data["features"]:
            self.assertIsInstance(f["passes"], bool)


if __name__ == "__main__":
    unittest.main()
