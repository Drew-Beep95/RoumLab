import json, unittest
from decimal import Decimal
from app import evidence, projection as P, style
from app import limits as L
from app.error_handler import BadModelOutput, ModelTimeout, estimate_input_tokens
from app.tests.fakes import FakeHaiku

# Contoh dokumen 9 ujian 18: harga RM5, kos RM2, 450 unit sebulan, kos tetap RM300, modal RM1,000.
BASE = {"unit_price": 5, "unit_cost": 2, "units_sold": 450, "monthly_fixed_cost": 300, "startup_capital": 1000}


class TestCompute(unittest.TestCase):
    def test_contoh_dokumen_9_ujian_18(self):
        r = P.compute(BASE)
        mid = r["scenarios"][1]["display"]
        self.assertEqual((mid["revenue"], mid["variable_cost"], mid["gross_profit"], mid["gross_margin"], mid["net_profit"]),
                         ("RM2,250.00", "RM900.00", "RM1,350.00", "60.0%", "RM1,050.00"))
        self.assertEqual(r["breakeven_units"], 100)
        self.assertEqual(mid["payback_months"], "0.95 bulan")

    def test_tiga_senario_guna_pemalar_limits(self):
        r = P.compute(BASE)
        self.assertEqual([s["key"] for s in r["scenarios"]], ["conservative", "moderate", "optimistic"])
        self.assertEqual(r["scenarios"][0]["units_sold"], Decimal(450) * Decimal(L.SCENARIO_MULTIPLIER_CONSERVATIVE))
        self.assertEqual(r["scenarios"][2]["units_sold"], Decimal(450) * Decimal(L.SCENARIO_MULTIPLIER_OPTIMISTIC))
        self.assertEqual(r["scenarios"][0]["display"]["revenue"], "RM1,575.00")
        self.assertEqual(r["scenarios"][2]["display"]["net_profit"], "RM1,455.00")

    def test_kos_seunit_sama_atau_lebih_daripada_harga_tiada_pengiraan(self):
        for harga, kos in ((2, 3), (3, 3)):
            r = P.compute(dict(BASE, unit_price=harga, unit_cost=kos))
            self.assertFalse(r["ok"])
            self.assertEqual((r["code"], r["message"]), ("no_unit_profit", "kos seunit melebihi atau sama dengan harga: tiada untung seunit"))
            self.assertNotIn("breakeven_units", r)

    def test_input_bukan_nombor_atau_negatif_ditolak(self):
        for buruk in ("abc", -1, True, float("nan"), "1e5", "RM5"):
            r = P.compute(dict(BASE, unit_cost=buruk))
            self.assertEqual((r["ok"], r["code"]), (False, "invalid"), repr(buruk))
        self.assertEqual(P.compute(dict(BASE, units_sold=-3))["code"], "invalid")

    def test_input_wajib_tiada(self):
        r = P.compute({"unit_price": 5})
        self.assertEqual((r["ok"], r["code"], r["missing"]), (False, "missing", ["unit_cost", "units_sold"]))

    def test_jualan_sifar_dibenarkan_tanpa_pembahagian_sifar(self):
        r = P.compute(dict(BASE, units_sold=0))
        self.assertTrue(r["ok"])
        s = r["scenarios"][1]
        self.assertEqual((s["display"]["revenue"], s["display"]["gross_margin"], s["display"]["payback_months"]), ("RM0.00", None, None))
        self.assertIn("bisnes belum untung pada andaian ini", r["messages"])

    def test_kos_tetap_sifar_titik_pulang_sifar(self):
        r = P.compute({"unit_price": 5, "unit_cost": 2, "units_sold": 10})
        self.assertEqual(r["breakeven_units"], 0)
        self.assertTrue(any("Kos tetap sebulan tiada" in n and "RM0.00" in n for n in r["notes"]))

    def test_belum_untung_tiada_tempoh_pulang_modal(self):
        r = P.compute(dict(BASE, monthly_fixed_cost=2000))
        self.assertEqual(r["messages"], ["bisnes belum untung pada andaian ini"])
        self.assertTrue(all(s["payback_months"] is None for s in r["scenarios"] if not s["profitable"]))
        self.assertIsNone(r["scenarios"][1]["payback_months"])
        self.assertNotIn("Titik pulang modal ialah pencapaian", P.render_text(r))

    def test_pembundaran(self):
        r = P.compute({"unit_price": 3, "unit_cost": 2, "units_sold": 7, "monthly_fixed_cost": 10, "startup_capital": 100})
        self.assertEqual(r["breakeven_units"], 10)  # 10 bahagi 1
        r = P.compute({"unit_price": "3.33", "unit_cost": 2, "units_sold": 10, "monthly_fixed_cost": 10, "startup_capital": 100})
        self.assertEqual(r["breakeven_units"], 8)  # 10 bahagi 1.33 = 7.52 dibundar ke atas
        self.assertEqual(r["scenarios"][1]["display"]["gross_margin"], "39.9%")
        self.assertEqual(P.compute({"unit_price": 3, "unit_cost": 2, "units_sold": 100, "monthly_fixed_cost": 30, "startup_capital": 1})["scenarios"][1]
                         ["display"]["payback_months"], "0.01 bulan")

    def test_jualan_sehari_perlukan_hari_beroperasi(self):
        r = P.compute(dict(BASE, units_sold=20, period="day"))
        self.assertEqual((r["ok"], r["code"], r["missing"]), (False, "missing", ["operating_days_per_month"]))
        r = P.compute(dict(BASE, units_sold=20, period="day", operating_days_per_month=26))
        self.assertEqual(r["monthly_units_sold"], 520)
        self.assertEqual(P.compute(dict(BASE, units_sold=20, period="day", operating_days_per_month=40))["code"], "invalid")

    def test_unit_dihasilkan_lebih_daripada_jualan_kos_berubah_atas_dihasilkan(self):
        r = P.compute(dict(BASE, units_sold=15, units_produced=25, unit_price=5, unit_cost=2, monthly_fixed_cost=0, startup_capital=None))
        mid = r["scenarios"][1]["display"]
        self.assertEqual((mid["revenue"], mid["variable_cost"], mid["gross_profit"]), ("RM75.00", "RM50.00", "RM25.00"))  # dokumen 9 ujian 7
        self.assertEqual([s["capped"] for s in r["scenarios"]], [False, False, False])
        r = P.compute(dict(BASE, units_sold=15, units_produced=16, monthly_fixed_cost=0))  # optimis (19.5) dihadkan kepada 16
        self.assertEqual((r["scenarios"][2]["capped"], r["scenarios"][2]["units_sold"]), (True, Decimal(16)))
        self.assertTrue(any("dihadkan" in n for n in r["notes"]))
        self.assertEqual(P.compute(dict(BASE, units_sold=30, units_produced=25))["code"], "invalid")

    def test_label_disclaimer_dan_pengecualian_tetap(self):
        r = P.compute(BASE)
        self.assertEqual(r["disclaimer"], "Unjuran ialah senario berdasarkan andaian yang diberikan, bukan jaminan hasil.")
        self.assertEqual(r["labels"], {"input": "andaian anda", "estimate": "anggaran", "result": "unjuran berdasarkan andaian"})
        t = P.render_text(r)
        self.assertIn("tidak termasuk cukai, SST dan kos pemasaran", t)
        self.assertIn("Andaian anda:", t)
        self.assertIn("unjuran berdasarkan andaian", t)
        self.assertTrue(t.endswith(r["disclaimer"]))
        for buruk in ("pasti untung", "jaminan untung"):
            self.assertNotIn(buruk, t.lower())
        self.assertFalse(style.has_dash(t))

    def test_fungsi_tulen_tidak_ubah_input(self):
        inp = dict(BASE)
        P.compute(inp)
        self.assertEqual(inp, BASE)
        self.assertEqual(P.compute(inp)["fingerprint"], P.compute(dict(BASE))["fingerprint"])

    def test_figures_unjuran_berlabel_dan_ditanda_calc(self):
        r = P.compute(BASE)
        figs = P.figures(r, start=5)
        self.assertEqual(figs[0]["id"], "f5")
        for f in figs:
            self.assertTrue(f["calc"])
            self.assertIn(f["citation"], ("andaian anda", "unjuran berdasarkan andaian"))
            self.assertEqual(f["status"], "user_entered" if f["citation"] == "andaian anda" else "estimate")
            self.assertEqual(f["record_id"], "calc-unjuran")
        self.assertIn("RM1,050.00", [f["value"] for f in figs])
        self.assertIn("100 unit", [f["value"] for f in figs])


