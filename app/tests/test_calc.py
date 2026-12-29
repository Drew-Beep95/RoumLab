import inspect, unittest
from decimal import Decimal
from app import calc as C, format_spec as F, projection as P, render_chat as R, style
from app.tests.test_projection import BASE


class TestMikro(unittest.TestCase):
    def test_margin_kasar(self):
        r = C.gross_margin(2250, 900)
        self.assertTrue(r["ok"])
        self.assertEqual((r["value"], r["unit"], r["display"]), (Decimal(60), "pct", "60.0%"))
        self.assertEqual(r["inputs"], {"revenue": Decimal(2250), "variable_cost": Decimal(900)})

    def test_margin_negatif_bila_kos_melebihi_hasil(self):
        self.assertEqual(C.gross_margin(100, 150)["display"], "-50.0%")

    def test_margin_hasil_sifar_bahagi_sifar(self):
        r = C.gross_margin(0, 10)
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "zero_divide", "revenue"))
        self.assertNotIn("value", r)

    def test_kos_seunit(self):
        self.assertEqual(C.unit_cost(900, 450)["display"], "RM2.00")
        self.assertEqual(C.unit_cost(100, 3)["display"], "RM33.33")
        self.assertEqual(C.unit_cost(100, 0)["code"], "zero_divide")

    def test_titik_pulang_unit_bundar_ke_atas(self):
        self.assertEqual(C.breakeven_units(300, 5, 2)["value"], Decimal(100))
        self.assertEqual(C.breakeven_units(10, "2.33", 1)["display"], "8")  # 10 / 1.33 = 7.52
        self.assertEqual(C.breakeven_units(0, 5, 2)["value"], Decimal(0))

    def test_titik_pulang_tiada_untung_seunit(self):
        for harga, kos in ((2, 3), (3, 3)):
            r = C.breakeven_units(300, harga, kos)
            self.assertEqual((r["ok"], r["code"]), (False, "impossible"), (harga, kos))

    def test_tempoh_pulang_modal(self):
        self.assertEqual(C.payback_months(1000, 1050)["display"], "0.95 bulan")
        for untung in (0, "0"):
            self.assertEqual(C.payback_months(1000, untung)["code"], "not_profitable")

    def test_pecahan_kos(self):
        self.assertEqual(C.cost_share(600, 1000)["display"], "60.0%")
        self.assertEqual(C.cost_share(1, 3)["display"], "33.3%")
        self.assertEqual(C.cost_share(5, 0)["code"], "zero_divide")
        self.assertEqual(C.cost_share(1001, 1000)["code"], "impossible")


class TestMakro(unittest.TestCase):
    def test_purata(self):
        r = C.average([10, 20, "30.5"], unit="rm")
        self.assertEqual(r["value"].quantize(Decimal("0.0001")), Decimal("20.1667"))
        self.assertEqual(r["display"], "RM20.17")
        self.assertEqual(r["inputs"]["values"], (Decimal(10), Decimal(20), Decimal("30.5")))

    def test_purata_kosong_atau_tidak_sah(self):
        self.assertEqual(C.average([])["code"], "missing")
        self.assertEqual(C.average(None)["code"], "missing")
        self.assertEqual(C.average([1, None])["code"], "missing")
        self.assertEqual(C.average([1, -2])["code"], "invalid")
        self.assertEqual(C.average([1, "abc"])["code"], "invalid")
        self.assertEqual(C.average([1], unit="euro")["code"], "invalid")

    def test_perubahan_peratus(self):
        self.assertEqual(C.percent_change(200, 250)["display"], "25.0%")
        self.assertEqual(C.percent_change(200, 150)["display"], "-25.0%")
        self.assertEqual(C.percent_change(0, 50)["code"], "zero_divide")

    def test_kadar_pertumbuhan_kompaun(self):
        self.assertEqual(C.growth_rate(100, 121, 2)["display"], "10.0%")
        self.assertEqual(C.growth_rate(100, 100, 5)["display"], "0.0%")
        self.assertEqual(C.growth_rate(100, 0, 3)["display"], "-100.0%")
        self.assertEqual(C.growth_rate(0, 10, 2)["code"], "zero_divide")
        self.assertEqual(C.growth_rate(100, 121, 0)["code"], "zero_divide")

    def test_beza(self):
        self.assertEqual(C.difference(300, 250, unit="rm")["display"], "-RM50.00")
        self.assertEqual(C.difference(1, 4)["display"], "3.00")
        self.assertEqual(C.difference(1, 4, unit="x")["code"], "invalid")


