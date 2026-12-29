import copy, unittest
from decimal import Decimal
from app import calc, format_spec as F, style


def salin():
    return copy.deepcopy(F.TOPICS)


class TestSpesifikasi(unittest.TestCase):
    def test_topik_permulaan_ada(self):
        self.assertEqual(set(F.TOPICS), {"margin", "breakeven", "cost_breakdown", "comparison", "checklist", "contribution", "breakeven_rm", "pricing", "cogs",
                                         "income_statement", "penyata_untung_rugi_berpaut", "aliran_tunai", "kunci_kira_kira", "ramalan"})

    def test_sah_semasa_muat_dan_setiap_pengiraan_wujud(self):
        self.assertTrue(F.validate_spec(F.TOPICS))
        for t in F.TOPICS.values():
            for f in F._fields(t):
                if f["kind"] in ("calc", "parts"):
                    self.assertTrue(calc.exists(f["calc"]), f["calc"])

    def test_pengiraan_tiada_dalam_calc_ditolak(self):
        t = salin()
        t["margin"]["sections"][1]["fields"][0]["calc"] = "tiada_pengiraan"
        with self.assertRaisesRegex(F.SpecError, "tiada_pengiraan"):
            F.validate_spec(t)
        t = salin()
        t["cost_breakdown"]["sections"][1]["fields"][0]["calc"] = "tiada_pengiraan"
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_hujah_tidak_sepadan_ditolak(self):
        t = salin()
        t["margin"]["sections"][1]["fields"][0]["args"] = {"revenue": "revenue"}
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_rujukan_medan_tiada_ditolak(self):
        t = salin()
        t["margin"]["sections"][1]["fields"][0]["args"]["revenue"] = "tiada_medan"
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)
        t = salin()
        t["margin"]["sections"][0]["chart"]["series"] = ["tiada_medan"]
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_carta_jenis_tidak_sah_kunci_berganda_dan_dash_ditolak(self):
        t = salin()
        t["margin"]["sections"][0]["chart"]["type"] = "radar"
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)
        t = salin()
        t["margin"]["sections"][1]["fields"][0]["key"] = "revenue"
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)
        t = salin()
        t["margin"]["title"] = "Margin %s kasar" % chr(0x2014)
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_semua_label_tiada_dash_dan_tidak_kosong(self):
        for t in F.TOPICS.values():
            self.assertFalse(style.has_dash(t["title"]))
            for s in t["sections"]:
                self.assertTrue(s["heading"])
                for f in s["fields"]:
                    if f["kind"] != "param":
                        self.assertTrue(f["label"] and not style.has_dash(f["label"]))

    def test_spesifikasi_tidak_bergantung_pada_sembang(self):
        import app.format_spec as mod
        self.assertNotIn("render_chat", vars(mod))
        with open(mod.__file__, encoding="utf-8") as f:
            self.assertNotIn("import render_chat", f.read())