class TestExtract(unittest.TestCase):
    Q = "Unjuran untung nasi lemak harga RM5 kos RM2 jual 450 unit sebulan, kos tetap RM300 dan modal RM1,000"
    FULL = {"unit_price": 5, "unit_cost": 2, "units_sold": 450, "period": "month", "monthly_fixed_cost": 300, "startup_capital": 1000}

    def test_ekstraksi_penuh_lulus_pengesahan(self):
        h = FakeHaiku([self.FULL], tokens=(30, 10))
        r = P.extract_inputs(h, self.Q)
        self.assertEqual((r["ask"], r["usage"]), (None, (30, 10)))
        self.assertEqual(r["inputs"]["startup_capital"], Decimal(1000))
        self.assertEqual(h.calls[0]["system"], style.EXTRACT_PROMPT)
        self.assertIn("<soalan>", h.calls[0]["user"])
        self.assertEqual((h.calls[0]["max_tokens"], h.calls[0]["timeout"]), (L.MAX_TOKENS_EXTRACT, L.API_CALL_TIMEOUT_SECONDS))
        self.assertTrue(P.compute(r["inputs"])["ok"])

    def test_nilai_yang_tiada_dalam_soalan_dibuang_tidak_direka(self):
        direka = dict(self.FULL, units_sold=999, startup_capital=5000)
        r = P.extract_inputs(FakeHaiku([direka]), self.Q)
        self.assertNotIn("startup_capital", r["inputs"])
        self.assertNotIn("units_sold", r["inputs"])
        self.assertEqual(r["ask"], "Berapakah bilangan unit yang anda jangka dapat jual?")

    def test_medan_tidak_dikenali_bukan_nombor_dan_negatif_dibuang(self):
        raw = {"unit_price": "RM5", "unit_cost": -2, "units_sold": True, "owner_email": "a@b.my", "monthly_fixed_cost": "300", "period": "tahun"}
        r = P.extract_inputs(FakeHaiku([raw]), self.Q)
        self.assertEqual(set(r["inputs"]), {"monthly_fixed_cost"})

    def test_skala_k_ribu_juta_dikenali_dalam_soalan(self):
        q = "Modal 5k, kos tetap 2 ribu dan jual 1.5 juta unit"
        r = P.extract_inputs(FakeHaiku([{"startup_capital": 5000, "monthly_fixed_cost": 2000, "units_sold": 1500000, "unit_price": 7}]), q)
        self.assertEqual(set(r["inputs"]), {"startup_capital", "monthly_fixed_cost", "units_sold"})

    def test_input_wajib_tiada_satu_soalan_sahaja_tiada_pengiraan(self):
        r = P.extract_inputs(FakeHaiku([{"unit_price": 5, "unit_cost": None, "units_sold": None}]), "Unjuran harga RM5")
        self.assertEqual(r["ask"], "Berapakah kos seunit dalam ringgit?")
        self.assertEqual(r["ask"].count("?"), 1)
        self.assertTrue(style.is_wellformed_question(r["ask"]))

    def test_jualan_sehari_tanpa_hari_beroperasi_tanya_satu_soalan(self):
        q = "Unjuran harga RM5 kos RM2 jual 20 sehari"
        r = P.extract_inputs(FakeHaiku([{"unit_price": 5, "unit_cost": 2, "units_sold": 20, "period": "day"}]), q)
        self.assertEqual(r["ask"], "Berapa hari sebulan anda beroperasi?")
        r = P.extract_inputs(FakeHaiku([{"unit_price": 5, "unit_cost": 2, "units_sold": 20, "period": "day", "operating_days_per_month": 26}]),
                             q + " selama 26 hari")
        self.assertIsNone(r["ask"])

    def test_tempoh_jualan_tidak_jelas_ditanya(self):
        r = P.extract_inputs(FakeHaiku([{"unit_price": 5, "unit_cost": 2, "units_sold": 20}]), "Unjuran harga RM5 kos RM2 jual 20 unit")
        self.assertEqual(r["ask"], "Adakah bilangan jualan itu sehari atau sebulan?")

    def test_semua_soalan_penjelasan_berbentuk_betul(self):
        for k, v in P.ASK.items():
            self.assertTrue(style.is_wellformed_question(style.normalize_question(v)), k)

    def test_output_rosak_membawa_usage(self):
        for buruk in ("bukan json", "[]", '"teks"'):
            with self.assertRaises(BadModelOutput, msg=buruk) as c:
                P.extract_inputs(FakeHaiku([buruk], tokens=(7, 3)), self.Q)
            self.assertEqual(c.exception.usage, (7, 3))

    def test_pagar_kod_json_diterima(self):
        r = P.extract_inputs(FakeHaiku(["```json\n" + json.dumps(self.FULL) + "\n```"]), self.Q)
        self.assertIsNone(r["ask"])

    def test_tamat_masa_membawa_anggaran_token(self):
        h = FakeHaiku([ModelTimeout("lambat")])
        with self.assertRaises(ModelTimeout) as c:
            P.extract_inputs(h, self.Q)
        self.assertEqual(c.exception.usage, (estimate_input_tokens(h.calls[0]["system"], h.calls[0]["user"]), 0))
        self.assertEqual(len(h.calls), 1 + L.API_RETRY_COUNT)

    def test_tiada_angka_unjuran_ditaip_model_dalam_extract(self):
        # Ekstraksi hanya menghantar prompt tetap dan soalan; pengiraan tidak pernah diminta daripada model.
        h = FakeHaiku([self.FULL])
        P.extract_inputs(h, self.Q)
        self.assertNotIn("kira", h.calls[0]["system"].lower().split("jangan")[0])
        self.assertIn("Jangan meneka, mengira atau mereka nilai", h.calls[0]["system"])