class TestInputDitolak(unittest.TestCase):
    def test_semua_pengiraan_tolak_input_hilang_negatif_dan_bukan_nombor(self):
        contoh = {"gross_margin": dict(revenue=10, variable_cost=5), "unit_cost": dict(total_cost=10, units=5),
                  "breakeven_units": dict(fixed_cost=10, unit_price=5, unit_cost=2), "payback_months": dict(startup_capital=10, monthly_net_profit=5),
                  "cost_share": dict(part=1, total=5), "percent_change": dict(old=1, new=2), "growth_rate": dict(start=1, end=2, periods=2),
                  "difference": dict(a=1, b=2)}
        for key, args in contoh.items():
            self.assertTrue(C.run(key, **args)["ok"], key)
            for nama in args:
                for buruk, kod in ((None, "missing"), (-1, "invalid"), ("abc", "invalid"), (True, "invalid"), (float("nan"), "invalid")):
                    if buruk == -1 and nama in C.SIGNED.get(key, ()):
                        continue  # medan bertanda menerima negatif (diuji dalam TestBertanda)
                    r = C.run(key, **dict(args, **{nama: buruk}))
                    self.assertEqual((r["ok"], r["code"], r["field"]), (False, kod, nama), (key, nama, buruk))

    def test_tiada_float_dalam_hasil(self):
        r = C.growth_rate(100, 150, 3)
        self.assertIsInstance(r["value"], Decimal)
        self.assertTrue(all(isinstance(v, Decimal) for v in r["inputs"].values()))


class TestIstilah(unittest.TestCase):
    def test_setiap_pengiraan_ada_istilah_takrif_dan_aras(self):
        for key, c in C.CALCS.items():
            self.assertTrue(c["term"] and c["definition"], key)
            self.assertIn(c["level"], ("mikro", "makro"))
            self.assertFalse(style.has_dash(c["term"] + c["definition"]), key)
            self.assertLess(len(c["definition"].split()), 30, key)
            self.assertEqual(c["fn"].__name__, key)
            self.assertEqual(C.describe(key), (c["term"], c["definition"]))

    def test_nama_tidak_dikenali(self):
        self.assertFalse(C.exists("tiada"))
        with self.assertRaises(KeyError):
            C.run("tiada")


class TestSelarasDenganProjection(unittest.TestCase):
    def test_angka_unjuran_sama_dengan_calc(self):
        r = P.compute(BASE)
        mid = r["scenarios"][1]
        self.assertEqual(r["breakeven_units"], int(C.breakeven_units(300, 5, 2)["value"]))
        self.assertEqual(mid["display"]["gross_margin"], C.gross_margin(2250, 900)["display"])
        self.assertEqual(mid["display"]["payback_months"], C.payback_months(1000, 1050)["display"])


