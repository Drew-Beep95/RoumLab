"""Ujian Soalan Pengiraan (app/kira.py) dan sambungannya ke saluran soalan: tiga belas topik (sembilan mudah dan empat berpaut), pengesahan input
oleh kod, soalan penjelasan, nilai mustahil, satu mesej kuota dan angka dalam jawapan sama dengan hasil `format_spec.resolve`. Ujian khusus topik
berpaut (senarai input, had soalan penjelasan, pinjaman, ramalan) ada dalam test_kira_berpaut.py. Semua model ialah model palsu (tiada rangkaian)."""
import datetime as dt, unittest
from unittest import mock
from decimal import Decimal
from app import auth, channel, cost, format_spec, kira, orchestrator, quota, render_chat, search, style
from app.db import DB
from app.error_handler import BadModelOutput
from app.kamus import baca
from app.kb import load
from app.tests.fakes import FakeHaiku

RECORDS = load(as_of="2026-10-01")
HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})  # harga ujian sahaja
SEKARANG = dt.datetime(2026, 10, 22, 4, 0, 0)


def e(nilai, petikan):
    return {"nilai": nilai, "petikan": petikan}


KUNCI_SOALAN = ("Kira kunci kira-kira: tunai awal RM5,000, aset semasa lain awal RM1,800, aset tetap bersih awal RM4,000, pemiutang awal RM300, "
                "pinjaman dalam setahun RM500, pinjaman selepas setahun RM1,500, ekuiti awal RM8,500, hasil RM10,000, kos barang dijual RM4,000, "
                "kos operasi RM2,000, susut nilai RM500, faedah RM100, aset semasa lain akhir RM2,000, pemiutang akhir RM400 dan belanja modal RM1,000")
KUNCI_EKSTRAK = {"cash_open": e(5000, "tunai awal RM5,000"), "oca_open": e(1800, "aset semasa lain awal RM1,800"),
                 "fa_open": e(4000, "aset tetap bersih awal RM4,000"), "payables_open": e(300, "pemiutang awal RM300"),
                 "loan_open_cur": e(500, "pinjaman dalam setahun RM500"), "loan_open_nc": e(1500, "pinjaman selepas setahun RM1,500"),
                 "equity_open": e(8500, "ekuiti awal RM8,500"), "revenue": e(10000, "hasil RM10,000"), "cost_of_goods": e(4000, "kos barang dijual RM4,000"),
                 "operating_cost": e(2000, "kos operasi RM2,000"), "depreciation": e(500, "susut nilai RM500"), "interest": e(100, "faedah RM100"),
                 "oca_close": e(2000, "aset semasa lain akhir RM2,000"), "payables_close": e(400, "pemiutang akhir RM400"), "capex": e(1000, "belanja modal RM1,000")}
KUNCI_NILAI = {"cash_open": 5000, "oca_open": 1800, "fa_open": 4000, "payables_open": 300, "loan_open_cur": 500, "loan_open_nc": 1500, "equity_open": 8500,
               "revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100, "oca_close": 2000,
               "payables_close": 400, "capex": 1000}
RAMALAN_SOALAN = ("Kira ramalan berbilang tempoh selama 3 tempoh: hasil terkini RM10,000, pertumbuhan hasil 10%, kos barang dijual 40% daripada hasil, "
                  "aset semasa lain akhir 20% daripada hasil, pemiutang akhir 10% daripada kos barang dijual, kos operasi RM2,000, susut nilai RM500, "
                  "faedah RM100, belanja modal RM1,000, tunai awal RM5,000, aset semasa lain awal RM1,800, aset tetap bersih awal RM4,000, "
                  "pemiutang awal RM300, pinjaman dalam setahun RM500, pinjaman selepas setahun RM1,500 dan ekuiti awal RM8,500")
RAMALAN_EKSTRAK = {"periods": e(3, "selama 3 tempoh"), "base_revenue": e(10000, "hasil terkini RM10,000"), "growth_pct": e(10, "pertumbuhan hasil 10%"),
                   "cogs_pct": e(40, "kos barang dijual 40% daripada hasil"), "oca_pct": e(20, "aset semasa lain akhir 20% daripada hasil"),
                   "payables_pct": e(10, "pemiutang akhir 10% daripada kos barang dijual"), "operating_cost": e(2000, "kos operasi RM2,000"),
                   "depreciation": e(500, "susut nilai RM500"), "interest": e(100, "faedah RM100"), "capex": e(1000, "belanja modal RM1,000"),
                   "cash_open": e(5000, "tunai awal RM5,000"), "oca_open": e(1800, "aset semasa lain awal RM1,800"),
                   "fa_open": e(4000, "aset tetap bersih awal RM4,000"), "payables_open": e(300, "pemiutang awal RM300"),
                   "loan_open_cur": e(500, "pinjaman dalam setahun RM500"), "loan_open_nc": e(1500, "pinjaman selepas setahun RM1,500"),
                   "equity_open": e(8500, "ekuiti awal RM8,500")}
RAMALAN_NILAI = {"periods": 3, "base_revenue": 10000, "growth_pct": 10, "cogs_pct": 40, "oca_pct": 20, "payables_pct": 10, "operating_cost": 2000,
                 "depreciation": 500, "interest": 100, "capex": 1000, "cash_open": 5000, "oca_open": 1800, "fa_open": 4000, "payables_open": 300,
                 "loan_open_cur": 500, "loan_open_nc": 1500, "equity_open": 8500}

