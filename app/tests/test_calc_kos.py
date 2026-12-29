"""Ujian pengiraan tahap 1 (perakaunan kos dan pengurusan). Nilai jangkaan dikira tangan, bukan daripada output fungsi."""
import unittest
from decimal import Decimal
from app import calc as C, style

BARU = ("contribution_margin_unit", "contribution_margin_ratio", "breakeven_sales_rm", "margin_of_safety", "target_profit_units",
        "markup_from_cost", "markup_margin_convert", "cost_plus_price", "price_for_target_margin", "cogs", "total_by_type")


class TestMarginSumbangan(unittest.TestCase):
    def test_seunit(self):
        self.assertEqual(C.contribution_margin_unit(10, 6)["display"], "RM4.00")  # 10 - 6
        self.assertEqual(C.contribution_margin_unit(5, 2)["value"], Decimal(3))
        self.assertEqual(C.contribution_margin_unit(3, 5)["display"], "-RM2.00")  # kos berubah melebihi harga
        self.assertEqual(C.contribution_margin_unit(4, 4)["display"], "RM0.00")

    def test_nisbah(self):
        self.assertEqual(C.contribution_margin_ratio(10, 6)["display"], "40.0%")  # 4 / 10
        self.assertEqual(C.contribution_margin_ratio(5, 2)["display"], "60.0%")  # 3 / 5
        self.assertEqual(C.contribution_margin_ratio(3, 5)["display"], "-66.7%")  # -2 / 3
        self.assertEqual(C.contribution_margin_ratio(8, 0)["display"], "100.0%")

    def test_nisbah_harga_sifar(self):
        r = C.contribution_margin_ratio(0, 5)
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "zero_divide", "price"))


class TestPulangModalRm(unittest.TestCase):
    def test_jualan_pulang_modal(self):
        self.assertEqual(C.breakeven_sales_rm(1200, 40)["display"], "RM3,000.00")  # 1200 / 0.40
        self.assertEqual(C.breakeven_sales_rm(300, 60)["value"], Decimal(500))  # 300 / 0.60
        self.assertEqual(C.breakeven_sales_rm(300, 100)["display"], "RM300.00")  # nisbah 100 peratus
        self.assertEqual(C.breakeven_sales_rm(0, 40)["display"], "RM0.00")

    def test_nisbah_mustahil(self):
        for nisbah in (0, -20, "100.1", 150):
            r = C.breakeven_sales_rm(300, nisbah)
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "cm_ratio"), nisbah)

    def test_margin_keselamatan(self):
        self.assertEqual(C.margin_of_safety(5000, 3000)["display"], "40.0%")  # 2000 / 5000
        self.assertEqual(C.margin_of_safety(3000, 3000)["display"], "0.0%")
        self.assertEqual(C.margin_of_safety(2000, 3000)["display"], "-50.0%")  # -1000 / 2000
        self.assertEqual(C.margin_of_safety(2000, 0)["display"], "100.0%")

    def test_margin_keselamatan_jualan_sifar(self):
        r = C.margin_of_safety(0, 3000)
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "zero_divide", "actual_sales"))

    def test_unit_untung_sasaran(self):
        self.assertEqual(C.target_profit_units(1200, 800, 4)["value"], Decimal(500))  # 2000 / 4
        self.assertEqual(C.target_profit_units(1000, 0, 3)["display"], "334")  # 333.33 dibundar ke atas
        self.assertEqual(C.target_profit_units(0, 0, 3)["value"], Decimal(0))
        self.assertEqual(C.target_profit_units(100, 50, 150)["value"], Decimal(1))  # tepat 1

    def test_unit_untung_sasaran_margin_sumbangan_tidak_cukup(self):
        for cm in (0, -2):
            r = C.target_profit_units(1000, 500, cm)
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "cm_unit"), cm)


