"""Format asas penyata (kumpulan kunci kira-kira, pinjaman dipecah semasa dan bukan semasa, untung sebelum cukai, pendapatan lain).
Nilai jangkaan dikira TANGAN (lihat komen setiap kes), bukan daripada output fungsi."""
import copy, unittest
from decimal import Decimal as D
from app import calc, format_spec as F, render_chat as R
from app.tests.test_linked import AWAL, RAMALAN, TEMPOH, rows, table

# AWAL: pinjaman 500 semasa dan 1500 bukan semasa. Aset semasa 5000 + 1800 = 6800; aset bukan semasa 4000; liabiliti semasa 300 + 500 = 800;
# liabiliti bukan semasa 1500; ekuiti 8500. Aset 6800 + 4000 = 10800 = 800 + 1500 + 8500.


def nilai(r, *kunci):
    x = rows(r)
    return [x[k]["value"] for k in kunci]


class TestCalcBaharu(unittest.TestCase):
    def test_nilai_tangan(self):
        self.assertEqual(calc.loan_total(500, 1500)["value"], D(2000))
        self.assertEqual(calc.loan_noncurrent_portion(2000, 600)["value"], D(1400))
        self.assertEqual(calc.loan_noncurrent_portion(2000, 2000)["value"], D(0))  # semua pinjaman jatuh tempo dalam setahun
        self.assertEqual(calc.total_current_assets(-200, 1800)["value"], D(1600))  # tunai boleh negatif (overdraf)
        self.assertEqual(calc.total_noncurrent_assets(4000)["value"], D(4000))
        self.assertEqual(calc.total_current_liabilities(300, 500)["value"], D(800))
        self.assertEqual(calc.total_noncurrent_liabilities(1500)["value"], D(1500))
        self.assertEqual(calc.total_equity(-200)["display"], "-RM200.00")
        self.assertEqual(calc.profit_before_tax(10000, 4000, 2000, 500, 100, 300)["value"], D(3700))  # 10000 - 4000 - 2000 - 500 - 100 + 300
        self.assertEqual(calc.profit_after_tax(3700, 200)["value"], D(3500))
        self.assertEqual(calc.profit_after_tax(-50, 0)["value"], D(-50))  # untung sebelum cukai boleh rugi

    def test_pendapatan_lain_sifar_sama_dengan_net_profit(self):
        for a in ((10000, 4000, 2000, 500, 100, 200), (100, 80, 50, 0, 0, 0), ("12345.67", "2345.67", 1, 2, 3, 4)):
            pbt = calc.profit_before_tax(*a[:5], 0)["value"]
            self.assertEqual(calc.profit_after_tax(pbt, a[5])["value"], calc.net_profit(*a)["value"], a)

    def test_semasa_melebihi_pinjaman_mesej_manusiawi(self):
        r = calc.loan_noncurrent_portion(2000, 2001)
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "current_loans"))
        self.assertEqual(r["message"], "bahagian semasa pinjaman (RM2,001.00) melebihi jumlah pinjaman (RM2,000.00); sila semak semula angka bahagian semasa")

    def test_input_tidak_sah(self):
        self.assertEqual(calc.loan_noncurrent_portion(2000, None)["code"], "missing")
        self.assertEqual(calc.loan_noncurrent_portion(2000, -1)["code"], "invalid")
        self.assertEqual(calc.loan_total(-1, 5)["code"], "invalid")
        self.assertEqual(calc.profit_before_tax(1, 1, 1, 1, 1, -1)["code"], "invalid")  # pendapatan lain tidak boleh negatif
        self.assertEqual(calc.profit_after_tax(10, -1)["code"], "invalid")
        self.assertEqual(calc.loan_total("9" * 30, 0)["ok"], False)