# Setiap topik: soalan lengkap + balasan Haiku palsu + nilai yang dijangka masuk ke resolve; soalan yang kurang satu input wajib + soalan
# penjelasan tepat; soalan dengan nilai mustahil + serpihan mesej manusiawi.
KES = {
    "margin": dict(
        lengkap=("Kira margin kasar saya: hasil jualan RM10,000 dan kos berubah RM6,000",
                 {"revenue": e(10000, "hasil jualan RM10,000"), "variable_cost": e(6000, "kos berubah RM6,000")},
                 {"revenue": 10000, "variable_cost": 6000}),
        tiada=("Kira margin kasar hasil jualan RM10,000", {"revenue": e(10000, "hasil jualan RM10,000")}, "Berapakah kos berubah dalam ringgit?"),
        mustahil=("Kira margin kasar hasil jualan RM0 dan kos berubah RM500",
                  {"revenue": e(0, "hasil jualan RM0"), "variable_cost": e(500, "kos berubah RM500")}, "Tidak dapat mengira margin kasar")),
    "breakeven": dict(
        lengkap=("Kira breakeven unit: kos tetap sebulan RM3,000, harga jual seunit RM10, kos seunit RM4, modal permulaan RM12,000 dan untung bersih sebulan RM1,500",
                 {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "unit_price": e(10, "harga jual seunit RM10"), "unit_cost": e(4, "kos seunit RM4"),
                  "startup_capital": e(12000, "modal permulaan RM12,000"), "monthly_net_profit": e(1500, "untung bersih sebulan RM1,500")},
                 {"fixed_cost": 3000, "unit_price": 10, "unit_cost": 4, "startup_capital": 12000, "monthly_net_profit": 1500}),
        tiada=("Kira breakeven unit, kos tetap sebulan RM3,000 dan harga jual seunit RM10",
               {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "unit_price": e(10, "harga jual seunit RM10")}, "Berapakah kos seunit dalam ringgit?"),
        mustahil=("Kira breakeven unit, kos tetap sebulan RM3,000, harga jual seunit RM5, kos seunit RM8",
                  {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "unit_price": e(5, "harga jual seunit RM5"), "unit_cost": e(8, "kos seunit RM8")},
                  "Tidak dapat mengira titik pulang modal")),
    "cost_breakdown": dict(
        lengkap=("Tolong kira pecahan kos: sewa RM2,000, gaji RM3,000, bahan RM1,000, jumlah kos RM6,000",
                 {"total_cost": e(6000, "jumlah kos RM6,000"),
                  "parts": [{"nama": "sewa", "nilai": 2000}, {"nama": "gaji", "nilai": 3000}, {"nama": "bahan", "nilai": 1000}]},
                 {"total_cost": 6000, "parts": [("sewa", 2000), ("gaji", 3000), ("bahan", 1000)]}),
        tiada=("Kira pecahan kos: sewa RM2,000 dan gaji RM3,000",
               {"parts": [{"nama": "sewa", "nilai": 2000}, {"nama": "gaji", "nilai": 3000}]}, "Berapakah jumlah kos dalam ringgit?"),
        mustahil=("Kira pecahan kos: sewa RM100, jumlah kos RM0",
                  {"total_cost": e(0, "jumlah kos RM0"), "parts": [{"nama": "sewa", "nilai": 100}]}, "Tidak dapat mengira pecahan kos")),
    "comparison": dict(
        lengkap=("Kira perubahan peratus: jualan lama RM8,000 dan jualan baru RM10,000",
                 {"a": e(8000, "jualan lama RM8,000"), "b": e(10000, "jualan baru RM10,000")}, {"a": 8000, "b": 10000, "unit": "rm"}),
        tiada=("Kira perubahan peratus, nilai pertama RM8,000", {"a": e(8000, "nilai pertama RM8,000")}, "Berapakah nilai kedua?"),
        mustahil=("Kira perubahan peratus: jualan lama RM1000000000000000000000000000000 dan jualan baru RM5",
                  {"a": e(10 ** 30, "jualan lama RM1000000000000000000000000000000"), "b": e(5, "jualan baru RM5")}, "Tidak dapat mengira perbandingan dua nilai")),
    "contribution": dict(
        lengkap=("Kira margin sumbangan: harga jual seunit RM12 dan kos berubah seunit RM7",
                 {"price": e(12, "harga jual seunit RM12"), "variable_cost_unit": e(7, "kos berubah seunit RM7")}, {"price": 12, "variable_cost_unit": 7}),
        tiada=("Kira margin sumbangan, harga jual seunit RM12", {"price": e(12, "harga jual seunit RM12")}, "Berapakah kos berubah seunit dalam ringgit?"),
        mustahil=("Kira margin sumbangan: harga jual seunit RM1000000000000000000000000000000 dan kos berubah seunit RM7",
                  {"price": e(10 ** 30, "harga jual seunit RM1000000000000000000000000000000"), "variable_cost_unit": e(7, "kos berubah seunit RM7")},
                  "Tidak dapat mengira margin sumbangan")),
    "breakeven_rm": dict(
        lengkap=("Kira breakeven ringgit: kos tetap sebulan RM3,000, harga jual seunit RM10, kos berubah seunit RM4 dan jualan sebenar sebulan RM9,000",
                 {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "price": e(10, "harga jual seunit RM10"),
                  "variable_cost_unit": e(4, "kos berubah seunit RM4"), "actual_sales": e(9000, "jualan sebenar sebulan RM9,000")},
                 {"fixed_cost": 3000, "price": 10, "variable_cost_unit": 4, "actual_sales": 9000}),
        tiada=("Kira breakeven ringgit, kos tetap sebulan RM3,000 dan harga jual seunit RM10",
               {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "price": e(10, "harga jual seunit RM10")}, "Berapakah kos berubah seunit dalam ringgit?"),
        mustahil=("Kira breakeven ringgit, kos tetap sebulan RM3,000, harga jual seunit RM5, kos berubah seunit RM8",
                  {"fixed_cost": e(3000, "kos tetap sebulan RM3,000"), "price": e(5, "harga jual seunit RM5"),
                   "variable_cost_unit": e(8, "kos berubah seunit RM8")}, "Tidak dapat mengira titik pulang modal dalam ringgit")),
    "pricing": dict(
        lengkap=("Kira markup: kos seunit RM10, harga jual seunit RM15 dan margin sasaran 40%",
                 {"cost": e(10, "kos seunit RM10"), "price": e(15, "harga jual seunit RM15"), "margin_pct": e(40, "margin sasaran 40%")},
                 {"cost": 10, "price": 15, "margin_pct": 40}),
        tiada=("Kira markup untuk harga jual seunit RM15", {"price": e(15, "harga jual seunit RM15")}, "Berapakah kos seunit dalam ringgit?"),
        mustahil=("Kira markup: kos seunit RM1000000000000000000000000000000 dan harga jual seunit RM15",
                  {"cost": e(10 ** 30, "kos seunit RM1000000000000000000000000000000"), "price": e(15, "harga jual seunit RM15")},
                  "Tidak dapat mengira harga, markup dan margin")),
    "cogs": dict(
        lengkap=("Kira kos barang dijual: stok awal RM2,000, belian dalam tempoh RM5,000 dan stok akhir RM1,500",
                 {"opening_stock": e(2000, "stok awal RM2,000"), "purchases": e(5000, "belian dalam tempoh RM5,000"),
                  "closing_stock": e(1500, "stok akhir RM1,500")}, {"opening_stock": 2000, "purchases": 5000, "closing_stock": 1500}),
        tiada=("Kira kos barang dijual: stok awal RM2,000 dan belian dalam tempoh RM5,000",
               {"opening_stock": e(2000, "stok awal RM2,000"), "purchases": e(5000, "belian dalam tempoh RM5,000")}, "Berapakah stok akhir dalam ringgit?"),
        mustahil=("Kira kos barang dijual: stok awal RM100, belian dalam tempoh RM100 dan stok akhir RM500",
                  {"opening_stock": e(100, "stok awal RM100"), "purchases": e(100, "belian dalam tempoh RM100"),
                   "closing_stock": e(500, "stok akhir RM500")}, "Tidak dapat mengira kos barang dijual")),
    "income_statement": dict(
        lengkap=("Kira penyata untung rugi: hasil RM50,000, kos barang dijual RM30,000 dan kos operasi RM8,000",
                 {"revenue": e(50000, "hasil RM50,000"), "cost_of_goods": e(30000, "kos barang dijual RM30,000"),
                  "operating_cost": e(8000, "kos operasi RM8,000")}, {"revenue": 50000, "cost_of_goods": 30000, "operating_cost": 8000}),
        tiada=("Kira penyata untung rugi: hasil RM50,000 dan kos barang dijual RM30,000",
               {"revenue": e(50000, "hasil RM50,000"), "cost_of_goods": e(30000, "kos barang dijual RM30,000")}, "Berapakah kos operasi dalam ringgit?"),
        mustahil=("Kira penyata untung rugi: hasil RM1000000000000000000000000000000, kos barang dijual RM30 dan kos operasi RM8",
                  {"revenue": e(10 ** 30, "hasil RM1000000000000000000000000000000"), "cost_of_goods": e(30, "kos barang dijual RM30"),
                   "operating_cost": e(8, "kos operasi RM8")}, "Tidak dapat mengira penyata untung rugi ringkas")),
    "penyata_untung_rugi_berpaut": dict(
        lengkap=("Kira penyata berpaut: hasil RM50,000, kos barang dijual RM30,000, kos operasi RM8,000, susut nilai RM1,000, faedah RM500 dan pendapatan lain RM200",
                 {"revenue": e(50000, "hasil RM50,000"), "cost_of_goods": e(30000, "kos barang dijual RM30,000"), "operating_cost": e(8000, "kos operasi RM8,000"),
                  "depreciation": e(1000, "susut nilai RM1,000"), "interest": e(500, "faedah RM500"), "other_income": e(200, "pendapatan lain RM200")},
                 {"revenue": 50000, "cost_of_goods": 30000, "operating_cost": 8000, "depreciation": 1000, "interest": 500, "other_income": 200}),
        tiada=("Kira penyata berpaut: hasil RM50,000 dan kos barang dijual RM30,000",
               {"revenue": e(50000, "hasil RM50,000"), "cost_of_goods": e(30000, "kos barang dijual RM30,000")},
               "Untuk mengira penyata untung rugi berpaut, sila beri semua nilai berikut dalam satu mesej:\n"
               "\u2022 Kos operasi, dalam ringgit\n\u2022 Susut nilai, dalam ringgit\n\u2022 Faedah, dalam ringgit\n"
               "Input pilihan yang tidak anda beri dikira sifar dan akan dinyatakan dalam hasil.\nBolehkah anda beri semuanya?"),
        mustahil=("Kira penyata berpaut: hasil RM1000000000000000000000000000000, kos barang dijual RM30, kos operasi RM8, susut nilai RM1 dan faedah RM1",
                  {"revenue": e(10 ** 30, "hasil RM1000000000000000000000000000000"), "cost_of_goods": e(30, "kos barang dijual RM30"),
                   "operating_cost": e(8, "kos operasi RM8"), "depreciation": e(1, "susut nilai RM1"), "interest": e(1, "faedah RM1")},
                  "Tidak dapat mengira penyata untung rugi berpaut")),
    "aliran_tunai": dict(
        lengkap=("Kira aliran tunai: hasil RM10,000, kos barang dijual RM4,000, kos operasi RM2,000, susut nilai RM500, faedah RM100, tunai awal RM5,000, "
                 "aset semasa lain awal RM1,800, aset semasa lain akhir RM2,000, pemiutang awal RM300, pemiutang akhir RM400 dan belanja modal RM1,000",
                 {"revenue": e(10000, "hasil RM10,000"), "cost_of_goods": e(4000, "kos barang dijual RM4,000"), "operating_cost": e(2000, "kos operasi RM2,000"),
                  "depreciation": e(500, "susut nilai RM500"), "interest": e(100, "faedah RM100"), "cash_open": e(5000, "tunai awal RM5,000"),
                  "oca_open": e(1800, "aset semasa lain awal RM1,800"), "oca_close": e(2000, "aset semasa lain akhir RM2,000"),
                  "payables_open": e(300, "pemiutang awal RM300"), "payables_close": e(400, "pemiutang akhir RM400"), "capex": e(1000, "belanja modal RM1,000")},
                 {"revenue": 10000, "cost_of_goods": 4000, "operating_cost": 2000, "depreciation": 500, "interest": 100, "cash_open": 5000, "oca_open": 1800,
                  "oca_close": 2000, "payables_open": 300, "payables_close": 400, "capex": 1000}),
        tiada=("Kira aliran tunai: hasil RM10,000 dan tunai awal RM5,000",
               {"revenue": e(10000, "hasil RM10,000"), "cash_open": e(5000, "tunai awal RM5,000")},
               "Untuk mengira aliran tunai (kaedah tidak langsung), sila beri semua nilai berikut dalam satu mesej:\n"
               "\u2022 Kos barang dijual, dalam ringgit\n\u2022 Kos operasi, dalam ringgit\n\u2022 Susut nilai, dalam ringgit\n\u2022 Faedah, dalam ringgit\n"
               "\u2022 Aset semasa lain awal (penghutang dan stok), dalam ringgit\n\u2022 Aset semasa lain akhir, dalam ringgit\n"
               "\u2022 Pemiutang awal, dalam ringgit\n\u2022 Pemiutang akhir, dalam ringgit\n\u2022 Belanja modal, dalam ringgit\n"
               "Input pilihan yang tidak anda beri dikira sifar dan akan dinyatakan dalam hasil.\nBolehkah anda beri semuanya?"),
        mustahil=("Kira aliran tunai: hasil RM10,000, kos barang dijual RM4,000, kos operasi RM2,000, susut nilai RM500, faedah RM100, tunai awal RM5,000, "
                  "aset semasa lain awal RM1,800, aset semasa lain akhir RM2,000, pemiutang awal RM300, pemiutang akhir RM400 dan belanja modal RM1000000000000000000000000000000",
                  {"revenue": e(10000, "hasil RM10,000"), "cost_of_goods": e(4000, "kos barang dijual RM4,000"), "operating_cost": e(2000, "kos operasi RM2,000"),
                   "depreciation": e(500, "susut nilai RM500"), "interest": e(100, "faedah RM100"), "cash_open": e(5000, "tunai awal RM5,000"),
                   "oca_open": e(1800, "aset semasa lain awal RM1,800"), "oca_close": e(2000, "aset semasa lain akhir RM2,000"),
                   "payables_open": e(300, "pemiutang awal RM300"), "payables_close": e(400, "pemiutang akhir RM400"),
                   "capex": e(10 ** 30, "belanja modal RM1000000000000000000000000000000")}, "Tidak dapat mengira aliran tunai")),
    "kunci_kira_kira": dict(
        lengkap=(KUNCI_SOALAN, KUNCI_EKSTRAK, KUNCI_NILAI),
        tiada=("Kira kunci kira-kira: tunai awal RM5,000 dan pinjaman RM2,000",
               {"cash_open": e(5000, "tunai awal RM5,000"), "loan_open_cur": e(2000, "pinjaman RM2,000")},
               "Untuk mengira kunci kira-kira berpaut, sila beri semua nilai berikut dalam satu mesej:\n"
               "\u2022 Hasil, dalam ringgit\n\u2022 Kos barang dijual, dalam ringgit\n\u2022 Kos operasi, dalam ringgit\n\u2022 Susut nilai, dalam ringgit\n"
               "\u2022 Faedah, dalam ringgit\n\u2022 Aset semasa lain awal (penghutang dan stok), dalam ringgit\n\u2022 Aset semasa lain akhir, dalam ringgit\n"
               "\u2022 Pemiutang awal, dalam ringgit\n\u2022 Pemiutang akhir, dalam ringgit\n\u2022 Belanja modal, dalam ringgit\n"
               "\u2022 Aset tetap bersih awal, dalam ringgit\n\u2022 Pinjaman awal, bahagian jatuh tempo dalam setahun, dalam ringgit\n"
               "\u2022 Pinjaman awal, bahagian jatuh tempo selepas setahun, dalam ringgit\n\u2022 Ekuiti awal (negatif jika defisit), dalam ringgit\n"
               "Pinjaman mesti dipecah kepada bahagian jatuh tempo dalam setahun dan bahagian selepas setahun, dan saya tidak meneka pecahannya.\n"
               "Input pilihan yang tidak anda beri dikira sifar dan akan dinyatakan dalam hasil.\nBolehkah anda beri semuanya?"),
        mustahil=(KUNCI_SOALAN.replace("ekuiti awal RM8,500", "ekuiti awal RM9,999"),
                  dict(KUNCI_EKSTRAK, equity_open=e(9999, "ekuiti awal RM9,999")), "Tidak dapat mengira kunci kira-kira berpaut")),
    "ramalan": dict(
        lengkap=(RAMALAN_SOALAN, RAMALAN_EKSTRAK, RAMALAN_NILAI),
        tiada=("Kira ramalan berbilang tempoh selama 3 tempoh dengan hasil terkini RM10,000",
               {"periods": e(3, "selama 3 tempoh"), "base_revenue": e(10000, "hasil terkini RM10,000")},
               "Untuk mengira ramalan berbilang tempoh, sila beri semua nilai berikut dalam satu mesej:\n"
               "\u2022 Pertumbuhan hasil setiap tempoh (negatif jika turun), dalam peratus\n\u2022 Kos barang dijual sebagai peratus hasil\n"
               "\u2022 Aset semasa lain akhir sebagai peratus hasil\n\u2022 Pemiutang akhir sebagai peratus kos barang dijual\n"
               "\u2022 Kos operasi setiap tempoh, dalam ringgit\n\u2022 Susut nilai setiap tempoh, dalam ringgit\n\u2022 Faedah setiap tempoh, dalam ringgit\n"
               "\u2022 Belanja modal setiap tempoh, dalam ringgit\n\u2022 Tunai awal (negatif jika overdraf), dalam ringgit\n"
               "\u2022 Aset semasa lain awal (penghutang dan stok), dalam ringgit\n\u2022 Aset tetap bersih awal, dalam ringgit\n"
               "\u2022 Pemiutang awal, dalam ringgit\n\u2022 Pinjaman awal, bahagian jatuh tempo dalam setahun, dalam ringgit\n"
               "\u2022 Pinjaman awal, bahagian jatuh tempo selepas setahun, dalam ringgit\n\u2022 Ekuiti awal (negatif jika defisit), dalam ringgit\n"
               "Input pilihan yang tidak anda beri dikira sifar dan akan dinyatakan dalam hasil.\nBolehkah anda beri semuanya?"),
        mustahil=(RAMALAN_SOALAN.replace("selama 3 tempoh", "selama 13 tempoh"), dict(RAMALAN_EKSTRAK, periods=e(13, "selama 13 tempoh")),
                  "Tidak dapat mengira ramalan berbilang tempoh")),
}


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.user = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.room = quota.start_room(self.db, self.user, "kira", SEKARANG)

    def tearDown(self):
        self.db.close()

    def jalankan(self, soalan, balasan, sonnet=None, haiku=None):
        haiku = haiku or FakeHaiku([balasan])
        return channel.answer(self.db, self.user, self.room, soalan, SEKARANG, RECORDS, haiku, HARGA, sonnet=sonnet), haiku

    def mesej(self):
        return self.db.one("SELECT message_count FROM rooms WHERE id=?", (self.room,))["message_count"]