class TestHarga(unittest.TestCase):
    def test_markup_daripada_kos(self):
        self.assertEqual(C.markup_from_cost(80, 100)["display"], "25.0%")  # 20 / 80
        self.assertEqual(C.markup_from_cost(100, 80)["display"], "-20.0%")  # -20 / 100
        self.assertEqual(C.markup_from_cost(50, 50)["display"], "0.0%")
        self.assertEqual(C.markup_from_cost(0, 10)["code"], "zero_divide")

    def test_markup_ke_margin(self):
        self.assertEqual(C.markup_margin_convert(25, "markup_to_margin")["display"], "20.0%")  # 25 / 125
        self.assertEqual(C.markup_margin_convert(100, "markup_to_margin")["display"], "50.0%")  # 100 / 200
        self.assertEqual(C.markup_margin_convert(0, "markup_to_margin")["display"], "0.0%")

    def test_margin_ke_markup(self):
        self.assertEqual(C.markup_margin_convert(20, "margin_to_markup")["display"], "25.0%")  # 20 / 80
        self.assertEqual(C.markup_margin_convert(50, "margin_to_markup")["display"], "100.0%")  # 50 / 50
        self.assertEqual(C.markup_margin_convert("99", "margin_to_markup")["display"], "9,900.0%")  # 99 / 1

    def test_margin_100_atau_lebih_ditolak(self):
        for margin in (100, 120):
            r = C.markup_margin_convert(margin, "margin_to_markup")
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "value"), margin)

    def test_arah_tidak_dikenali_dan_input_tidak_sah(self):
        self.assertEqual(C.markup_margin_convert(20, "tiada")["code"], "invalid")
        self.assertEqual(C.markup_margin_convert(None, "margin_to_markup")["code"], "missing")
        self.assertEqual(C.markup_margin_convert(-5, "markup_to_margin")["code"], "invalid")

    def test_harga_kos_tambah(self):
        self.assertEqual(C.cost_plus_price(80, 25)["display"], "RM100.00")  # 80 x 1.25
        self.assertEqual(C.cost_plus_price(50, 0)["value"], Decimal(50))
        self.assertEqual(C.cost_plus_price(40, 150)["display"], "RM100.00")  # 40 x 2.5

    def test_harga_untuk_margin_sasaran(self):
        self.assertEqual(C.price_for_target_margin(80, 20)["display"], "RM100.00")  # 80 / 0.80
        self.assertEqual(C.price_for_target_margin(60, 40)["value"], Decimal(100))  # 60 / 0.60
        self.assertEqual(C.price_for_target_margin(70, 0)["display"], "RM70.00")
        self.assertEqual(C.price_for_target_margin(0, 50)["display"], "RM0.00")

    def test_harga_margin_100_atau_lebih_ditolak(self):
        for margin in (100, "100.5", 200):
            r = C.price_for_target_margin(80, margin)
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "margin_pct"), margin)
            self.assertNotIn("value", r)

    def test_markup_dan_harga_saling_konsisten(self):
        markup = C.markup_from_cost(80, 100)["value"]
        self.assertEqual(C.cost_plus_price(80, markup)["value"], Decimal(100))
        margin = C.markup_margin_convert(markup, "markup_to_margin")["value"]
        self.assertEqual(C.price_for_target_margin(80, margin)["value"], Decimal(100))
        self.assertEqual(C.gross_margin(100, 80)["value"], margin)  # margin bersih ialah gross_margin: tiada fungsi berasingan
        self.assertFalse(hasattr(C, "net_margin"))


class TestCogs(unittest.TestCase):
    def test_kos_barang_dijual(self):
        self.assertEqual(C.cogs(1000, 500, 300)["display"], "RM1,200.00")  # 1000 + 500 - 300
        self.assertEqual(C.cogs(0, 0, 0)["value"], Decimal(0))
        self.assertEqual(C.cogs(100, 50, 150)["value"], Decimal(0))  # stok akhir tepat sama dengan yang ada

    def test_stok_akhir_mustahil(self):
        r = C.cogs(1000, 500, 1501)
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "closing_stock"))
        self.assertNotIn("value", r)

    def test_input_negatif_atau_tiada(self):
        self.assertEqual(C.cogs(-1, 5, 0)["code"], "invalid")
        self.assertEqual(C.cogs(1, 5, None)["field"], "closing_stock")