class TestBertanda(unittest.TestCase):
    def test_tempoh_pulang_modal_rugi_atau_sifar_ialah_not_profitable(self):
        for untung in (-200, "-0.01", 0):
            r = C.payback_months(1000, untung)
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "not_profitable", "monthly_net_profit"), untung)
            self.assertNotIn("value", r)
        self.assertEqual(C.payback_months(1000, 250)["display"], "4.00 bulan")  # 1000 / 250
        self.assertEqual(C.payback_months(-1, 250)["code"], "invalid")  # modal tetap tidak boleh negatif
        self.assertEqual(C.payback_months(1000, "abc")["code"], "invalid")

    def test_perubahan_peratus_bertanda(self):
        self.assertEqual(C.percent_change(-100, -50)["display"], "50.0%")  # (-50 + 100) / 100
        self.assertEqual(C.percent_change(100, -50)["display"], "-150.0%")  # (-50 - 100) / 100
        self.assertEqual(C.percent_change(-100, 0)["display"], "100.0%")
        self.assertEqual(C.percent_change(0, -5)["code"], "zero_divide")
        self.assertEqual(C.percent_change("abc", 1)["code"], "invalid")

    def test_perubahan_peratus_sifar_negatif_tiada_tanda(self):
        self.assertEqual(C.percent_change(1000, "999.9")["display"], "0.0%")  # -0.01 peratus dibundar ke sifar

    def test_beza_bertanda(self):
        self.assertEqual(C.difference(-5, 3)["display"], "8.00")
        self.assertEqual(C.difference(-5, -9, unit="rm")["display"], "-RM4.00")

    def test_kadar_pertumbuhan_limpahan_pulang_kegagalan_berstruktur(self):
        r = C.growth_rate(1, 2, "0.0000001")  # 2 kuasa 10 juta melimpah
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "periods"))
        self.assertNotIn("value", r)
        self.assertEqual(C.growth_rate(1, 2, "0.00000000000000000000000000001")["code"], "impossible")
        self.assertEqual(C.growth_rate(100, 121, 2)["display"], "10.0%")  # kes biasa tidak terjejas

    def test_nilai_tidak_bertanda_masih_tolak_negatif(self):
        self.assertEqual(C.growth_rate(-1, 2, 2)["code"], "invalid")
        self.assertEqual(C.gross_margin(-1, 2)["code"], "invalid")
        self.assertEqual(C.breakeven_units(-1, 5, 2)["code"], "invalid")


class TestLimpahan(unittest.TestCase):
    BESAR = Decimal("1e27")

    def assertImpossible(self, r):
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertEqual(r["message"], "nilai terlalu besar untuk dikira atau dipaparkan")

    def test_setiap_format_gagal_berstruktur(self):
        self.assertImpossible(C.unit_cost(self.BESAR, 1))  # rm
        self.assertImpossible(C.margin_of_safety("0.0000001", self.BESAR))  # pct
        self.assertImpossible(C.percent_change("0.0000001", Decimal("1e20")))
        self.assertImpossible(C.growth_rate(1, Decimal("1e60"), 1))
        self.assertImpossible(C.breakeven_units(self.BESAR, 2, 1))  # units
        self.assertImpossible(C.payback_months(self.BESAR, "0.01"))  # months
        self.assertImpossible(C.average([self.BESAR]))  # number

    def test_resolve_topik_penuh_gagal_berstruktur(self):
        r = F.resolve("comparison", {"a": "0.0000001", "b": Decimal("1e27"), "unit": "rm"})
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        r = F.resolve("margin", {"revenue": Decimal("1e27"), "variable_cost": 1})
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "revenue"))
        self.assertEqual(R.render("margin", {"revenue": Decimal("1e27"), "variable_cost": 1}),
                         "Tidak dapat mengira margin kasar: nilai terlalu besar untuk dikira atau dipaparkan: Hasil jualan.")

    def test_percent_change_asal_negatif_berbanding_nilai_mutlak(self):
        self.assertEqual(C.percent_change(-100, -50)["display"], "50.0%")  # (-50 - -100) / |-100|
        self.assertEqual(C.percent_change(-100, -150)["display"], "-50.0%")
        term, takrif = C.describe("percent_change")
        self.assertIn("Dengan asal negatif, perubahan dikira berbanding nilai mutlak asal", takrif)