def paparan_hasil(resolved):
    """Semua paparan input dan hasil dalam struktur yang diselesaikan (untuk membandingkan dengan teks jawapan)."""
    out = []
    for sec in resolved["sections"]:
        for r in sec["rows"]:
            if r["kind"] == "parts":
                out += [p["amount_display"] for p in r["value"]] + [p["share_display"] for p in r["value"]]
            elif r["kind"] == "periods":
                for p in r["value"]:
                    out += p["displays"] + ([p["change"]] if p["change"] and p["change"] != format_spec.NO_DATA else [])
            elif r["kind"] in ("input", "calc") and r["status"] == "ok":
                out.append(r["display"])
    return out


class TestTopikPengiraan(Asas):
    def test_semua_topik_disambung_dan_yang_lain_tidak(self):
        self.assertEqual(set(KES), set(kira.TOPIK))
        self.assertTrue(set(kira.TOPIK) <= set(format_spec.TOPICS))
        self.assertEqual(set(format_spec.TOPICS) - set(kira.TOPIK), {"checklist"})  # senarai semak bukan pengiraan angka
        self.assertEqual(set(baca.kata_kunci_topik()), set(kira.TOPIK))

    def test_input_lengkap_angka_sama_dengan_resolve(self):
        for topik, kes in KES.items():
            with self.subTest(topik):
                soalan, balasan, nilai = kes["lengkap"]
                self.db.conn.execute("UPDATE rooms SET message_count=0, tokens_used=0, clarify_count=0 WHERE id=?", (self.room,))
                self.assertEqual(orchestrator.classify(soalan).calc_topic, topik)
                r, haiku = self.jalankan(soalan, balasan)
                self.assertTrue(r["ok"], r)
                self.assertEqual(len(haiku.calls), 1)  # SATU panggilan Haiku (ekstraksi); tiada panggilan jawapan
                self.assertEqual(r["model_used"], "haiku")
                self.assertEqual(self.mesej(), 1)
                resolved = format_spec.resolve(topik, nilai)
                self.assertTrue(resolved["ok"], resolved)
                self.assertEqual(r["text"], style.strip_dashes(kira.NOTA + "\n\n" + render_chat.render(topik, nilai)))  # jadual dan angka sama dengan resolve
                paparan = paparan_hasil(resolved)
                for p in paparan:
                    self.assertIn(p, r["text"])
                self.assertEqual(sorted(f["value"] for f in r["figures"]), sorted(paparan))
                for f in r["figures"]:
                    self.assertTrue(f["source"] and f["record_id"] == "calc-kira" and f["version"], f)
                    self.assertIn(f["status"], ("user_entered", "estimate"))
                self.assertEqual({f["status"] for f in r["figures"]}, {"user_entered", "estimate"})
                self.assertFalse(style.has_dash(r["text"]))
                self.assertIn(channel.DISCLAIMER, r["disclaimer"])
                self.assertIn(channel.DISCLAIMER, r["text"])

    def test_input_tiada_ditanya_satu_soalan_dan_tiada_pengiraan(self):
        for topik, kes in KES.items():
            with self.subTest(topik):
                soalan, balasan, soalan_tepat = kes["tiada"]
                self.db.conn.execute("UPDATE rooms SET message_count=0, tokens_used=0, clarify_count=0 WHERE id=?", (self.room,))
                r, haiku = self.jalankan(soalan, balasan)
                self.assertTrue(r["ok"], r)
                self.assertEqual(r["text"], soalan_tepat)
                self.assertEqual(r["text"].count("?"), 1)
                self.assertEqual(r["figures"], [])
                self.assertNotIn("RM", r["text"])
                self.assertEqual(len(haiku.calls), 1)
                self.assertEqual(self.mesej(), 1)

    def test_nilai_mustahil_menjadi_mesej_manusiawi(self):
        for topik, kes in KES.items():
            with self.subTest(topik):
                soalan, balasan, serpihan = kes["mustahil"]
                self.db.conn.execute("UPDATE rooms SET message_count=0, tokens_used=0, clarify_count=0 WHERE id=?", (self.room,))
                r, haiku = self.jalankan(soalan, balasan)
                self.assertTrue(r["ok"], r)
                self.assertTrue(r["text"].startswith(serpihan), r["text"])
                self.assertTrue(r["text"].endswith("."))
                self.assertNotIn("Traceback", r["text"])
                self.assertNotIn("Decimal", r["text"])
                self.assertEqual(r["figures"], [])
                self.assertFalse(style.has_dash(r["text"]))
                self.assertEqual(self.mesej(), 1)

    def test_satu_mesej_kuota_dan_token_ekstraksi_dicatat(self):
        soalan, balasan, _ = KES["margin"]["lengkap"]
        r, haiku = self.jalankan(soalan, balasan)
        self.assertEqual(self.mesej(), 1)
        self.assertEqual(self.db.one("SELECT tokens_used FROM rooms WHERE id=?", (self.room,))["tokens_used"], 180)  # 120 masuk + 60 keluar
        self.assertGreater(self.db.one("SELECT COALESCE(SUM(cost_micro_usd), 0) AS c FROM daily_costs")["c"], 0)

    def test_angka_kira_bukan_rekod_kb(self):
        soalan, balasan, _ = KES["margin"]["lengkap"]
        with mock.patch.object(channel.evidence, "count_usage") as kira_guna:
            self.jalankan(soalan, balasan)
        kira_guna.assert_not_called()

    def test_ekstraksi_rosak_menjadi_mesej_manusiawi_dan_kos_dicatat(self):
        r, haiku = self.jalankan(KES["margin"]["lengkap"][0], "bukan json")
        self.assertFalse(r["ok"])
        self.assertNotIn("Traceback", r["message"])
        self.assertEqual(self.mesej(), 1)
        self.assertEqual(self.db.one("SELECT tokens_used FROM rooms WHERE id=?", (self.room,))["tokens_used"], 180)