class TestResolve(unittest.TestCase):
    def rows(self, r):
        return {row["key"]: row for s in r["sections"] for row in s["rows"]}

    def test_margin_angka_sama_dengan_calc(self):
        r = F.resolve("margin", {"revenue": 2250, "variable_cost": 900})
        self.assertTrue(r["ok"])
        rows = self.rows(r)
        self.assertEqual(rows["margin"]["display"], calc.gross_margin(2250, 900)["display"])
        self.assertEqual(rows["margin"]["value"], Decimal(60))
        self.assertEqual(rows["revenue"]["display"], "RM2,250.00")
        self.assertEqual(r["sections"][0]["chart"]["points"][0], ("Hasil jualan", Decimal(2250), "RM2,250.00"))

    def test_input_wajib_hilang_gagal_tanpa_angka(self):
        r = F.resolve("margin", {"revenue": 2250})
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", "variable_cost"))
        self.assertNotIn("sections", r)

    def test_input_negatif_dan_bahagi_sifar(self):
        self.assertEqual(F.resolve("margin", {"revenue": -1, "variable_cost": 1})["code"], "invalid")
        self.assertEqual(F.resolve("margin", {"revenue": 0, "variable_cost": 1})["code"], "zero_divide")
        self.assertEqual(F.resolve("margin", None)["code"], "missing")

    def test_titik_pulang_pilihan_tiada_menjadi_tiada_data(self):
        r = F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2})
        rows = self.rows(r)
        self.assertEqual(rows["breakeven"]["display"], "100")
        self.assertEqual((rows["payback"]["status"], rows["payback"]["display"]), ("tiada_data", "Tiada data"))
        self.assertEqual(rows["startup_capital"]["display"], "Tiada data")
        self.assertTrue(rows["payback"]["note"])

    def test_titik_pulang_dengan_modal_dan_untung(self):
        r = F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": 1000, "monthly_net_profit": 1050})
        self.assertEqual(self.rows(r)["payback"]["display"], "0.95 bulan")

    def test_titik_pulang_tiada_untung_seunit_gagal(self):
        r = F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 2, "unit_cost": 3})
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))

    def test_untung_bersih_sifar_tidak_mereka_tempoh(self):
        r = F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": 1000, "monthly_net_profit": 0})
        self.assertEqual(self.rows(r)["payback"]["status"], "tiada_data")

    def test_pecahan_kos(self):
        r = F.resolve("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 400)]})
        parts = self.rows(r)["parts"]["value"]
        self.assertEqual([(p["name"], p["amount_display"], p["share_display"]) for p in parts],
                         [("Sewa", "RM600.00", "60.0%"), ("Bahan", "RM400.00", "40.0%")])
        self.assertEqual([p[2] for p in r["sections"][1]["chart"]["points"]], ["60.0%", "40.0%"])

    def test_pecahan_kos_tidak_sah(self):
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 1000})["code"], "missing")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 1000, "parts": []})["code"], "missing")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 0, "parts": [("A", 1)]})["code"], "zero_divide")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 100, "parts": [("A", 101)]})["code"], "impossible")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 100, "parts": [("A", -1)]})["code"], "invalid")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 100, "parts": [("", 1)]})["code"], "invalid")
        self.assertEqual(F.resolve("cost_breakdown", {"total_cost": 100, "parts": ["A"]})["code"], "invalid")

    def test_perbandingan_dua_nilai(self):
        r = F.resolve("comparison", {"a": 200, "b": 250, "unit": "rm"})
        rows = self.rows(r)
        self.assertEqual((rows["a"]["display"], rows["diff"]["display"], rows["change"]["display"]), ("RM200.00", "RM50.00", "25.0%"))
        self.assertNotIn("unit", rows)

    def test_perbandingan_nilai_asal_sifar_beza_kekal(self):
        rows = self.rows(F.resolve("comparison", {"a": 0, "b": 5, "unit": "units"}))
        self.assertEqual(rows["diff"]["display"], "5")
        self.assertEqual(rows["change"]["display"], "Tiada data")

    def test_perbandingan_unit_tidak_dikenali(self):
        self.assertEqual(F.resolve("comparison", {"a": 1, "b": 2, "unit": "euro"})["code"], "invalid")

    def test_senarai_semak(self):
        r = F.resolve("checklist", {"price": True, "cost": False})
        rows = self.rows(r)
        self.assertEqual((rows["price"]["display"], rows["cost"]["display"], rows["sales"]["display"]), ("[x]", "[ ]", "belum disemak"))
        self.assertEqual(F.resolve("checklist", {"price": "ya"})["code"], "invalid")

    def test_topik_tiada_ialah_silap_kod(self):
        with self.assertRaises(KeyError):
            F.resolve("tiada", {})


