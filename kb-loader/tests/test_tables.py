import csv, os, shutil, sqlite3, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kb_loader.tables import COLUMNS, read_rows, load_sqlite, validate_row, plan_changes, row_id, content_hash
from kb_loader.cli import main

KBDATA = os.environ.get("APP_KBDATA") or os.path.join(os.path.dirname(__file__), "..", "..", "kb-data")
BASE = {"item": "Ayam", "jenis_kos": "bahan mentah", "peringkat": "industri", "industri": "fnb", "kategori": "", "menu": "",
        "nilai_min": "9.00", "nilai_max": "12.00", "unit": "RM/kg", "tempoh_data": "2026-09",
        "sumber_url": "https://example.gov.my/a", "tarikh_sumber": "2026-09-24", "jenis_sumber": "Rasmi",
        "status": "Bersumber", "nota": "Ujian."}


def row(**kw):
    r = dict(BASE)
    r.update(kw)
    r["fail"] = "x.csv"
    return r


def write_csv(d, name, rows):
    with open(os.path.join(d, name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r[c] for c in COLUMNS})


class TestValidasi(unittest.TestCase):
    def test_baris_sah(self):
        self.assertEqual(validate_row(row()), [])

    def test_bersumber_tidak_boleh_blog(self):
        self.assertTrue(validate_row(row(jenis_sumber="Blog")))

    def test_bersumber_perlu_tarikh(self):
        self.assertTrue(validate_row(row(tarikh_sumber="tarikh tidak diketahui")))

    def test_tiada_data_tanpa_nilai(self):
        self.assertEqual(validate_row(row(status="Tiada data", nilai_min="", nilai_max="", sumber_url="")), [])
        self.assertTrue(validate_row(row(status="Tiada data", nilai_max="", sumber_url="")))

    def test_min_lebih_besar_daripada_max(self):
        self.assertTrue(validate_row(row(nilai_min="13", nilai_max="12")))

    def test_sengkang_em_ditolak(self):
        self.assertTrue(validate_row(row(nota="a — b")))

    def test_umum_tanpa_industri(self):
        self.assertTrue(validate_row(row(peringkat="umum")))


class TestDataSebenar(unittest.TestCase):
    def test_kb_data_sah_dan_dimuat(self):
        rows, errors = read_rows(KBDATA)
        self.assertEqual(errors, [])
        self.assertGreater(len(rows), 200)
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "demo.sqlite")
            s = load_sqlite(rows, db, "2026-10-08")
            self.assertEqual(s["inserted"], len(rows))
            s2 = load_sqlite(rows, db, "2026-10-09")
            self.assertEqual((s2["inserted"], s2["new_versions"], s2["unchanged"]), (0, 0, len(rows)))
            con = sqlite3.connect(db)
            self.assertEqual(con.execute("SELECT count(*) FROM kb_cost_current").fetchone()[0], len(rows))
            tiada = con.execute("SELECT count(*) FROM kb_cost_current WHERE status='Tiada data' AND nilai_min IS NULL").fetchone()[0]
            self.assertEqual(tiada, sum(1 for r in rows if r["status"] == "Tiada data"))
            con.close()


class TestSejarah(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.db = os.path.join(self.d, "t.sqlite")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_ubah_kandungan_beri_versi_baharu(self):
        load_sqlite([row()], self.db, "2026-10-08")
        s = load_sqlite([row(nilai_max="12.50")], self.db, "2026-10-09")
        self.assertEqual(s["new_versions"], 1)
        con = sqlite3.connect(self.db)
        self.assertEqual(con.execute("SELECT count(*) FROM kb_cost_rows").fetchone()[0], 2)
        cur = con.execute("SELECT version, nilai_max FROM kb_cost_current").fetchall()
        self.assertEqual(cur, [(2, 12.5)])
        self.assertEqual(con.execute("SELECT superseded_by FROM kb_cost_rows WHERE version=1").fetchone()[0], 2)
        con.close()

    def test_bulan_baharu_ialah_baris_baharu(self):
        load_sqlite([row()], self.db, "2026-10-08")
        s = load_sqlite([row(), row(tempoh_data="2026-10")], self.db, "2026-11-01")
        self.assertEqual((s["inserted"], s["new_versions"], s["unchanged"]), (1, 0, 1))

    def test_baris_hilang_dari_csv_tidak_dipadam(self):
        load_sqlite([row(), row(item="Telur")], self.db, "2026-10-08")
        s = load_sqlite([row()], self.db, "2026-10-09")
        self.assertEqual(s["missing_in_csv_not_deleted"], 1)
        con = sqlite3.connect(self.db)
        self.assertEqual(con.execute("SELECT count(*) FROM kb_cost_current").fetchone()[0], 2)
        con.close()

    def test_rancangan_tanpa_pangkalan(self):
        r = row()
        p = plan_changes({row_id(r): (1, content_hash(r))}, [r])
        self.assertEqual(p["unchanged"], 1)


class TestCli(unittest.TestCase):
    def test_ralat_menghalang_muatan(self):
        with tempfile.TemporaryDirectory() as d:
            write_csv(d, "a.csv", [row(jenis_sumber="Blog")])
            db = os.path.join(d, "t.sqlite")
            self.assertEqual(main(["--load-tables", d, "--sqlite", db]), 1)
            self.assertFalse(os.path.exists(db))

    def test_kunci_berganda_ditolak(self):
        with tempfile.TemporaryDirectory() as d:
            write_csv(d, "a.csv", [row()])
            write_csv(d, "b.csv", [row()])
            _, errors = read_rows(d)
            self.assertTrue(any("berganda" in e for e in errors))

    def test_muat_berjaya(self):
        with tempfile.TemporaryDirectory() as d:
            write_csv(d, "a.csv", [row()])
            self.assertEqual(main(["--load-tables", d, "--sqlite", os.path.join(d, "t.sqlite"), "--as-of", "2026-10-08"]), 0)


if __name__ == "__main__":
    unittest.main()