class TestPengesahanInput(unittest.TestCase):
    def sah(self, topik, raw, soalan):
        kad, tambahan = {}, []
        return kira.validate_extracted(topik, raw, soalan, kad, tambahan), kad, tambahan

    def test_kad_nombor_diterima_ialah_dimasukkan_pengguna(self):
        soalan = "Kira margin kasar hasil jualan RM10,000 dan kos berubah RM6,000"
        raw = {"revenue": e(10000, "hasil jualan RM10,000"), "variable_cost": e(6000, "kos berubah RM6,000")}
        inputs, kad, _ = self.sah("margin", raw, soalan)
        self.assertEqual(inputs, {"revenue": Decimal(10000), "variable_cost": Decimal(6000)})
        for k in kad.values():
            self.assertEqual((k.dari, k.status, k.jenis), ("dimasukkan_pengguna", "user_entered", "wang"))
            self.assertTrue(k.boleh_fakta)

    def test_peranan_tidak_jelas_dibuang_dan_ditanya_semula(self):
        for soalan, raw in (
                ("Kira margin kasar RM10,000 RM6,000", {"revenue": e(10000, "RM10,000"), "variable_cost": e(6000, "RM6,000")}),
                ("Kira margin kasar RM10,000 dan RM6,000", {"revenue": e(10000, "dan RM10,000"), "variable_cost": e(6000, "dan RM6,000")})):
            with self.subTest(soalan):
                inputs, kad, _ = self.sah("margin", raw, soalan)
                self.assertEqual(inputs, {})
                self.assertEqual(kad, {})
                self.assertEqual(kira.next_question("margin", inputs), "Berapakah hasil jualan dalam ringgit?")

    def test_satu_nombor_dituntut_dua_medan_ialah_peranan_tidak_jelas(self):
        soalan = "Kira breakeven unit, harga dan kos seunit RM5, kos tetap sebulan RM300"
        raw = {"unit_price": e(5, "harga dan kos seunit RM5"), "unit_cost": e(5, "harga dan kos seunit RM5"), "fixed_cost": e(300, "kos tetap sebulan RM300")}
        inputs, _, _ = self.sah("breakeven", raw, soalan)
        self.assertEqual(inputs, {"fixed_cost": Decimal(300)})  # kedua-dua medan yang berebut nombor itu dibuang

    def test_nilai_tidak_wujud_atau_petikan_direka_dibuang(self):
        soalan = "Kira margin kasar hasil jualan RM10,000 dan kos berubah RM6,000"
        raw = {"revenue": e(12000, "hasil jualan RM12,000"), "variable_cost": e(6000, "kos belanja RM6,000")}
        inputs, _, _ = self.sah("margin", raw, soalan)
        self.assertEqual(inputs, {})

    def test_jenis_jelas_lain_ditolak(self):
        soalan = "Kira margin kasar hasil jualan 40% dan kos berubah RM6,000"
        inputs, _, _ = self.sah("margin", {"revenue": e(40, "hasil jualan 40%"), "variable_cost": e(6000, "kos berubah RM6,000")}, soalan)
        self.assertEqual(inputs, {"variable_cost": Decimal(6000)})  # peratus bukan wang
        soalan = "Kira markup untuk kos seunit RM10 dan margin sasaran RM40"
        inputs, _, _ = self.sah("pricing", {"cost": e(10, "kos seunit RM10"), "margin_pct": e(40, "margin sasaran RM40")}, soalan)
        self.assertEqual(inputs, {"cost": Decimal(10)})  # wang bukan peratus

    def test_nilai_biasa_bukan_objek_dan_julat_tidak_diterima(self):
        soalan = "Kira margin kasar hasil jualan RM10,000 hingga RM12,000 dan kos berubah RM6,000"
        inputs, _, _ = self.sah("margin", {"revenue": 10000, "variable_cost": e(6000, "kos berubah RM6,000")}, soalan)
        self.assertEqual(inputs, {"variable_cost": Decimal(6000)})
        inputs, _, _ = self.sah("margin", {"revenue": e(10000, "hasil jualan RM10,000 hingga RM12,000")}, soalan)
        self.assertEqual(inputs, {})  # julat: kod tidak memilih salah satu hujung

    def test_nilai_bertanda_hanya_dengan_tanda_tolak_dalam_soalan(self):
        soalan = "Kira breakeven unit, kos tetap sebulan RM3,000, harga jual seunit RM10, kos seunit RM4, modal RM9,000 dan untung bersih sebulan -RM500"
        raw = {"monthly_net_profit": e(-500, "untung bersih sebulan -RM500")}
        inputs, _, _ = self.sah("breakeven", raw, soalan)
        self.assertEqual(inputs, {"monthly_net_profit": Decimal(-500)})
        inputs, _, _ = self.sah("breakeven", {"monthly_net_profit": e(-500, "modal RM9,000")}, soalan)
        self.assertEqual(inputs, {})
        inputs, _, _ = self.sah("breakeven", {"monthly_net_profit": e(500, "untung bersih sebulan -RM500")}, soalan)
        self.assertEqual(inputs, {})  # tanda tolak dalam soalan, tetapi model tulis positif: tidak diteka

    def test_bukan_objek_atau_bukan_json_menaikkan_ralat_dengan_usage(self):
        with self.assertRaises(BadModelOutput):
            kira.validate_extracted("margin", ["a"], "soalan")
        haiku = FakeHaiku(["bukan json"])
        with self.assertRaises(BadModelOutput) as cm:
            kira.extract_inputs(haiku, "Kira margin kasar RM1", "margin")
        self.assertEqual(cm.exception.usage, (120, 60))

    def test_kos_tanpa_nama_ditanya_semula(self):
        soalan = "Kira pecahan kos: sewa RM2,000, RM800 dan jumlah kos RM6,000"
        raw = {"total_cost": e(6000, "jumlah kos RM6,000"), "parts": [{"nama": "sewa", "nilai": 2000}, {"nama": None, "nilai": 800}]}
        inputs, _, tambahan = self.sah("cost_breakdown", raw, soalan)
        self.assertEqual(inputs["parts"], [("sewa", Decimal(2000))])
        self.assertEqual(kira.next_question("cost_breakdown", inputs, tambahan), "Apakah jenis kos bagi RM800.00?")

    def test_nama_kos_direka_ditanya_semula_dan_tidak_dikelaskan(self):
        soalan = "Kira pecahan kos: sewa RM2,000 dan RM800 dan jumlah kos RM6,000"
        raw = {"total_cost": e(6000, "jumlah kos RM6,000"), "parts": [{"nama": "kos tetap lain", "nilai": 800}, {"nama": "sewa", "nilai": 2000}]}
        inputs, _, tambahan = self.sah("cost_breakdown", raw, soalan)
        self.assertEqual(inputs["parts"], [("sewa", Decimal(2000))])
        self.assertEqual(kira.next_question("cost_breakdown", inputs, tambahan), "Apakah jenis kos bagi RM800.00?")

    def test_jumlah_kos_yang_tiada_dalam_soalan_ditanya(self):
        soalan = "Kira pecahan kos: sewa RM2,000, gaji dan jumlah kos RM6,000"
        raw = {"total_cost": e(6000, "jumlah kos RM6,000"), "parts": [{"nama": "sewa", "nilai": 2000}, {"nama": "gaji", "nilai": 3000}]}
        inputs, _, tambahan = self.sah("cost_breakdown", raw, soalan)
        self.assertEqual(kira.next_question("cost_breakdown", inputs, tambahan), "Berapakah jumlah bagi kos gaji dalam ringgit?")

    def test_senarai_kos_tiada_ditanya(self):
        self.assertEqual(kira.next_question("cost_breakdown", {"total_cost": Decimal(6000)}), "Apakah senarai kos anda, setiap satu dengan nama dan jumlahnya dalam ringgit?")

    def test_unit_perbandingan_ditentukan_kod(self):
        for soalan, raw, unit in (
                ("Kira perubahan peratus daripada 20% kepada 30%", {"a": e(20, "daripada 20%"), "b": e(30, "kepada 30%")}, "pct"),
                ("Kira perubahan peratus daripada jualan 20 kepada jualan 30", {"a": e(20, "daripada jualan 20"), "b": e(30, "kepada jualan 30")}, "number"),
                ("Kira perubahan peratus nilai lama RM20 dan nilai baru RM30", {"a": e(20, "nilai lama RM20"), "b": e(30, "nilai baru RM30")}, "rm")):
            with self.subTest(soalan):
                inputs, _, tambahan = self.sah("comparison", raw, soalan)
                self.assertEqual(inputs["unit"], unit)
                self.assertEqual(tambahan, [])
                self.assertTrue(kira.compute("comparison", inputs)["ok"])

    def test_wang_bercampur_peratus_ditanya_semula(self):
        soalan = "Kira perubahan peratus nilai lama RM20 dan nilai baru 30%"
        inputs, _, tambahan = self.sah("comparison", {"a": e(20, "nilai lama RM20"), "b": e(30, "nilai baru 30%")}, soalan)
        self.assertEqual(kira.next_question("comparison", inputs, tambahan), "Adakah kedua-dua nilai itu dalam ringgit atau peratus?")

    def test_harga_markup_atau_margin_diperlukan(self):
        self.assertEqual(kira.next_question("pricing", {"cost": Decimal(10)}), "Berapakah harga jual seunit dalam ringgit, atau markup atau margin sasaran dalam peratus?")
        self.assertIsNone(kira.next_question("pricing", {"cost": Decimal(10), "markup_pct": Decimal(30)}))

    def test_prompt_ekstraksi_memuatkan_medan_topik_tanpa_dash(self):
        for topik in kira.TOPIK:
            prompt = kira.extract_prompt(topik)
            self.assertFalse(style.has_dash(prompt), topik)
            for f in format_spec.TOPICS[topik]["sections"][0]["fields"]:
                if f["kind"] == "input":
                    self.assertIn('"%s"' % f["key"], prompt)
            self.assertIn("Jangan kelaskan kos sebagai tetap atau berubah", prompt)