class TestJumlahMengikutJenis(unittest.TestCase):
    ITEM = [("Sewa", 1500, "tetap"), ("Bahan", 800, "berubah"), ("Gaji", 2000, "Tetap"), ("Bungkusan", "200.50", " berubah ")]

    def test_jumlah_tetap_dan_berubah(self):
        self.assertEqual(C.total_by_type(self.ITEM, "tetap")["display"], "RM3,500.00")  # 1500 + 2000
        self.assertEqual(C.total_by_type(self.ITEM, "berubah")["value"], Decimal("1000.50"))  # 800 + 200.50

    def test_item_tanpa_label_ditolak_dengan_soalan(self):
        for label in (None, "", "  "):
            r = C.total_by_type([("Sewa", 100, "tetap"), ("Bahan", 50, label)], "tetap")
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", "items"), repr(label))
            self.assertEqual(r["ask"], "Adakah kos Bahan tetap atau berubah mengikut jualan?")
            self.assertNotIn("value", r)

    def test_label_tidak_dikenali_ditolak_tidak_diteka(self):
        r = C.total_by_type([("Bahan", 50, "campur")], "tetap")
        self.assertEqual((r["ok"], r["code"]), (False, "invalid"))
        self.assertTrue(r["ask"].endswith("?"))

    def test_senarai_atau_item_rosak(self):
        self.assertEqual(C.total_by_type([], "tetap")["code"], "missing")
        self.assertEqual(C.total_by_type(None, "tetap")["code"], "missing")
        self.assertEqual(C.total_by_type([("A", 1)], "tetap")["code"], "invalid")
        self.assertEqual(C.total_by_type([("", 1, "tetap")], "tetap")["code"], "invalid")
        self.assertEqual(C.total_by_type([("A", -1, "tetap")], "tetap")["code"], "invalid")
        self.assertEqual(C.total_by_type([("A", None, "tetap")], "tetap")["code"], "missing")
        self.assertEqual(C.total_by_type(self.ITEM, "lain")["code"], "invalid")

    def test_jenis_tiada_item_jumlah_sifar(self):
        self.assertEqual(C.total_by_type([("Sewa", 100, "tetap")], "berubah")["display"], "RM0.00")


class TestPendaftaran(unittest.TestCase):
    def test_semua_fungsi_baharu_didaftar_dengan_istilah_dan_takrif(self):
        for k in BARU:
            self.assertTrue(C.exists(k), k)
            term, defn = C.describe(k)
            self.assertTrue(term and defn)
            self.assertFalse(style.has_dash(term + defn), k)
            self.assertLess(len(defn.split()), 30, k)
            self.assertEqual(C.CALCS[k]["fn"].__name__, k)

    def test_input_hilang_dan_bukan_nombor_ditolak(self):
        contoh = {"contribution_margin_unit": dict(price=10, variable_cost_unit=6), "contribution_margin_ratio": dict(price=10, variable_cost_unit=6),
                  "breakeven_sales_rm": dict(fixed_cost=10, cm_ratio=40), "margin_of_safety": dict(actual_sales=10, breakeven_sales=5),
                  "target_profit_units": dict(fixed_cost=10, target_profit=5, cm_unit=2), "markup_from_cost": dict(cost=5, price=8),
                  "cost_plus_price": dict(cost=5, markup_pct=10), "price_for_target_margin": dict(cost=5, margin_pct=10),
                  "cogs": dict(opening_stock=10, purchases=5, closing_stock=2)}
        for key, args in contoh.items():
            self.assertTrue(C.run(key, **args)["ok"], key)
            for nama in args:
                for buruk, kod in ((None, "missing"), ("abc", "invalid"), (True, "invalid"), (float("nan"), "invalid")):
                    r = C.run(key, **dict(args, **{nama: buruk}))
                    self.assertEqual((r["ok"], r["code"], r["field"]), (False, kod, nama), (key, nama, buruk))
                if nama not in C.SIGNED.get(key, ()):
                    self.assertEqual(C.run(key, **dict(args, **{nama: -1}))["code"], "invalid", (key, nama))

    def test_hasil_ialah_decimal(self):
        for r in (C.breakeven_sales_rm(100, 30), C.markup_margin_convert(25, "markup_to_margin"), C.cogs(1, 2, 1)):
            self.assertIsInstance(r["value"], Decimal)