class TestPecahanKosHujah(unittest.TestCase):
    def test_parts_dengan_pengiraan_hujah_salah_ditolak(self):
        for nama in ("unit_cost", "gross_margin", "percent_change"):
            t = salin()
            t["cost_breakdown"]["sections"][1]["fields"][0]["calc"] = nama
            with self.assertRaisesRegex(F.SpecError, "part dan total"):
                F.validate_spec(t)

    def test_jumlah_bahagian_tidak_sama_dengan_jumlah_kos(self):
        r = F.resolve("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 600)]})
        self.assertTrue(r["ok"])
        row = [x for x in r["sections"][1]["rows"] if x["key"] == "parts"][0]
        self.assertEqual((row["note"], row["note_kind"]), (F.PARTS_OVER_NOTE, "amaran"))
        self.assertEqual([p["share_display"] for p in row["value"]], ["60.0%", "60.0%"])  # 600 / 1000 setiap satu

    def test_jumlah_bahagian_kurang_nota_neutral_dan_sama_tiada_nota(self):
        kurang = F.resolve("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 300)]})
        row = kurang["sections"][1]["rows"][0]
        self.assertEqual((row["note"], row["note_kind"]), ("senarai bahagian belum meliputi seluruh kos", "neutral"))
        self.assertNotIn("amaran", row["note"].lower())
        sama = F.resolve("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 400)]})
        self.assertIsNone(sama["sections"][1]["rows"][0]["note"])


class TestSpesifikasiBaharu(unittest.TestCase):
    def test_hujah_calc_merujuk_calc_terdahulu_sahaja(self):
        t = salin()
        f = t["breakeven_rm"]["sections"][1]["fields"]
        f[0], f[1] = f[1], f[0]  # breakeven_sales sebelum cm_ratio
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_const_bertindih_atau_tidak_sepadan_ditolak(self):
        t = salin()
        t["pricing"]["sections"][2]["fields"][0]["consts"] = {}
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)
        t = salin()
        t["pricing"]["sections"][2]["fields"][0]["consts"]["value"] = "x"
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)


class TestResolveTopikBaharu(unittest.TestCase):
    def rows(self, r):
        return {row["key"]: row for s in r["sections"] for row in s["rows"]}

    def test_margin_sumbangan(self):
        rows = self.rows(F.resolve("contribution", {"price": 10, "variable_cost_unit": 6}))
        self.assertEqual((rows["cm_unit"]["display"], rows["cm_ratio"]["display"]), ("RM4.00", "40.0%"))  # 10 - 6; 4 / 10

    def test_titik_pulang_rm_dan_margin_keselamatan(self):
        r = F.resolve("breakeven_rm", {"fixed_cost": 1200, "price": 10, "variable_cost_unit": 6, "actual_sales": 5000})
        rows = self.rows(r)
        self.assertEqual((rows["cm_ratio"]["display"], rows["breakeven_sales"]["display"], rows["safety"]["display"]),
                         ("40.0%", "RM3,000.00", "40.0%"))  # 4/10; 1200/0.4; (5000-3000)/5000

    def test_titik_pulang_rm_tanpa_jualan_sebenar_tiada_data(self):
        rows = self.rows(F.resolve("breakeven_rm", {"fixed_cost": 1200, "price": 10, "variable_cost_unit": 6}))
        self.assertEqual((rows["safety"]["display"], rows["safety"]["status"]), ("Tiada data", "tiada_data"))
        self.assertTrue(rows["safety"]["note"])

    def test_titik_pulang_rm_margin_sumbangan_tidak_cukup_gagal(self):
        for harga in (6, 5):  # margin sumbangan sifar atau negatif
            r = F.resolve("breakeven_rm", {"fixed_cost": 1200, "price": harga, "variable_cost_unit": 6})
            self.assertEqual((r["ok"], r["code"]), (False, "impossible"), harga)

    def test_harga_markup_dan_margin(self):
        r = F.resolve("pricing", {"cost": 80, "price": 100, "markup_pct": 25, "margin_pct": 20})
        d = {k: v["display"] for k, v in self.rows(r).items()}
        self.assertEqual((d["markup_now"], d["margin_now"], d["margin_of_markup"], d["markup_of_margin"], d["cost_plus"], d["target_price"]),
                         ("25.0%", "20.0%", "20.0%", "25.0%", "RM100.00", "RM100.00"))

    def test_harga_hanya_kos_selebihnya_tiada_data(self):
        rows = self.rows(F.resolve("pricing", {"cost": 80}))
        for k in ("markup_now", "margin_now", "margin_of_markup", "markup_of_margin", "cost_plus", "target_price"):
            self.assertEqual(rows[k]["display"], "Tiada data", k)
            self.assertTrue(rows[k]["note"], k)

    def test_harga_margin_100_tiada_data_dengan_sebab_dan_kos_wajib(self):
        rows = self.rows(F.resolve("pricing", {"cost": 80, "margin_pct": 100}))
        self.assertEqual(rows["target_price"]["display"], "Tiada data")
        self.assertIn("kurang daripada 100", rows["target_price"]["note"])
        self.assertEqual(rows["markup_of_margin"]["display"], "Tiada data")
        self.assertEqual(F.resolve("pricing", {"price": 1})["code"], "missing")

    def test_kos_barang_dijual(self):
        r = F.resolve("cogs", {"opening_stock": 1000, "purchases": 500, "closing_stock": 300})
        self.assertEqual(self.rows(r)["cogs"]["display"], "RM1,200.00")
        r = F.resolve("cogs", {"opening_stock": 1000, "purchases": 500, "closing_stock": 1501})
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "closing_stock"))

    def test_penyata_untung_rugi_untung(self):
        r = F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 1500})
        rows = self.rows(r)
        self.assertEqual((rows["gross_profit"]["display"], rows["net_profit"]["display"]), ("RM4,000.00", "RM2,500.00"))
        self.assertIn("belum termasuk cukai dan SST", rows["net_profit"]["label"])

    def test_penyata_untung_rugi_rugi_dan_untung_kasar_negatif(self):
        rows = self.rows(F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 5000}))
        self.assertEqual(rows["net_profit"]["display"], "-RM1,000.00")  # 4000 - 5000
        rows = self.rows(F.resolve("income_statement", {"revenue": 5000, "cost_of_goods": 6000, "operating_cost": 500}))
        self.assertEqual((rows["gross_profit"]["display"], rows["net_profit"]["display"]), ("-RM1,000.00", "-RM1,500.00"))

    def test_penyata_input_negatif_ditolak(self):
        self.assertEqual(F.resolve("income_statement", {"revenue": -1, "cost_of_goods": 0, "operating_cost": 0})["code"], "invalid")

    def test_rugi_tidak_menggagalkan_titik_pulang(self):
        r = F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": 1000, "monthly_net_profit": -200})
        self.assertTrue(r["ok"])
        rows = self.rows(r)
        self.assertEqual(rows["breakeven"]["display"], "100")
        self.assertEqual(rows["monthly_net_profit"]["display"], "-RM200.00")
        self.assertEqual((rows["payback"]["status"], rows["payback"]["display"]), ("tiada_data", "Tiada data"))
        self.assertEqual(rows["payback"]["note"], "bisnes belum untung pada andaian ini")

    def test_input_lain_masih_tidak_boleh_negatif(self):
        self.assertEqual(F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": -2})["code"], "invalid")
        self.assertEqual(F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": -1})["code"], "invalid")
        self.assertEqual(F.resolve("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "monthly_net_profit": "abc"})["code"], "invalid")

    def test_perbandingan_bertanda(self):
        rows = self.rows(F.resolve("comparison", {"a": -100, "b": -50, "unit": "rm"}))
        self.assertEqual((rows["diff"]["display"], rows["change"]["display"]), ("RM50.00", "50.0%"))


class TestBaikiSemakan(unittest.TestCase):
    def rows(self, r):
        return {row["key"]: row for s in r["sections"] for row in s["rows"]}

    def test_penyata_margin_kiraan_tangan(self):
        # Hasil 10000, kos barang 6000, kos operasi 2500: kasar 4000, bersih 1500, jumlah kos 8500, margin kasar 40.0%, margin bersih 15.0%.
        rows = self.rows(F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 2500}))
        self.assertEqual([rows[k]["display"] for k in ("gross_profit", "net_profit", "total_cost", "gross_margin", "net_margin")],
                         ["RM4,000.00", "RM1,500.00", "RM8,500.00", "40.0%", "15.0%"])
        self.assertEqual((rows["net_margin"]["label"], rows["net_margin"]["term"]), ("Margin bersih", "Margin bersih"))

    def test_penyata_istilah_untung_bukan_beza(self):
        rows = self.rows(F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 2500}))
        for k, istilah in (("gross_profit", "Untung kasar"), ("net_profit", "Untung bersih")):
            self.assertEqual(rows[k]["term"], istilah)
            self.assertNotIn("Selisih", rows[k]["definition"])
            self.assertEqual(rows[k]["calc"], "difference")  # kiraan sama, hanya paparan istilah berbeza

    def test_penyata_hasil_sifar_margin_tiada_data_dengan_sebab(self):
        rows = self.rows(F.resolve("income_statement", {"revenue": 0, "cost_of_goods": 0, "operating_cost": 100}))
        for k in ("gross_margin", "net_margin"):
            self.assertEqual(rows[k]["display"], "Tiada data")
            self.assertIn("hasil ialah sifar", rows[k]["note"])
        self.assertEqual(rows["net_profit"]["display"], "-RM100.00")

    def test_penyata_rugi_margin_bersih_negatif(self):
        rows = self.rows(F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 5000}))
        self.assertEqual(rows["net_margin"]["display"], "-10.0%")

    def test_harga_hilang_mesej_sebut_harga_dan_kos(self):
        rows = self.rows(F.resolve("pricing", {"cost": 80}))
        self.assertEqual(rows["margin_now"]["note"], "input wajib tiada: harga jual seunit")
        self.assertNotIn("hasil jualan", rows["margin_now"]["note"])
        rows = self.rows(F.resolve("pricing", {"cost": 80, "price": 0}))
        self.assertEqual(rows["margin_now"]["note"], "tidak boleh bahagi dengan sifar: harga jual seunit ialah sifar")
        self.assertEqual(self.rows(F.resolve("pricing", {"cost": 80, "price": 100}))["margin_now"]["display"], "20.0%")

    def test_arg_labels_tidak_sah_ditolak(self):
        t = salin()
        t["pricing"]["sections"][1]["fields"][1]["arg_labels"] = {"tiada": "x"}
        with self.assertRaisesRegex(F.SpecError, "arg_labels"):
            F.validate_spec(t)