class TestKumpulanKunciKiraKira(unittest.TestCase):
    def test_kumpulan_awal(self):
        r = F.resolve("kunci_kira_kira", TEMPOH)
        self.assertEqual(nilai(r, "loan_open", "ca_open", "nca_open", "cl_open", "ncl_open", "eq_open", "assets_open", "liab_open"),
                         [D(2000), D(6800), D(4000), D(800), D(1500), D(8500), D(10800), D(2300)])
        self.assertEqual(nilai(r, "balance_open"), [D(0)])

    def test_kumpulan_akhir_lalai_semasa_sifar(self):
        r = F.resolve("kunci_kira_kira", TEMPOH)
        x = rows(r)
        # tunai akhir 7800, aset semasa lain 2000: aset semasa 9800; aset tetap 4500; pemiutang 400; pinjaman 2000 semuanya bukan semasa; ekuiti 11900
        self.assertEqual(nilai(r, "loan_cur_close", "loan_close", "loan_nc_close", "ca_close", "nca_close", "cl_close", "ncl_close", "eq_close"),
                         [D(0), D(2000), D(2000), D(9800), D(4500), D(400), D(2000), D(11900)])
        self.assertIn("tidak dimasukkan", x["loan_cur_close"]["note"])
        self.assertEqual(x["loan_cur_close"]["display"], "RM0.00")

    def test_kumpulan_akhir_semasa_diberi(self):
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_cur_close=600))
        # pinjaman 2000: semasa 600, bukan semasa 1400; liabiliti semasa 400 + 600 = 1000; aset 9800 + 4500 = 14300 = 1000 + 1400 + 11900
        self.assertEqual(nilai(r, "loan_nc_close", "cl_close", "ncl_close", "assets_close", "balance_close"), [D(1400), D(1000), D(1400), D(14300), D(0)])
        self.assertIsNone(rows(r)["loan_cur_close"]["note"])

    def test_jumlah_kumpulan_sama_dengan_jumlah_besar(self):
        kes = [TEMPOH, dict(TEMPOH, loan_cur_close=700), dict(TEMPOH, loan_received=1000, loan_cur_close=3000),
               dict(TEMPOH, loan_repaid=500, loan_cur_close=1500, equity_added=200, drawings=50),
               dict(TEMPOH, revenue=1000, cost_of_goods=900, operating_cost=3000, cash_open=-200, equity_open=3300, loan_cur_close=100)]
        for v in kes:
            x = rows(F.resolve("kunci_kira_kira", v))
            for s in ("open", "close"):
                self.assertEqual(x["ca_" + s]["value"] + x["nca_" + s]["value"], x["assets_" + s]["value"], (v, s))
                self.assertEqual(x["cl_" + s]["value"] + x["ncl_" + s]["value"], x["liab_" + s]["value"], (v, s))
            self.assertEqual(x["cl_close"]["value"] + x["ncl_close"]["value"] + x["eq_close"]["value"], x["assets_close"]["value"], v)
            self.assertEqual(x["balance_close"]["value"], D(0), v)

    def test_label_daripada_spesifikasi_dan_dipaparkan(self):
        teks = R.render("kunci_kira_kira", dict(TEMPOH, loan_cur_close=600))
        for label in ("Jumlah aset semasa awal", "Jumlah aset bukan semasa awal", "Jumlah liabiliti semasa awal", "Jumlah liabiliti bukan semasa awal",
                      "Jumlah ekuiti awal", "Jumlah aset semasa akhir", "Jumlah aset bukan semasa akhir", "Jumlah liabiliti semasa akhir",
                      "Jumlah liabiliti bukan semasa akhir", "Jumlah ekuiti akhir", "Jumlah pinjaman awal"):
            self.assertIn("| %s | " % label, teks)
        self.assertIn("| Jumlah aset semasa akhir | RM9,800.00 |", teks)
        self.assertIn("| Jumlah liabiliti bukan semasa akhir | RM1,400.00 |", teks)
        self.assertNotIn(chr(0x2013), teks)
        self.assertNotIn(chr(0x2014), teks)