class TestPilihTopik(unittest.TestCase):
    def test_setiap_kata_kunci_memilih_topiknya(self):
        for topik, kata in baca.kata_kunci_topik().items():
            for k in kata:
                with self.subTest(k):
                    self.assertEqual(kira.pilih_topik("Tolong kirakan %s untuk saya" % k), topik)

    def test_soalan_data_tanpa_niat_mengira_kekal_laluan_data(self):
        for q in ("Berapa margin kasar kafe kecil 2025?", "Apa itu markup?", "Apa maksud kos barang dijual?", "Terangkan pecahan kos kedai makan"):
            with self.subTest(q):
                self.assertEqual(kira.pilih_topik(q), "")
                self.assertEqual(orchestrator.classify(q).calc_topic, "")

    def test_niat_mengira_melalui_nombor_atau_kata_kerja(self):
        self.assertEqual(kira.pilih_topik("margin kasar hasil RM10,000 kos RM6,000"), "margin")
        self.assertEqual(kira.pilih_topik("margin kasar 40%"), "margin")
        self.assertEqual(kira.pilih_topik("margin kasar kafe 2025"), "")  # satu nombor tanpa jenis ialah tahun
        self.assertEqual(kira.pilih_topik("kirakan margin kasar"), "margin")

    def test_topik_terpanjang_menang_dan_sama_panjang_tiada_topik(self):
        self.assertEqual(kira.pilih_topik("Kira penyata untung rugi: hasil RM5,000, kos barang dijual RM2,000"), "income_statement")
        self.assertEqual(kira.pilih_topik("Kira margin kasar dan markup untuk RM5"), "margin")  # frasa lebih panjang menang
        self.assertEqual(len("unit pulang modal"), len("kos barang dijual"))  # dua frasa sama panjang daripada topik berbeza
        self.assertEqual(kira.pilih_topik("Kirakan unit pulang modal dan kos barang dijual"), "")  # sama kuat: kod tidak meneka

    def test_unjuran_dan_perbandingan_dua_industri_didahulukan(self):
        r = orchestrator.classify("Berapa untung jual nasi lemak, margin kasar 40% dan harga RM5?")
        self.assertTrue(r.needs_projection)
        self.assertEqual(r.calc_topic, "")
        r = orchestrator.classify("Unjuran margin kasar kedai makan RM5 kos RM2")
        self.assertTrue(r.needs_projection)
        self.assertEqual(r.calc_topic, "")
        r = orchestrator.classify("Bandingkan margin kasar kedai makan dengan tuisyen, hasil RM5,000")
        self.assertEqual(r.compare and len(r.compare), 2)
        self.assertEqual(r.calc_topic, "")

    def test_isyarat_masuk_as_dict(self):
        r = orchestrator.classify("Kira margin kasar hasil RM10,000 dan kos RM6,000")
        self.assertEqual(r.calc_topic, "margin")
        self.assertEqual(r.as_dict()["calc_topic"], "margin")
        self.assertEqual(r.route, "A")
        self.assertEqual(orchestrator.classify("Berapa modal buka kedai makan?").as_dict()["calc_topic"], "")

    def test_nasihat_menjadikan_laluan_b(self):
        self.assertEqual(orchestrator.classify("Patutkah saya naikkan harga jika margin kasar hasil RM10,000 kos RM6,000?").route, "B")

    def test_tiada_pertembungan_kata_kunci(self):
        projeksi = [search.normalize(k).strip() for k in orchestrator.PROJECTION_KEYWORDS]
        tolak = [search.normalize(k).strip() for k in orchestrator.REJECT_KEYWORDS]
        banding = [search.normalize(k).strip() for k in search.COMPARE_WORDS]
        semua = [(t, search.normalize(k).strip()) for t, ks in baca.kata_kunci_topik().items() for k in ks]
        for topik, k in semua:
            with self.subTest(k):
                norm = search.normalize(k)
                for lain in projeksi + tolak + banding:  # tiada kata kunci unjuran, tolak atau banding di dalam frasa topik
                    self.assertFalse(search._hit(norm, lain), "%s bertembung dengan %s" % (k, lain))
                for topik2, k2 in semua:  # tiada frasa topik berbeza yang termuat dalam frasa lain
                    if topik2 != topik:
                        self.assertFalse(search._hit(norm, k2), "%s bertembung dengan %s" % (k, k2))
                self.assertFalse(style.has_dash(k))


