"""Penyata berpaut dan ramalan: nilai jangkaan dikira TANGAN (lihat komen setiap kes), bukan daripada output fungsi."""
import copy, unittest
from decimal import Decimal as D
from app import calc, format_spec as F, limits as L, render_chat as R

# Kunci kira-kira awal seimbang: aset 5000 + 1800 + 4000 = 10800; liabiliti 300 + (500 + 1500) = 2300; ekuiti 8500 (2300 + 8500 = 10800).
AWAL = {"cash_open": 5000, "oca_open": 1800, "fa_open": 4000, "payables_open": 300, "loan_open_cur": 500, "loan_open_nc": 1500, "equity_open": 8500}
TEMPOH = dict(AWAL, revenue=10000, cost_of_goods=4000, operating_cost=2000, depreciation=500, interest=100,
              oca_close=2000, payables_close=400, capex=1000)
# Andaian ramalan: hasil asas 10000 naik 10% setiap tempoh, kos barang dijual 40% hasil, aset semasa lain 20% hasil, pemiutang 10% kos barang dijual.
RAMALAN = dict(AWAL, periods=3, base_revenue=10000, growth_pct=10, cogs_pct=40, oca_pct=20, payables_pct=10,
               operating_cost=2000, depreciation=500, interest=100, capex=1000)


def rows(r):
    return {x["key"]: x for s in r["sections"] for x in s["rows"]}


def table(r):
    return {p["key"]: p for p in rows(r)["jadual"]["value"]}


class TestCalcBerpaut(unittest.TestCase):
    def test_nilai_tangan(self):
        # 10000 - 4000 - 2000 - 500 - 100 - 200 = 3200
        self.assertEqual(calc.net_profit(10000, 4000, 2000, 500, 100, 200)["value"], D(3200))
        # (2000 - 1800) - (400 - 300) = 100
        self.assertEqual(calc.working_capital_change(1800, 2000, 300, 400)["value"], D(100))
        self.assertEqual(calc.operating_cash_flow(3400, 500, 100)["value"], D(3800))  # 3400 + 500 - 100
        self.assertEqual(calc.investing_cash_flow(1000)["display"], "-RM1,000.00")
        self.assertEqual(calc.financing_cash_flow(1000, 300, 500, 200)["value"], D(1000))  # 1000 - 300 + 500 - 200
        self.assertEqual(calc.cash_change(3800, -1000, 0)["value"], D(2800))
        self.assertEqual(calc.closing_cash(5000, 2800)["value"], D(7800))
        self.assertEqual(calc.fixed_assets_closing(4000, 1000, 500)["value"], D(4500))
        self.assertEqual(calc.loan_closing(2000, 1000, 300)["value"], D(2700))
        self.assertEqual(calc.equity_closing(8500, 3400, 500, 200)["value"], D(12200))
        self.assertEqual(calc.project_value(10000, 10)["value"], D(11000))
        self.assertEqual(calc.project_value(10000, -25)["value"], D(7500))
        self.assertEqual(calc.percent_of(11000, 40)["value"], D(4400))

    def test_tanda_munasabah(self):
        self.assertEqual(calc.net_profit(100, 80, 50, 0, 0, 0)["value"], D(-30))
        self.assertEqual(calc.working_capital_change(500, 100, 0, 0)["value"], D(-400))
        self.assertEqual(calc.closing_cash(100, -250)["display"], "-RM150.00")
        self.assertEqual(calc.net_profit(-1, 0, 0, 0, 0, 0)["code"], "invalid")  # hasil tidak boleh negatif
        self.assertEqual(calc.investing_cash_flow(-1)["code"], "invalid")  # belanja modal tidak boleh negatif
        self.assertEqual(calc.working_capital_change(1, 1, 1, None)["code"], "missing")

    def test_mustahil(self):
        self.assertEqual(calc.fixed_assets_closing(100, 0, 101)["code"], "impossible")
        self.assertEqual(calc.loan_closing(100, 0, 101)["code"], "impossible")
        self.assertEqual(calc.project_value(100, -100)["code"], "impossible")

    def test_semakan_imbangan(self):
        self.assertEqual(calc.balance_check(10800, 2300, 8500)["value"], D(0))
        bad = calc.balance_check(10800, 2300, 8600)  # 10800 - 2300 - 8600 = -100
        self.assertEqual((bad["ok"], bad["code"]), (False, "impossible"))
        self.assertIn("tidak seimbang", bad["message"])
        self.assertIn("-RM100.00", bad["message"])
        self.assertEqual(calc.balance_check("0.01", 0, 0)["ok"], False)  # tiada toleransi
        self.assertEqual(calc.balance_check("0.10", "0.05", "0.05")["ok"], True)  # Decimal tepat

    def test_nilai_amat_besar(self):
        big = "9" * 30
        for r in (calc.net_profit(big, 0, 0, 0, 0, 0), calc.balance_check(big, 0, 0), calc.project_value(big, 10), calc.percent_of(big, 10)):
            self.assertEqual((r["ok"], r["code"]), (False, "impossible"))