class TestPecahanPinjaman(unittest.TestCase):
    def test_awal_tidak_seimbang_jika_pecahan_salah_jumlah(self):
        for key, val in (("loan_open_cur", 501), ("loan_open_nc", 1499 - 1)):
            r = F.resolve("kunci_kira_kira", dict(TEMPOH, **{key: val}))
            self.assertEqual((r["ok"], r["code"]), (False, "impossible"), key)
            self.assertIn("tidak seimbang", r["message"])
        # menukar pecahan tanpa mengubah jumlah kekal seimbang
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_open_cur=1200, loan_open_nc=800))
        self.assertEqual(nilai(r, "loan_open", "balance_open", "cl_open", "ncl_open"), [D(2000), D(0), D(1500), D(800)])

    def test_jumlah_pinjaman_dan_loan_closing_tidak_berubah(self):
        v = dict(TEMPOH, loan_received=1000, loan_repaid=300, loan_cur_close=900)
        r = F.resolve("kunci_kira_kira", v)
        # 2000 + 1000 - 300 = 2700, sama dengan calc.loan_closing; semasa 900, bukan semasa 1800
        self.assertEqual(nilai(r, "loan_close", "loan_nc_close", "balance_close"), [calc.loan_closing(2000, 1000, 300)["value"], D(1800), D(0)])

    def test_semasa_sama_dengan_pinjaman_akhir(self):
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_cur_close=2000))
        self.assertEqual(nilai(r, "loan_nc_close", "ncl_close", "balance_close"), [D(0), D(0), D(0)])

    def test_semasa_melebihi_pinjaman_akhir_gagal_dengan_mesej(self):
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_cur_close=2001))
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "current_loans"))
        self.assertIn("bahagian semasa pinjaman (RM2,001.00) melebihi jumlah pinjaman (RM2,000.00)", r["message"])
        self.assertNotIn("sections", r)
        teks = R.render("kunci_kira_kira", dict(TEMPOH, loan_cur_close=2001))
        self.assertTrue(teks.startswith("Tidak dapat mengira kunci kira-kira berpaut: bahagian semasa pinjaman"), teks)
        self.assertNotIn("Traceback", teks)
        # bayaran balik mengecilkan pinjaman akhir: 2000 - 800 = 1200 sehingga 1300 melebihinya
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_repaid=800, loan_cur_close=1300))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertIn("(RM1,300.00) melebihi jumlah pinjaman (RM1,200.00)", r["message"])
        self.assertTrue(F.resolve("kunci_kira_kira", dict(TEMPOH, loan_repaid=800, loan_cur_close=1200))["ok"])

    def test_semasa_akhir_tidak_sah(self):
        for bad in ("abc", -1):
            r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_cur_close=bad))
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "invalid", "loan_cur_close"), bad)

    def test_pecahan_awal_wajib_ditanya_satu_demi_satu(self):
        for k in ("loan_open_cur", "loan_open_nc"):
            r = F.resolve("kunci_kira_kira", {a: b for a, b in TEMPOH.items() if a != k})
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", k))
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, loan_open=2000))
        self.assertTrue(r["ok"])  # kunci lama diabaikan, jumlah pinjaman dikira daripada dua bahagian
        self.assertEqual(nilai(r, "loan_open"), [D(2000)])


