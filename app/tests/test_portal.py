"""Ujian portal isu bilik kerja dan pengesan isu automatik (Faz setuju 2026-10-22): peraturan kod, tanpa model."""
import re, tempfile, unittest
from types import SimpleNamespace
from unittest import mock

from app import build_command_room, health_check, kbdata, portal
from app.build_command_room import parse_depts, DOC12, html_string, SOURCE

DEPT_NAMES = {d["name"]: d["id"] for d in parse_depts()}


class TestParseIssues(unittest.TestCase):
    def setUp(self):
        self.rows = portal.parse_issues(DOC12, DEPT_NAMES)

    def test_dua_belas_jenis_isu_a1_dan_setiap_satu_ada_pemegang_jabatan(self):
        self.assertEqual(len(self.rows), 12)
        self.assertEqual(len({r["jenis"] for r in self.rows}), 12)
        for r in self.rows:
            self.assertIn(r["pemegang_id"], DEPT_NAMES.values(), r["jenis"])
            self.assertTrue(r["naik"], r["jenis"])

    def test_baris_serta_merta_dikesan(self):
        sm = {r["jenis"] for r in self.rows if r["serta_merta"]}
        self.assertTrue(any(j.startswith("Ancaman") for j in sm))
        self.assertTrue(any(j.startswith("Kebocoran") for j in sm))
        self.assertFalse(any(j.startswith("Ralat kod") for j in sm))

    def test_pemegang_dengan_catatan_tetap_jabatan_pertama(self):
        r = next(x for x in self.rows if x["jenis"].startswith("Kebocoran"))
        self.assertEqual(r["pemegang"], "Security")
        r = next(x for x in self.rows if x["jenis"].startswith("Undang-undang"))
        self.assertEqual(r["pemegang"], "Compliance dan Risk")

    def test_pemegang_tidak_dikenali_ditolak(self):
        with self.assertRaises(ValueError):
            portal.parse_issues(DOC12, {"Finance": "finance"})


class TestKataKunci(unittest.TestCase):
    def test_kata_berisiko_dikesan(self):
        self.assertIn("padam", portal.kata_terkena("Perlu PADAM fail lama"))
        self.assertIn("kunci", portal.kata_terkena("kunci API terdedah"))
        self.assertIn("ic", portal.kata_terkena("Ada IC pengguna dalam log"))

    def test_padanan_perkataan_penuh_sahaja(self):
        self.assertEqual(portal.kata_terkena("logic carian dan basic test gagal"), [])

    def test_isu_biasa_tiada_kata_berisiko(self):
        self.assertEqual(portal.kata_terkena("Ujian gagal selepas ubah carian"), [])


class TestTeksArahan(unittest.TestCase):
    TEKS = [portal.ARAHAN_ISU, portal.ARAHAN_JABATAN, portal.TINDAKAN_ARAS3, portal.TINDAKAN_BIASA]

    def test_tiada_sengkang_em_atau_en(self):
        for t in self.TEKS:
            self.assertEqual(re.findall("[–—]", t), [])

    def test_peringatan_peraturan_7_dan_8_ada(self):
        for t in (portal.ARAHAN_ISU, portal.ARAHAN_JABATAN):
            self.assertIn("peraturan 7", t)
            self.assertIn("peraturan 8", t)

    def test_arahan_ringkas_dengan_rujukan_fail(self):
        for t in (portal.ARAHAN_ISU, portal.ARAHAN_JABATAN):
            self.assertIn("docs/12-tugas-jabatan-dalaman.md", t)
            self.assertLess(len(t), 1200)

    def test_pengisi_yang_dikenali_sahaja(self):
        isu = set(re.findall(r"\{(\w+)\}", portal.ARAHAN_ISU))
        self.assertEqual(isu, {"pemegang", "isu", "jenis", "tahap", "aras", "naik", "tindakan", "titik", "indeks"})
        self.assertEqual(set(re.findall(r"\{(\w+)\}", portal.ARAHAN_JABATAN)), {"jabatan", "indeks"})


class TestBilikKerjaPortal(unittest.TestCase):
    def test_templat_ada_penanda_dan_paparan_portal(self):
        tpl = open(SOURCE, encoding="utf-8").read()
        self.assertIn("const PORTAL = __PORTAL__;", tpl)
        html = html_string()
        self.assertNotIn("__PORTAL__", html)
        for tanda in ('id="s-jabatan"', 'id="fazBar"', 'data-b="jabatan"', 'id="salinSemua"'):
            self.assertIn(tanda, html)