class TestLaluanB(Asas):
    def test_hasil_kira_masuk_prompt_b_dan_satu_mesej_kuota(self):
        soalan = "Patutkah saya naikkan harga jika margin kasar hasil jualan RM10,000 dan kos berubah RM6,000?"
        ekstrak = {"revenue": e(10000, "hasil jualan RM10,000"), "variable_cost": e(6000, "kos berubah RM6,000")}
        jawapan = {"data": [{"text": "Margin kasar anda ialah {f3}.", "figures": ["f3"]}, {"text": "Hasil jualan anda {f1} dan kos berubah {f2}.", "figures": ["f1", "f2"]}],
                   "opinion": "Semak dahulu kos berubah sebelum menukar harga.", "action": "Senaraikan harga tiga pesaing minggu ini.", "charts": [],
                   "suggested_questions": ["Apa risiko utama kedai makan?"]}
        haiku, sonnet = FakeHaiku([ekstrak]), FakeHaiku([jawapan], tokens=(300, 150))
        with mock.patch.object(channel.evidence, "count_usage") as kira_guna:
            r, _ = self.jalankan(soalan, None, sonnet=sonnet, haiku=haiku)
        self.assertEqual(kira_guna.call_args[0][1], [])  # angka kira bukan rekod KB
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "sonnet")
        self.assertEqual((len(haiku.calls), len(sonnet.calls)), (1, 1))
        self.assertEqual(self.mesej(), 1)
        self.assertIn("RM10,000.00", sonnet.calls[0]["user"])  # bahan pengiraan dalam prompt B
        self.assertIn("sudah dibuat oleh kod", sonnet.calls[0]["user"])
        self.assertIn("Margin kasar anda ialah 40.0%", r["text"])
        self.assertIn(style.strip_dashes(render_chat.render("margin", {"revenue": 10000, "variable_cost": 6000})), r["text"])  # blok dibina kod
        self.assertFalse(style.has_dash(r["text"]))

    def test_laluan_b_input_tiada_ditanya_tanpa_panggilan_sonnet(self):
        haiku, sonnet = FakeHaiku([{"revenue": e(10000, "hasil jualan RM10,000")}]), FakeHaiku(["tidak dipanggil"])
        r, _ = self.jalankan("Patutkah saya naikkan harga jika margin kasar hasil jualan RM10,000?", None, sonnet=sonnet, haiku=haiku)
        self.assertEqual(r["text"], "Berapakah kos berubah dalam ringgit?")
        self.assertEqual((len(haiku.calls), len(sonnet.calls)), (1, 0))
        self.assertEqual(self.mesej(), 1)


if __name__ == "__main__":
    unittest.main()