class TestUntungSebelumCukai(unittest.TestCase):
    PENYATA = {"revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100}

    def test_baris_nyata_dan_lalai_sifar(self):
        r = F.resolve("penyata_untung_rugi_berpaut", self.PENYATA)
        x = rows(r)
        # 10000 - 4000 - 2000 - 500 - 100 = 3400
        self.assertEqual((x["profit_before_tax"]["value"], x["net_profit"]["value"], x["other_income"]["value"]), (D(3400), D(3400), D(0)))
        self.assertIn("tidak dimasukkan", x["other_income"]["note"])
        self.assertIn("Untung sebelum cukai", x["profit_before_tax"]["label"])
        keys = [row["key"] for row in r["sections"][1]["rows"]]
        self.assertEqual(keys, ["gross_profit", "profit_before_tax", "net_profit"])  # untung sebelum cukai sebelum untung bersih

    def test_pendapatan_lain_dan_cukai(self):
        x = rows(F.resolve("penyata_untung_rugi_berpaut", dict(self.PENYATA, other_income=300, tax=200)))
        # sebelum cukai 3400 + 300 = 3700; bersih 3700 - 200 = 3500; untung kasar tidak berubah (6000)
        self.assertEqual((x["profit_before_tax"]["value"], x["net_profit"]["value"], x["gross_profit"]["value"]), (D(3700), D(3500), D(6000)))
        self.assertIsNone(x["other_income"]["note"])

    def test_rugi_sebelum_cukai(self):
        x = rows(F.resolve("penyata_untung_rugi_berpaut", {"revenue": 1000, "cost_of_goods": 900, "operating_cost": 3000, "depreciation": 0,
                                                            "interest": 0, "other_income": 100}))
        self.assertEqual((x["profit_before_tax"]["value"], x["net_profit"]["value"]), (D(-2800), D(-2800)))  # 1000 - 900 - 3000 + 100

    def test_pendapatan_lain_tidak_sah(self):
        r = F.resolve("penyata_untung_rugi_berpaut", dict(self.PENYATA, other_income=-5))
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "invalid", "other_income"))

    def test_aliran_tunai_dan_kunci_kira_kira_konsisten(self):
        v = dict(TEMPOH, other_income=300, tax=200)
        cf, bs = rows(F.resolve("aliran_tunai", v)), rows(F.resolve("kunci_kira_kira", v))
        # untung bersih 3500; operasi 3500 + 500 - 100 = 3900; tunai 5000 + 3900 - 1000 = 7900; ekuiti 8500 + 3500 = 12000
        self.assertEqual((cf["net_profit"]["value"], cf["operating_cf"]["value"], cf["closing_cash"]["value"]), (D(3500), D(3900), D(7900)))
        self.assertEqual((bs["net_profit"]["value"], bs["equity_close"]["value"], bs["closing_cash"]["value"]), (D(3500), D(12000), D(7900)))
        # aset 7900 + 2000 + 4500 = 14400 = liabiliti 400 + 2000 + ekuiti 12000
        self.assertEqual((bs["assets_close"]["value"], bs["le_close"]["value"], bs["balance_close"]["value"]), (D(14400), D(14400), D(0)))
        self.assertEqual(bs["ca_close"]["value"] + bs["nca_close"]["value"], D(14400))

    def test_pendapatan_lain_sifar_tidak_mengubah_angka_lama(self):
        a = rows(F.resolve("kunci_kira_kira", TEMPOH))
        b = rows(F.resolve("kunci_kira_kira", dict(TEMPOH, other_income=0)))
        for k in ("net_profit", "closing_cash", "equity_close", "assets_close", "le_close"):
            self.assertEqual(a[k]["value"], b[k]["value"], k)

    def test_penyata_ringkas_tidak_berubah(self):
        keys = [f["key"] for sec in F.TOPICS["income_statement"]["sections"] for f in sec["fields"]]
        self.assertEqual(keys, ["revenue", "cost_of_goods", "operating_cost", "gross_profit", "net_profit", "total_cost", "gross_margin", "net_margin"])
        x = rows(F.resolve("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 5000}))
        self.assertEqual((x["gross_profit"]["value"], x["net_profit"]["value"]), (D(4000), D(-1000)))
        self.assertNotIn("Untung sebelum cukai", R.render("income_statement", {"revenue": 10000, "cost_of_goods": 6000, "operating_cost": 5000}))

    def test_render_untung_sebelum_cukai(self):
        teks = R.render("penyata_untung_rugi_berpaut", dict(self.PENYATA, other_income=300))
        self.assertIn("| Pendapatan lain | RM300.00 |", teks)
        self.assertIn("| Untung sebelum cukai (selepas susut nilai dan faedah, sebelum cukai berkait SST) | %s |" % calc.profit_before_tax(10000, 4000, 2000, 500, 100, 300)["display"], teks)
        self.assertIn("Untung sebelum cukai: ", teks)  # istilah dan takrif


class TestRamalanPecahanPinjaman(unittest.TestCase):
    def test_lalai_semasa_sifar_tiga_tempoh_seimbang(self):
        r = F.resolve("ramalan", RAMALAN)
        self.assertTrue(r["ok"], r)
        t = table(r)
        self.assertEqual(t["balance_close"]["values"], [D(0)] * 3)
        self.assertEqual(t["liab_close"]["values"], [D(2440), D(2484), D("2532.4")])  # angka lama tidak berubah
        self.assertIn("tidak dimasukkan", rows(r)["loan_cur_close"]["note"])

    def test_semasa_diberi_berbilang_tempoh_seimbang(self):
        # pinjaman diterima 500 setiap tempoh: 2000 jadi 2500, 3000, 3500; semasa 1000 setiap tempoh kurang daripada pinjaman
        v = dict(RAMALAN, loan_received=500, loan_cur_close=1000, other_income=250, tax=50)
        t = table(F.resolve("ramalan", v))
        self.assertEqual(t["balance_close"]["values"], [D(0)] * 3)
        # tempoh 1: pemiutang 440 + pinjaman 2500 = 2940
        self.assertEqual(t["liab_close"]["values"][0], D(2940))
        # untung bersih tempoh 1: 4000 + 250 - 50 = 4200
        self.assertEqual(t["net_profit"]["values"][0], D(4200))
        for j in range(3):
            self.assertEqual(t["assets_close"]["values"][j], t["liab_close"]["values"][j] + t["equity_close"]["values"][j], j)

    def test_pecahan_awal_tempoh_pertama_dan_pembawaan(self):
        # bahagian semasa awal berbeza (1200 dan 800) dengan jumlah sama kekal memberi hasil seimbang yang sama
        a = table(F.resolve("ramalan", RAMALAN))
        b = table(F.resolve("ramalan", dict(RAMALAN, loan_open_cur=1200, loan_open_nc=800)))
        self.assertEqual(a, b)
        r = F.resolve("ramalan", dict(RAMALAN, loan_open_cur=1200, loan_open_nc=900))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertTrue(r["message"].startswith("kunci kira-kira awal tidak seimbang"), r["message"])

    def test_semasa_melebihi_pinjaman_pada_tempoh_tertentu(self):
        self.assertTrue(F.resolve("ramalan", dict(RAMALAN, loan_cur_close=2000))["ok"])
        r = F.resolve("ramalan", dict(RAMALAN, loan_cur_close=2001))
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "current_loans"))
        self.assertTrue(r["message"].startswith("tempoh 1: bahagian semasa pinjaman (RM2,001.00) melebihi jumlah pinjaman (RM2,000.00)"), r["message"])
        # bayaran balik 400 setiap tempoh: pinjaman 1600, 1200, 800; semasa 1500 sah pada tempoh 1 tetapi melebihi 1200 pada tempoh 2
        r = F.resolve("ramalan", dict(RAMALAN, loan_repaid=400, loan_cur_close=1500))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertTrue(r["message"].startswith("tempoh 2: bahagian semasa pinjaman (RM1,500.00) melebihi jumlah pinjaman (RM1,200.00)"), r["message"])

    def test_had_dua_belas_tempoh_kekal(self):
        t = table(F.resolve("ramalan", dict(RAMALAN, periods=12, loan_cur_close=300)))
        self.assertEqual(t["balance_close"]["values"], [D(0)] * 12)
        r = F.resolve("ramalan", dict(RAMALAN, periods=13))
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "periods"))

    def test_pendapatan_lain_masuk_ramalan(self):
        t = table(F.resolve("ramalan", dict(RAMALAN, periods=1, other_income=300)))
        self.assertEqual(t["net_profit"]["values"], [D(4300)])  # 4000 + 300
        self.assertEqual(table(F.resolve("ramalan", dict(RAMALAN, periods=1)))["net_profit"]["values"], [D(4000)])

    def test_input_lama_loan_open_tidak_lagi_wujud(self):
        r = F.resolve("ramalan", {k: v for k, v in RAMALAN.items() if k != "loan_open_nc"})
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", "loan_open_nc"))