class TestPengesanAutomatik(unittest.TestCase):
    @staticmethod
    def palsu(output, kod=1):
        return lambda *a, **k: SimpleNamespace(returncode=kod, stdout="", stderr=output)

    def test_parse_failures(self):
        out = "FAIL: test_a (app.tests.test_rules.TestX.test_a)\nERROR: test_b (app.tests.test_cost.TestY.test_b)\nok\n"
        self.assertEqual(health_check.parse_failures(out),
                         [("test_a", "app.tests.test_rules.TestX.test_a"), ("test_b", "app.tests.test_cost.TestY.test_b")])

    def test_ujian_gagal_ditukar_kepada_isu_dengan_jenis_dan_tahap_betul(self):
        out = ("FAIL: test_a (app.tests.test_rules.TestX.test_a)\nFAIL: test_b (app.tests.test_docs.TestY.test_b)\n"
               "FAIL: test_c (app.tests.test_cost.TestZ.test_c)\n")
        with mock.patch("app.health_check.kb_stats", return_value={"x": {"Lapuk": 0}}), mock.patch("app.health_check.stale_files", return_value=[]):
            found = health_check.collect(run=self.palsu(out))
        # dua suite memakai fungsi palsu yang sama, jadi kegagalan muncul dua kali; kamus mengambil satu
        by = {i["ringkas"]: i for i in found}
        self.assertEqual(by["Ujian gagal: test_a"]["tahap"], "Kritikal")
        self.assertTrue(by["Ujian gagal: test_a"]["jenis"].startswith("Undang-undang"))
        self.assertTrue(by["Ujian gagal: test_b"]["jenis"].startswith("Data KB salah"))
        self.assertTrue(by["Ujian gagal: test_c"]["jenis"].startswith("Ralat kod"))
        self.assertEqual(by["Ujian gagal: test_c"]["tahap"], "Sederhana")

    def test_suite_tidak_jalan_tanpa_nama_ujian_tetap_jadi_isu(self):
        with mock.patch("app.health_check.kb_stats", return_value={"x": {}}), mock.patch("app.health_check.stale_files", return_value=[]):
            found = health_check.collect(run=self.palsu("Traceback: import gagal"))
        self.assertTrue(found and all(i["jenis"].startswith("Ralat kod") for i in found))

    def test_semua_lulus_tiada_isu(self):
        with mock.patch("app.health_check.kb_stats", return_value={"x": {"Lapuk": 0}}), mock.patch("app.health_check.stale_files", return_value=[]):
            self.assertEqual(health_check.collect(run=self.palsu("OK", kod=0)), [])

    def test_data_kb_lapuk_jadi_isu_marketing_dan_research(self):
        with mock.patch("app.health_check.kb_stats", return_value={"a": {"Lapuk": 2}, "b": {"Lapuk": 1}}), mock.patch("app.health_check.stale_files", return_value=[]):
            found = health_check.collect(run_tests=False)
        self.assertEqual(len(found), 1)
        self.assertIn("3 bahagian KB berstatus Lapuk", found[0]["ringkas"])
        issues = portal.parse_issues(DOC12, DEPT_NAMES)
        self.assertEqual(next(i for i in issues if i["jenis"] == found[0]["jenis"])["pemegang"], "Marketing dan Research")

    def test_indeks_lapuk_jadi_isu_cto(self):
        with mock.patch("app.health_check.kb_stats", return_value={"x": {}}), mock.patch("app.health_check.stale_files", return_value=["cto"]):
            found = health_check.collect(run_tests=False)
        self.assertEqual(len(found), 1)
        self.assertIn("Indeks jabatan cto lapuk", found[0]["ringkas"])
        self.assertTrue(found[0]["jenis"].startswith("Ralat kod"))

    def test_semua_jenis_dalam_peta_wujud_dalam_a1(self):
        issues = portal.parse_issues(DOC12, DEPT_NAMES)
        for awalan, _ in health_check.PETA.values():
            health_check._jenis(issues, awalan)
        health_check._jenis(issues, "Ralat kod")



class TestFaktaBilikKerja(unittest.TestCase):
    """Audit 2026-12-24: papan tidak boleh memaparkan fakta yang tidak disemak."""
    def test_semakan_yang_belum_dijalankan_tidak_dianggap_bersih(self):
        depts = parse_depts()
        with mock.patch("app.build_command_room.HEALTH", "/tiada/health.json"):
            self.assertIsNone(build_command_room.portal_data(depts)["semakan"])
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            f.write("[]")
            f.flush()
            with mock.patch("app.build_command_room.HEALTH", f.name):
                self.assertRegex(build_command_room.portal_data(depts)["semakan"], r"^20\d\d-\d\d-\d\d$")
        self.assertIn("Semakan setiap jam belum bermula", open(SOURCE, encoding="utf-8").read())

    def test_kiraan_baris_kos_sama_dengan_kb_data(self):
        rows = kbdata.terkini(kbdata.load_rows())
        s = build_command_room.kos_stats(rows)
        self.assertEqual(sum(sum(v.values()) for v in s["industri"].values()), len(rows))
        self.assertEqual(sum(v.get("Bersumber", 0) for v in s["industri"].values()), sum(r["status"] == "Bersumber" for r in rows))
        self.assertEqual(s["terkini"], max(r["tempoh_data"] for r in rows if re.fullmatch(r"20\d\d-\d\d", r["tempoh_data"])))

    def test_tarikh_pelayan_tidak_dipanggil_tarikh_data(self):
        html = html_string()
        self.assertNotIn("Data KB setakat", html)
        self.assertNotIn("kbAsOf", html)

if __name__ == "__main__":
    unittest.main()
