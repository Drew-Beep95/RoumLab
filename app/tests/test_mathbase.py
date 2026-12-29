import unittest
from decimal import Decimal
from app import mathbase as M


class TestToDecimal(unittest.TestCase):
    def test_nombor_sah(self):
        for nilai, jangka in ((5, "5"), ("5.25", "5.25"), (" 7 ", "7"), (Decimal("1.5"), "1.5"), (0, "0"), (2.5, "2.5")):
            self.assertEqual(M.to_decimal(nilai), Decimal(jangka), repr(nilai))

    def test_bukan_nombor_atau_negatif_ditolak(self):
        for buruk in (None, True, False, "abc", "", "RM5", "1e5", "1,000", -1, "-3", float("nan"), float("inf"), Decimal("NaN"), [], {}):
            self.assertIsNone(M.to_decimal(buruk), repr(buruk))

    def test_hasil_ialah_decimal_bukan_float(self):
        self.assertIsInstance(M.to_decimal(2.5), Decimal)
        self.assertEqual(M.to_decimal(0.1), Decimal("0.1"))  # tiada ralat perduaan float


class TestPembundaran(unittest.TestCase):
    def test_setengah_ke_atas(self):
        self.assertEqual(M.round_half_up(Decimal("1.005")), Decimal("1.01"))
        self.assertEqual(M.round_half_up(Decimal("2.5"), M.ONE), Decimal("2.5"))
        self.assertEqual(M.round_half_up(Decimal("0.045"), M.ONE), Decimal("0.0"))
        self.assertEqual(M.round_half_up(Decimal("0.05"), M.ONE), Decimal("0.1"))

    def test_ceil_int_sentiasa_ke_atas(self):
        self.assertEqual(M.ceil_int(Decimal("7.52")), 8)
        self.assertEqual(M.ceil_int(Decimal("10")), 10)
        self.assertEqual(M.ceil_int(Decimal("0.0001")), 1)
        self.assertEqual(M.ceil_int(Decimal("0")), 0)


class TestFormat(unittest.TestCase):
    def test_rm(self):
        self.assertEqual(M.rm(Decimal("1350")), "RM1,350.00")
        self.assertEqual(M.rm(Decimal("0.005")), "RM0.01")
        self.assertEqual(M.rm(Decimal("1234567.891")), "RM1,234,567.89")
        self.assertEqual(M.rm(Decimal("-300")), "-RM300.00")

    def test_pct_satu_tempat(self):
        self.assertEqual(M.pct(Decimal("60")), "60.0%")
        self.assertEqual(M.pct(Decimal("33.35")), "33.4%")
        self.assertEqual(M.pct(Decimal("-12.34")), "-12.3%")

    def test_unit_dan_bulan(self):
        self.assertEqual(M.units(Decimal("1500")), "1,500")
        self.assertEqual(M.units(Decimal("1.5")), "1.50")
        self.assertEqual(M.months(Decimal("0.9523")), "0.95 bulan")

    def test_nombor_biasa(self):
        self.assertEqual(M.number(Decimal("1234.5")), "1,234.50")

    def test_semua_pemformat_didaftar(self):
        self.assertEqual(set(M.FORMATTERS), {"rm", "pct", "units", "months", "number"})
        for fn in M.FORMATTERS.values():
            self.assertIsInstance(fn(Decimal("3")), str)


class TestBertanda(unittest.TestCase):
    def test_mod_bertanda_terima_negatif(self):
        for nilai, jangka in ((-3, "-3"), ("-3", "-3"), (" -2.5 ", "-2.5"), (-2.5, "-2.5"), ("4", "4"), (Decimal("-0.5"), "-0.5")):
            self.assertEqual(M.to_decimal(nilai, signed=True), Decimal(jangka), repr(nilai))

    def test_mod_bertanda_masih_tolak_bukan_nombor(self):
        for buruk in (None, True, "--3", "-", "abc", "-1e5", float("nan"), float("-inf"), Decimal("-NaN"), []):
            self.assertIsNone(M.to_decimal(buruk, signed=True), repr(buruk))

    def test_lalai_masih_tolak_negatif(self):
        self.assertIsNone(M.to_decimal(-1))
        self.assertIsNone(M.to_decimal("-1", signed=False))

    def test_sifar_negatif_tiada_tanda(self):
        self.assertEqual(M.rm(M.to_decimal("-0", signed=True)), "RM0.00")
        self.assertEqual(str(M.to_decimal("-0.00", signed=True)), "0.00")


class TestFormatNegatif(unittest.TestCase):
    def test_rm_negatif_dengan_tanda_di_depan(self):
        self.assertEqual(M.rm(Decimal("-300")), "-RM300.00")
        self.assertEqual(M.rm(Decimal("-1234.5")), "-RM1,234.50")
        self.assertEqual(M.rm(Decimal("-0.005")), "-RM0.01")  # bundar setengah ke atas menjauhi sifar

    def test_sifar_negatif_selepas_bundar_tiada_tanda(self):
        self.assertEqual(M.rm(Decimal("-0.001")), "RM0.00")
        self.assertEqual(M.rm(Decimal("-0.004")), "RM0.00")
        self.assertEqual(M.pct(Decimal("-0.04")), "0.0%")
        self.assertEqual(M.pct(Decimal("-0.05")), "-0.1%")
        self.assertEqual(M.number(Decimal("-0.001")), "0.00")
        self.assertEqual(M.units(Decimal("-0.001")), "0")

    def test_units_bundar_dahulu_kemudian_putuskan_bentuk(self):
        self.assertEqual(M.units(Decimal("7.999")), "8")
        self.assertEqual(M.units(Decimal("1234567.999")), "1,234,568")
        self.assertEqual(M.units(Decimal("7.994")), "7.99")
        self.assertEqual(M.units(Decimal("1.5")), "1.50")
        self.assertEqual(M.units(Decimal("0.001")), "0")
        self.assertEqual(M.units(Decimal("-7.999")), "-8")


class TestHadBesar(unittest.TestCase):
    BESAR = Decimal("1e27")

    def test_pembundaran_besar_menaikkan_mathlimit_bukan_invalidoperation(self):
        for fn in (M.rm, M.pct, M.units, M.months, M.number, M.round_half_up):
            with self.assertRaises(M.MathLimit, msg=fn.__name__):
                fn(self.BESAR)
        self.assertEqual(M.rm(Decimal("1e25")), "RM10,000,000,000,000,000,000,000,000.00")  # masih dalam had

    def test_bulan_sifar_negatif_dan_koma_ribuan(self):
        self.assertEqual(M.months(Decimal("-0.001")), "0.00 bulan")
        self.assertEqual(M.months(Decimal("-1.5")), "-1.50 bulan")
        self.assertEqual(M.months(Decimal("1234.5")), "1,234.50 bulan")

    def test_jenis_selain_int_str_decimal_float_ditolak(self):
        for buruk in ((0, (1, 2), 0), [1], {"a": 1}, b"5", 1 + 2j, object()):
            self.assertIsNone(M.to_decimal(buruk), repr(buruk))
            self.assertIsNone(M.to_decimal(buruk, signed=True), repr(buruk))