class TestSpesifikasiAsas(unittest.TestCase):
    def test_spesifikasi_sah_dan_kunci_dikongsi(self):
        self.assertTrue(F.validate_spec(F.TOPICS))
        t = copy.deepcopy(F.TOPICS)
        # lalai loan_cur_close mesti sama dalam kunci kira-kira dan ramalan
        for f in t["ramalan"]["sections"][0]["fields"]:
            if f["key"] == "loan_cur_close":
                f["default"] = "1"
        with self.assertRaisesRegex(F.SpecError, "dikongsi"):
            F.validate_spec(t)

    def test_label_baharu_tiada_sengkang(self):
        from app import style
        for tk in ("penyata_untung_rugi_berpaut", "kunci_kira_kira", "ramalan"):
            for sec in F.TOPICS[tk]["sections"]:
                for f in sec["fields"]:
                    self.assertFalse(style.has_dash(f.get("label") or ""), f["key"])
        for k in ("profit_before_tax", "profit_after_tax", "loan_total", "loan_noncurrent_portion", "total_current_assets",
                  "total_noncurrent_assets", "total_current_liabilities", "total_noncurrent_liabilities", "total_equity"):
            term, definition = calc.describe(k)
            self.assertFalse(style.has_dash(term + definition), k)


if __name__ == "__main__":
    unittest.main()