class TestRugi(unittest.TestCase):
    def test_paparan_rugi_tiga_senario(self):
        # Kos tetap RM2,000: sederhana 450 x RM3 = RM1,350 tolak RM2,000; konservatif 315 x RM3 = RM945; optimis 585 x RM3 = RM1,755.
        r = P.compute(dict(BASE, monthly_fixed_cost=2000))
        self.assertEqual([s["display"]["net_profit"] for s in r["scenarios"]], ["-RM1,055.00", "-RM650.00", "-RM245.00"])
        self.assertEqual([s["profitable"] for s in r["scenarios"]], [False, False, False])
        teks = P.render_text(r)
        self.assertIn("untung bersih -RM650.00", teks)
        self.assertNotIn("tempoh pulang modal", teks.split("Senario Sederhana")[1].split("\n")[0])


class TestNilaiBesar(unittest.TestCase):
    def test_harga_amat_besar_impossible_bukan_pengecualian(self):
        r = P.compute({"unit_price": Decimal("1e26"), "unit_cost": 2, "units_sold": 100})
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "impossible")
        self.assertEqual(r["message"], P.MSG_TOO_BIG)
        self.assertNotIn("scenarios", r)

    def test_kos_tetap_amat_besar_impossible(self):
        r = P.compute(dict(BASE, monthly_fixed_cost=Decimal("1e30")))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))

    def test_breakeven_impossible_tidak_melempar_keyerror(self):
        gagal = {"ok": False, "calc": "breakeven_units", "code": "impossible", "message": "x"}
        asal = P.calc.breakeven_units
        P.calc.breakeven_units = lambda *a: gagal
        try:
            r = P.compute(BASE)
        finally:
            P.calc.breakeven_units = asal
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))

    def test_input_biasa_tidak_berubah(self):
        r = P.compute(BASE)
        self.assertTrue(r["ok"])
        self.assertEqual(r["breakeven_units"], 100)
        self.assertEqual(r["scenarios"][1]["display"]["net_profit"], "RM1,050.00")


if __name__ == "__main__":
    unittest.main()