class TestPenyataTunggal(unittest.TestCase):
    def test_untung_rugi_dan_cukai_pilihan(self):
        r = F.resolve("penyata_untung_rugi_berpaut", {"revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100})
        self.assertEqual(rows(r)["net_profit"]["value"], D(3400))  # 10000 - 4000 - 2000 - 500 - 100
        self.assertEqual(rows(r)["gross_profit"]["value"], D(6000))
        self.assertIn("tidak dimasukkan", rows(r)["tax"]["note"])
        self.assertIn("belum termasuk cukai dan SST", r["sections"][1]["heading"])
        r = F.resolve("penyata_untung_rugi_berpaut", {"revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100, "tax": 200})
        self.assertEqual(rows(r)["net_profit"]["value"], D(3200))
        self.assertIsNone(rows(r)["tax"]["note"])

    def test_aliran_tunai(self):
        r = F.resolve("aliran_tunai", TEMPOH)
        x = rows(r)
        # perubahan modal kerja (2000 - 1800) - (400 - 300) = 100; operasi 3400 + 500 - 100 = 3800; pelaburan -1000; pembiayaan 0
        self.assertEqual([x[k]["value"] for k in ("wc_change", "operating_cf", "investing_cf", "financing_cf", "cash_change", "closing_cash")],
                         [D(100), D(3800), D(-1000), D(0), D(2800), D(7800)])
        self.assertEqual(x["net_profit"]["value"], D(3400))

    def test_kunci_kira_kira_seimbang(self):
        x = rows(F.resolve("kunci_kira_kira", TEMPOH))
        # aset tetap 4000 + 1000 - 500 = 4500; aset 7800 + 2000 + 4500 = 14300; liabiliti 400 + 2000 = 2400; ekuiti 8500 + 3400 = 11900
        self.assertEqual([x[k]["value"] for k in ("fa_close", "assets_close", "liab_close", "equity_close", "le_close", "balance_close")],
                         [D(4500), D(14300), D(2400), D(11900), D(14300), D(0)])

    def test_pembiayaan_masuk_kedua_dua_penyata(self):
        v = dict(TEMPOH, loan_received=1000, loan_repaid=300, equity_added=500, drawings=200)
        x = rows(F.resolve("kunci_kira_kira", v))
        # pembiayaan 1000 - 300 + 500 - 200 = 1000; tunai 5000 + 3800 - 1000 + 1000 = 8800; pinjaman 2700; ekuiti 8500 + 3400 + 500 - 200 = 12200
        self.assertEqual((x["closing_cash"]["value"], x["loan_close"]["value"], x["equity_close"]["value"]), (D(8800), D(2700), D(12200)))
        # aset 8800 + 2000 + 4500 = 15300; liabiliti tambah ekuiti 400 + 2700 + 12200 = 15300
        self.assertEqual((x["assets_close"]["value"], x["le_close"]["value"], x["balance_close"]["value"]), (D(15300), D(15300), D(0)))

    def test_rugi_dan_overdraf_kekal_seimbang(self):
        # aset awal -200 + 1800 + 4000 = 5600; liabiliti 2300 + ekuiti 3300 = 5600
        v = dict(TEMPOH, revenue=1000, cost_of_goods=900, operating_cost=3000, cash_open=-200, equity_open=3300)
        x = rows(F.resolve("kunci_kira_kira", v))
        self.assertEqual(x["balance_close"]["value"], D(0))
        # untung bersih 1000 - 900 - 3000 - 500 - 100 = -3500; ekuiti akhir 3300 - 3500 = -200
        self.assertEqual((x["net_profit"]["value"], x["equity_close"]["value"]), (D(-3500), D(-200)))

    def test_konsisten_melalui_binaan(self):
        kes = [TEMPOH, dict(TEMPOH, capex=0, loan_received=500), dict(TEMPOH, oca_close=100, payables_close=900, drawings=300),
               dict(TEMPOH, tax=250, equity_added=1000, loan_repaid=700), dict(TEMPOH, revenue="12345.67", cost_of_goods="2345.67")]
        for v in kes:
            cf, bs = rows(F.resolve("aliran_tunai", v)), rows(F.resolve("kunci_kira_kira", v))
            self.assertEqual(bs["closing_cash"]["value"], cf["closing_cash"]["value"])
            self.assertEqual(bs["balance_close"]["value"], D(0))
            self.assertEqual(bs["assets_close"]["value"], bs["le_close"]["value"])

    def test_awal_tidak_seimbang_ditolak(self):
        for key, val in (("equity_open", 8600), ("cash_open", 5100), ("loan_open_cur", 400), ("loan_open_nc", 1400)):
            r = F.resolve("kunci_kira_kira", dict(TEMPOH, **{key: val}))
            self.assertEqual((r["ok"], r["code"]), (False, "impossible"), key)
            self.assertIn("tidak seimbang", r["message"])
            self.assertNotIn("sections", r)
        self.assertIn("Tidak dapat mengira kunci kira-kira berpaut", R.render("kunci_kira_kira", dict(TEMPOH, equity_open=8600)))

    def test_input_hilang_satu_soalan_dan_tidak_berganda(self):
        v, asked = {}, []
        needed = dict(TEMPOH)
        while True:
            r = F.resolve("kunci_kira_kira", v)
            if r["ok"]:
                break
            self.assertEqual((r["code"], r.get("field") in needed), ("missing", True), r)
            asked.append(r["field"])
            v[r["field"]] = needed[r["field"]]
        self.assertEqual(len(asked), len(set(asked)))
        self.assertEqual(set(asked), set(needed))  # setiap medan ditanya tepat sekali, termasuk revenue dan depreciation yang dikongsi
        r = F.resolve("aliran_tunai", {k: v for k, v in TEMPOH.items() if k != "revenue"})
        self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", "revenue"))

    def test_nilai_amat_besar(self):
        r = F.resolve("penyata_untung_rugi_berpaut", dict(TEMPOH, revenue="9" * 30))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        r = F.resolve("kunci_kira_kira", dict(TEMPOH, cash_open="9" * 30))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))


class TestRamalan(unittest.TestCase):
    def test_tiga_tempoh_seimbang_nilai_tangan(self):
        t = table(F.resolve("ramalan", RAMALAN))
        # Tempoh 1: hasil 11000, kos barang 4400, untung bersih 4000, modal kerja 260, operasi 4240, tunai 5000 + 3240 = 8240, aset 14940, ekuiti 12500
        # Tempoh 2: hasil 12100, untung bersih 4660, modal kerja 176, operasi 4984, tunai 12224, aset 19644, liabiliti 2484, ekuiti 17160
        # Tempoh 3: hasil 13310, untung bersih 5386, modal kerja 193.6, operasi 5692.4, tunai 16916.4, aset 25078.4, liabiliti 2532.4, ekuiti 22546
        jangka = {"revenue": [11000, 12100, 13310], "net_profit": [4000, 4660, 5386], "wc_change": [260, 176, "193.6"],
                  "operating_cf": [4240, 4984, "5692.4"], "investing_cf": [-1000] * 3, "financing_cf": [0] * 3,
                  "cash_change": [3240, 3984, "4692.4"], "closing_cash": [8240, 12224, "16916.4"],
                  "assets_close": [14940, 19644, "25078.4"], "liab_close": [2440, 2484, "2532.4"],
                  "equity_close": [12500, 17160, 22546], "balance_close": [0, 0, 0]}
        for k, vals in jangka.items():
            self.assertEqual(t[k]["values"], [D(str(x)) for x in vals], k)
        # perubahan peratus tempoh pertama ke terakhir: (13310 - 11000) / 11000 = 21%; (5386 - 4000) / 4000 = 34.65% menjadi 34.7%
        self.assertEqual((t["revenue"]["change"], t["net_profit"]["change"]), ("21.0%", "34.7%"))
        self.assertIsNone(t["balance_close"]["change"])

    def test_awal_tempoh_seterusnya_ialah_akhir_sebelumnya(self):
        # Tempoh 2 dijalankan sendiri sebagai satu tempoh daripada baki akhir tempoh 1 (tunai 8240, aset lain 2200, aset tetap 4500, pemiutang 440,
        # pinjaman 500 semasa dan 1500 bukan semasa, ekuiti 12500) dan mesti sama dengan tempoh 2 dalam ramalan.
        satu = dict(RAMALAN, periods=1, base_revenue=11000, cash_open="8240", oca_open=2200, fa_open=4500, payables_open=440, loan_open_cur=500, loan_open_nc=1500, equity_open=12500)
        a, b = table(F.resolve("ramalan", satu)), table(F.resolve("ramalan", RAMALAN))
        for k in a:
            self.assertEqual(a[k]["values"][0], b[k]["values"][1], k)

    def test_satu_tempoh_tiada_lajur_perubahan(self):
        r = F.resolve("ramalan", dict(RAMALAN, periods=1))
        self.assertEqual(len(rows(r)["jadual"]["headers"]), 2)
        self.assertIsNone(table(r)["revenue"]["change"])

    def test_had_tempoh(self):
        self.assertEqual(L.MAX_FORECAST_PERIODS, 12)
        r = F.resolve("ramalan", dict(RAMALAN, periods=12))
        self.assertEqual(table(r)["balance_close"]["values"], [D(0)] * 12)
        self.assertEqual(len(table(r)["revenue"]["values"]), 12)
        # hasil dibundar kepada sen setiap tempoh: ... 19487.171 menjadi 19487.17, 21435.887 menjadi 21435.89, 23579.479 menjadi 23579.48,
        # 25937.428 menjadi 25937.43, 28531.173 menjadi 28531.17, 31384.287 menjadi 31384.29 (tempoh 12)
        self.assertEqual(table(r)["revenue"]["values"][11], D("31384.29"))
        for n in (13, 0, "2.5"):
            r = F.resolve("ramalan", dict(RAMALAN, periods=n))
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "impossible", "periods"), n)

    def test_awal_tidak_seimbang_ditolak(self):
        r = F.resolve("ramalan", dict(RAMALAN, equity_open=8600))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertIn("tidak seimbang", r["message"])
        self.assertNotIn("sections", r)

    def test_input_hilang_satu_soalan(self):
        for k in ("growth_pct", "base_revenue", "oca_pct", "equity_open"):
            r = F.resolve("ramalan", {a: b for a, b in RAMALAN.items() if a != k})
            self.assertEqual((r["ok"], r["code"], r["field"]), (False, "missing", k))

    def test_gagal_menyebut_tempoh_dan_tidak_meneka(self):
        r = F.resolve("ramalan", dict(RAMALAN, growth_pct=-100))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertIn("tempoh 1", r["message"])
        # susut nilai 5001 melebihi aset tetap 4000 tambah belanja modal 1000
        r = F.resolve("ramalan", dict(RAMALAN, depreciation=5001))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))
        self.assertIn("tempoh 1", r["message"])
        r = F.resolve("ramalan", dict(RAMALAN, base_revenue="9" * 30))
        self.assertEqual((r["ok"], r["code"]), (False, "impossible"))

    def test_cukai_hanya_jika_pengguna_masukkan(self):
        t = table(F.resolve("ramalan", dict(RAMALAN, periods=1, tax=200)))
        self.assertEqual(t["net_profit"]["values"], [D(3800)])  # 4000 - 200
        self.assertEqual(table(F.resolve("ramalan", dict(RAMALAN, periods=1)))["net_profit"]["values"], [D(4000)])

    def test_pembiayaan_berulang_kekal_seimbang(self):
        v = dict(RAMALAN, loan_received=1000, loan_repaid=400, equity_added=100, drawings=250, tax=50)
        t = table(F.resolve("ramalan", v))
        self.assertEqual(t["balance_close"]["values"], [D(0)] * 3)
        self.assertEqual(t["financing_cf"]["values"], [D(450)] * 3)  # 1000 - 400 + 100 - 250

    def test_pertumbuhan_perpuluhan_kekal_seimbang_setiap_tempoh(self):
        for g in ("12.345", "7.777", "3.3333"):
            for n in (8, 12):
                r = F.resolve("ramalan", dict(RAMALAN, periods=n, growth_pct=g))
                self.assertTrue(r["ok"], (g, n, r))
                t = table(r)
                self.assertEqual(t["balance_close"]["values"], [D(0)] * n, (g, n))
                for j in range(n):  # periksa aset sama tepat dengan liabiliti tambah ekuiti pada setiap tempoh
                    self.assertEqual(t["assets_close"]["values"][j], t["liab_close"]["values"][j] + t["equity_close"]["values"][j], (g, n, j))
                for v in t["revenue"]["values"]:
                    self.assertEqual(v, v.quantize(D("0.01")))  # nilai terbitan dibundar kepada sen

    def test_pembundaran_sen_nilai_tangan(self):
        # Pertumbuhan 12.345%: tempoh 1 hasil 10000 x 1.12345 = 11234.50 (tepat).
        # Tempoh 2: 11234.50 x 1.12345 = 12621.399025 dibundar kepada sen = 12621.40 (bukan 12621.399025).
        # Kos barang dijual 40% = 12621.40 x 0.4 = 5048.56; aset semasa lain 20% = 2524.28; pemiutang 10% kos = 504.856 dibundar 504.86.
        t = table(F.resolve("ramalan", dict(RAMALAN, periods=2, growth_pct="12.345")))
        self.assertEqual(t["revenue"]["values"], [D("11234.50"), D("12621.40")])
        # untung bersih tempoh 2: 12621.40 - 5048.56 - 2000 - 500 - 100 = 4972.84
        self.assertEqual(t["net_profit"]["values"][1], D("4972.84"))
        # modal kerja tempoh 2: tempoh 1 aset lain 2246.90 dan pemiutang 449.38 (4493.80 x 10%); (2524.28 - 2246.90) - (504.86 - 449.38) = 221.90
        self.assertEqual(t["wc_change"]["values"][1], D("221.90"))

    def test_awal_tidak_seimbang_tanpa_awalan_tempoh(self):
        r = F.resolve("ramalan", dict(RAMALAN, equity_open=8600))
        self.assertTrue(r["message"].startswith("kunci kira-kira awal tidak seimbang"), r["message"])
        self.assertNotIn("tempoh 1", r["message"])

    def test_catatan_tunai_dan_ekuiti_negatif(self):
        # tunai awal 0, ekuiti awal 3500 (aset 0 + 1800 + 4000 = 5800 mesti sama dengan 300 + 2000 + ekuiti: ekuiti 3500)
        v = dict(RAMALAN, periods=2, cash_open=0, equity_open=3500, base_revenue=1000, growth_pct=0, operating_cost=3000)
        r = F.resolve("ramalan", v)
        self.assertEqual(table(r)["closing_cash"]["values"][0] < 0, True)
        self.assertIn("tunai negatif dalam tempoh 1, 2 (overdraf atau kekurangan)", rows(r)["jadual"]["note"])
        self.assertEqual(rows(r)["jadual"]["note_kind"], "neutral")
        self.assertIn("Catatan: tunai negatif dalam tempoh 1, 2", R.render("ramalan", v))
        self.assertIsNone(rows(F.resolve("ramalan", RAMALAN))["jadual"]["note"])
        self.assertNotIn("Catatan", R.render("ramalan", RAMALAN))

    def test_peratus_negatif_ditolak(self):
        self.assertEqual(calc.percent_of(100, -5)["code"], "invalid")

    def test_render_angka_sama_dengan_calc(self):
        teks = R.render("ramalan", RAMALAN)
        self.assertIn("## Ramalan berbilang tempoh", teks)
        self.assertIn("ramalan berasaskan andaian anda, bukan jangkaan", teks.lower())
        self.assertIn("| Hasil | RM11,000.00 | RM12,100.00 | RM13,310.00 | 21.0% |", teks)
        self.assertIn("| Tunai akhir | RM8,240.00 | RM12,224.00 | RM16,916.40 | 105.3% |", teks)
        self.assertIn(calc.project_value(12100, 10)["display"], teks)
        self.assertIn(calc.net_profit(13310, 5324, 2000, 500, 100, 0)["display"], teks)
        self.assertIn(calc.closing_cash(12224, "4692.4")["display"], teks)
        self.assertIn(calc.percent_change(11000, 13310)["display"], teks)
        self.assertIn("Tempoh 3", teks)

    def test_render_penyata_tunggal(self):
        teks = R.render("kunci_kira_kira", TEMPOH)
        self.assertIn("| Jumlah aset akhir | %s |" % calc.total_assets(7800, 2000, 4500)["display"], teks)
        self.assertIn("| Semakan imbangan akhir (beza) | RM0.00 |", teks)


