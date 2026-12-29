import re, unittest
from app import calc, format_spec as F, render_chat as R, style
from app.disclaimer import DISCLAIMER

SAMPEL = {
    "margin": {"revenue": 2250, "variable_cost": 900},
    "breakeven": {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": 1000, "monthly_net_profit": 1050},
    "cost_breakdown": {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 400)]},
    "comparison": {"a": 200, "b": 250, "unit": "rm"},
    "checklist": {"price": True, "cost": False},
    "contribution": {"price": 10, "variable_cost_unit": 6},
    "breakeven_rm": {"fixed_cost": 1200, "price": 10, "variable_cost_unit": 6, "actual_sales": 5000},
    "pricing": {"cost": 80, "price": 100, "markup_pct": 25, "margin_pct": 20},
    "cogs": {"opening_stock": 1000, "purchases": 500, "closing_stock": 300},
    "income_statement": {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 5000},
    "penyata_untung_rugi_berpaut": {"revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100},
    "aliran_tunai": {"cash_open": 5000, "oca_open": 1800, "oca_close": 2000, "payables_open": 300, "payables_close": 400, "capex": 1000,
                     "revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100},
    "kunci_kira_kira": {"cash_open": 5000, "oca_open": 1800, "fa_open": 4000, "payables_open": 300, "loan_open_cur": 500, "loan_open_nc": 1500, "equity_open": 8500,
                        "oca_close": 2000, "payables_close": 400, "capex": 1000,
                        "revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100},
    "ramalan": {"periods": 2, "base_revenue": 10000, "growth_pct": 10, "cogs_pct": 40, "oca_pct": 20, "payables_pct": 10, "operating_cost": 2000,
                "depreciation": 500, "interest": 100, "capex": 1000, "cash_open": 5000, "oca_open": 1800, "fa_open": 4000, "payables_open": 300,
                "loan_open_cur": 500, "loan_open_nc": 1500, "equity_open": 8500},
}


class TestRenderChat(unittest.TestCase):
    def test_margin_angka_dalam_teks_sama_dengan_calc(self):
        t = R.render("margin", SAMPEL["margin"])
        self.assertIn("## Margin kasar", t)
        self.assertIn("| Margin kasar | %s |" % calc.gross_margin(2250, 900)["display"], t)
        self.assertIn("| Hasil jualan | RM2,250.00 |", t)

    def test_titik_pulang(self):
        t = R.render("breakeven", SAMPEL["breakeven"])
        self.assertIn("| Titik pulang sebulan | %s |" % calc.breakeven_units(300, 5, 2)["display"], t)
        self.assertIn("| Tempoh pulang modal | 0.95 bulan |", t)

    def test_pecahan_kos_jadual(self):
        t = R.render("cost_breakdown", SAMPEL["cost_breakdown"])
        self.assertIn("| Jenis kos | Jumlah | Bahagian |", t)
        self.assertIn("| Sewa | RM600.00 | 60.0% |", t)

    def test_perbandingan(self):
        t = R.render("comparison", SAMPEL["comparison"])
        self.assertIn("| Beza | RM50.00 |", t)
        self.assertIn("| Perubahan peratus | 25.0% |", t)

    def test_senarai_semak(self):
        t = R.render("checklist", SAMPEL["checklist"])
        self.assertIn("\u2022 [x] Harga jual seunit sudah ada", t)
        self.assertIn("\u2022 [ ] Kos seunit sudah ada", t)
        self.assertIn("\u2022 (belum disemak) Kos tetap sebulan sudah dimasukkan", t)
        self.assertFalse([l for l in t.splitlines() if l.startswith("- ")])  # sengkang awal baris dibuang oleh strip_dashes; titik bulat kekal
        self.assertEqual(style.strip_dashes(t).count("\u2022"), 6)

    def test_setiap_topik_ada_disclaimer_dan_tiada_dash(self):
        for k, nilai in SAMPEL.items():
            t = R.render(k, nilai)
            self.assertTrue(t.rstrip().endswith(DISCLAIMER), k)
            self.assertFalse(style.has_dash(t), k)

    def test_istilah_dan_takrif_dari_calc(self):
        t = R.render("margin", SAMPEL["margin"])
        term, defn = calc.describe("gross_margin")
        self.assertIn("\u2022 %s: %s" % (term, defn), t)

    def test_setiap_angka_dalam_teks_datang_daripada_resolve(self):
        for k, nilai in SAMPEL.items():
            r = F.resolve(k, nilai)
            diizinkan = set()
            for s in r["sections"]:
                for row in s["rows"]:
                    if row["kind"] == "parts":
                        for p in row["value"]:
                            diizinkan |= {p["amount_display"], p["share_display"]}
                    elif row["kind"] == "periods":
                        diizinkan |= set(row["headers"])
                        for p in row["value"]:
                            diizinkan |= set(p["displays"]) | ({p["change"]} if p["change"] else set())
                    elif row["display"]:
                        diizinkan.add(row["display"])
            teks = R.render_resolved(r)
            teks_tanpa_takrif = teks.split("### Istilah")[0]
            for sel in re.findall(r"\|([^|\n]+)\|", teks_tanpa_takrif):
                sel = sel.strip()
                if re.search(r"\d", sel):
                    self.assertIn(sel.split(" (")[0], diizinkan, (k, sel))

    def test_kegagalan_tiada_angka_direka(self):
        t = R.render("margin", {"revenue": 0, "variable_cost": 5})
        self.assertEqual(t, "Tidak dapat mengira margin kasar: tidak boleh bahagi dengan sifar: hasil jualan ialah sifar.")
        self.assertNotRegex(t, r"\d")
        self.assertIn("input wajib tiada", R.render("margin", {}))

    def test_tiada_data_dipaparkan_bersama_sebab(self):
        t = R.render("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2})
        self.assertIn("| Tempoh pulang modal | Tiada data (input wajib tiada: modal permulaan) |", t)

    def test_garis_tegak_dalam_nama_tidak_memecahkan_jadual(self):
        t = R.render("cost_breakdown", {"total_cost": 100, "parts": [("A|B", 50)]})
        self.assertIn("| A/B | RM50.00 | 50.0% |", t)

    def test_pemapar_tidak_membuat_pengiraan(self):
        with open(R.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("Decimal", src)
        self.assertNotIn("quantize", src)


class TestTopikBaharu(unittest.TestCase):
    def test_setiap_topik_ada_sampel(self):
        self.assertEqual(set(SAMPEL), set(F.TOPICS))

    def test_margin_sumbangan_sama_dengan_calc(self):
        t = R.render("contribution", SAMPEL["contribution"])
        self.assertIn("| Margin sumbangan seunit | %s |" % calc.contribution_margin_unit(10, 6)["display"], t)
        self.assertIn("| Nisbah margin sumbangan | %s |" % calc.contribution_margin_ratio(10, 6)["display"], t)
        self.assertIn("| Margin sumbangan seunit | RM4.00 |", t)

    def test_titik_pulang_rm_sama_dengan_calc(self):
        t = R.render("breakeven_rm", SAMPEL["breakeven_rm"])
        ratio = calc.contribution_margin_ratio(10, 6)["value"]
        be = calc.breakeven_sales_rm(1200, ratio)
        self.assertIn("| Jualan untuk pulang modal sebulan | %s |" % be["display"], t)
        self.assertIn("| Margin keselamatan | %s |" % calc.margin_of_safety(5000, be["value"])["display"], t)
        self.assertIn("RM3,000.00", t)

    def test_harga_sama_dengan_calc(self):
        t = R.render("pricing", SAMPEL["pricing"])
        self.assertIn("| Harga kos tambah | %s |" % calc.cost_plus_price(80, 25)["display"], t)
        self.assertIn("| Harga untuk margin sasaran | %s |" % calc.price_for_target_margin(80, 20)["display"], t)
        self.assertIn("| Markup semasa | %s |" % calc.markup_from_cost(80, 100)["display"], t)
        self.assertIn("| Margin bagi markup itu | %s |" % calc.markup_margin_convert(25, "markup_to_margin")["display"], t)
        self.assertIn("\u2022 Markup dan margin: ", t)

    def test_harga_kos_sahaja_tiada_data_bersama_sebab(self):
        t = R.render("pricing", {"cost": 80, "margin_pct": 100})
        self.assertIn("| Harga untuk margin sasaran | Tiada data (margin mesti kurang daripada 100 peratus) |", t)

    def test_kos_barang_dijual(self):
        t = R.render("cogs", SAMPEL["cogs"])
        self.assertIn("| Kos barang dijual | %s |" % calc.cogs(1000, 500, 300)["display"], t)
        self.assertIn("Stok akhir", t)

    def test_cogs_mustahil_tiada_angka_direka(self):
        t = R.render("cogs", {"opening_stock": 10, "purchases": 5, "closing_stock": 99})
        self.assertEqual(t, "Tidak dapat mengira kos barang dijual: stok akhir tidak boleh melebihi stok awal tambah belian.")

    def test_penyata_untung_rugi_rugi_dipapar_negatif(self):
        t = R.render("income_statement", SAMPEL["income_statement"])
        gross = calc.difference(6000, 10000, unit="rm")
        net = calc.difference(5000, gross["value"], unit="rm")
        self.assertIn("| Untung kasar | %s |" % gross["display"], t)
        self.assertIn("| Untung bersih (belum termasuk cukai dan SST) | %s |" % net["display"], t)
        self.assertIn("-RM1,000.00", t)
        self.assertIn("belum termasuk cukai dan SST", t)

    def test_pecahan_kos_jumlah_tidak_sama_ada_catatan(self):
        t = R.render("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 600)]})
        self.assertIn("Amaran: jumlah bahagian melebihi jumlah kos, jadi peratusan tidak boleh dipercayai.", t)
        kurang = R.render("cost_breakdown", {"total_cost": 1000, "parts": [("Sewa", 600), ("Bahan", 300)]})
        self.assertIn("Catatan: senarai bahagian belum meliputi seluruh kos.", kurang)
        self.assertNotIn("Amaran", kurang)
        self.assertNotIn("Catatan", R.render("cost_breakdown", SAMPEL["cost_breakdown"]))

    def test_titik_pulang_rugi_dipapar_tiada_data(self):
        t = R.render("breakeven", {"fixed_cost": 300, "unit_price": 5, "unit_cost": 2, "startup_capital": 1000, "monthly_net_profit": -200})
        self.assertIn("| Untung bersih sebulan (negatif jika rugi) | -RM200.00 |", t)
        self.assertIn("| Tempoh pulang modal | Tiada data (bisnes belum untung pada andaian ini) |", t)

    def test_penyata_dipapar_istilah_dan_margin_bersih(self):
        t = R.render("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 2500})
        self.assertIn("| Margin bersih | 15.0% |", t)
        self.assertIn("\u2022 Untung kasar: Hasil tolak kos barang dijual, sebelum kos operasi.", t)
        self.assertNotIn("Beza", t)
        self.assertNotIn("Selisih", t)