class TestRujukanSpesifikasi(unittest.TestCase):
    def salin(self):
        return copy.deepcopy(F.TOPICS)

    def test_spesifikasi_sebenar_sah(self):
        self.assertTrue(F.validate_spec(F.TOPICS))

    def test_kitaran_rujukan_ditolak(self):
        t = self.salin()
        t["penyata_untung_rugi_berpaut"]["sections"][0]["fields"].append(F._ref("kitaran", "Tunai akhir", "aliran_tunai", "closing_cash"))
        with self.assertRaisesRegex(F.SpecError, "kitaran rujukan"):
            F.validate_spec(t)
        t = self.salin()  # rujukan kepada diri sendiri
        t["aliran_tunai"]["sections"][0]["fields"].append(F._ref("sendiri", "Tunai akhir", "aliran_tunai", "closing_cash"))
        with self.assertRaisesRegex(F.SpecError, "kitaran rujukan"):
            F.validate_spec(t)

    def test_rujukan_tiada_ditolak(self):
        t = self.salin()
        t["aliran_tunai"]["sections"][1]["fields"][0]["topic"] = "tiada_topik"
        with self.assertRaisesRegex(F.SpecError, "tiada_topik"):
            F.validate_spec(t)
        t = self.salin()
        t["aliran_tunai"]["sections"][1]["fields"][0]["field"] = "tiada_medan"
        with self.assertRaisesRegex(F.SpecError, "tiada_medan"):
            F.validate_spec(t)

    def test_kunci_input_dikongsi_mesti_sepadan(self):
        t = self.salin()
        t["aliran_tunai"]["sections"][0]["fields"][0]["signed"] = False  # cash_open tidak bertanda di sini tetapi bertanda dalam kunci_kira_kira
        with self.assertRaisesRegex(F.SpecError, "dikongsi"):
            F.validate_spec(t)
        t = self.salin()
        t["ramalan"]["sections"][0]["fields"][6]["unit"] = "pct"  # operating_cost ramalan berbeza unit daripada penyata
        with self.assertRaisesRegex(F.SpecError, "dikongsi"):
            F.validate_spec(t)

    def test_ramalan_mesti_beri_input_wajib(self):
        t = self.salin()
        t["ramalan"]["sections"][2]["fields"][0]["steps"].pop()  # payables_close tidak diterbitkan
        with self.assertRaisesRegex(F.SpecError, "payables_close"):
            F.validate_spec(t)
        t = self.salin()
        t["ramalan"]["sections"][2]["fields"][0]["show"].append(("kunci_kira_kira", "tiada_baris"))
        with self.assertRaises(F.SpecError):
            F.validate_spec(t)

    def test_lalai_hanya_untuk_input_pilihan(self):
        t = self.salin()
        t["penyata_untung_rugi_berpaut"]["sections"][0]["fields"][0]["default"] = "0"
        with self.assertRaisesRegex(F.SpecError, "lalai"):
            F.validate_spec(t)


if __name__ == "__main__":
    unittest.main()
