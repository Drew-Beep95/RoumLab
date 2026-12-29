"""Pustaka pengiraan (dokumen 7 "Spesifikasi format dan pustaka pengiraan"). Mikro: peringkat bisnes. Makro: peringkat industri dan negara
(input datang daripada data KB bersumber atau nilai pengguna; fungsi ini tidak membaca KB). Setiap fungsi tulen dan memakai Decimal melalui
`mathbase`. Hasil berstruktur: {"ok": True, "calc", "inputs", "value", "unit", "display"} atau
{"ok": False, "calc", "code", "message", ...}. Kod gagal: missing (input tiada), invalid (bukan nombor, atau negatif bagi input yang tidak boleh negatif),
zero_divide (pembahagi sifar), impossible (nilai mustahil atau di luar julat, termasuk limpahan kiraan), not_profitable (untung bersih sifar atau
negatif, tiada tempoh pulang modal). Input kos, harga dan unit tidak boleh negatif; hanya input yang boleh rugi (untung bersih) dan input pengiraan
makro (perubahan peratus, beza) serta input yang datang daripada hasil lain yang boleh negatif (nisbah dan margin sumbangan) menerima nombor
bertanda, ditandakan `SIGNED`; nilai tidak sah di situ ditolak sebagai impossible, bukan invalid. Tiada angka direka: input yang tiada atau mustahil ditolak, tidak diganti.
Pengiraan penyata berpaut (untung rugi, aliran tunai, kunci kira-kira) dan ramalan ada di bahagian "Mikro: penyata berpaut dan ramalan". Model tidak mengira; ia hanya menerangkan melalui penanda {f#}. Saluran soalan memanggil modul ini melalui `format_spec.resolve` (dalam `kira.py`) bagi semua topik pengiraan angka (sembilan topik mudah, tiga penyata berpaut dan ramalan)."""
from decimal import Decimal, InvalidOperation, Overflow
from . import mathbase as M, style

MSG_MISSING = "input wajib tiada"
MSG_INVALID = "semua nilai mesti nombor sifar atau lebih"
MSG_INVALID_SIGNED = "semua nilai mesti nombor (boleh negatif)"
MSG_TOO_BIG = "nilai terlalu besar untuk dikira atau dipaparkan"
MSG_ZERO = "tidak boleh bahagi dengan sifar"
LABELS = {"revenue": "hasil jualan", "variable_cost": "kos berubah", "total_cost": "jumlah kos", "units": "bilangan unit",
          "fixed_cost": "kos tetap sebulan", "unit_price": "harga jual seunit", "unit_cost": "kos seunit",
          "startup_capital": "modal permulaan", "monthly_net_profit": "untung bersih sebulan", "part": "bahagian kos",
          "total": "jumlah", "old": "nilai asal", "new": "nilai baharu", "start": "nilai awal", "end": "nilai akhir",
          "periods": "bilangan tempoh", "values": "senarai nilai", "a": "nilai pertama", "b": "nilai kedua",
          "price": "harga jual seunit", "variable_cost_unit": "kos berubah seunit", "cm_ratio": "nisbah margin sumbangan",
          "actual_sales": "jualan sebenar", "breakeven_sales": "jualan titik pulang modal", "target_profit": "untung sasaran",
          "cm_unit": "margin sumbangan seunit", "cost": "kos seunit", "markup_pct": "markup", "margin_pct": "margin",
          "value": "nilai", "direction": "arah penukaran", "opening_stock": "stok awal", "purchases": "belian",
          "closing_stock": "stok akhir", "items": "senarai item kos", "kind": "jenis kos",
          "cost_of_goods": "kos barang dijual", "operating_cost": "kos operasi", "depreciation": "susut nilai", "interest": "faedah",
          "tax": "cukai berkait SST", "opening_other_assets": "aset semasa lain awal", "closing_other_assets": "aset semasa lain akhir",
          "opening_payables": "pemiutang awal", "closing_payables": "pemiutang akhir", "net_profit": "untung bersih",
          "wc_change": "perubahan modal kerja", "capex": "belanja modal", "loan_received": "pinjaman diterima",
          "loan_repaid": "bayaran balik pinjaman", "equity_added": "modal tambahan", "drawings": "ambilan atau dividen pemilik",
          "operating": "aliran tunai operasi", "investing": "aliran tunai pelaburan", "financing": "aliran tunai pembiayaan",
          "opening_cash": "tunai awal", "cash_change": "perubahan tunai", "opening": "baki awal", "received": "jumlah diterima",
          "repaid": "jumlah dibayar balik", "cash": "tunai", "other_assets": "aset semasa lain", "fixed_assets": "aset tetap bersih",
          "payables": "pemiutang", "loans": "pinjaman", "liabilities": "jumlah liabiliti", "equity": "ekuiti", "assets": "jumlah aset",
          "base": "nilai asas", "growth_pct": "pertumbuhan setiap tempoh", "pct": "peratus",
          "other_income": "pendapatan lain", "profit_before_tax": "untung sebelum cukai", "current_loans": "pinjaman bahagian semasa",
          "noncurrent_loans": "pinjaman bahagian bukan semasa"}
# Medan yang menerima nombor bertanda (rugi atau hasil makro boleh negatif), mengikut pengiraan.
SIGNED = {"payback_months": {"monthly_net_profit"}, "breakeven_sales_rm": {"cm_ratio"}, "target_profit_units": {"cm_unit"}, "percent_change": {"old", "new"}, "difference": {"a", "b"},
          "operating_cash_flow": {"net_profit", "wc_change"}, "cash_change": {"operating", "investing", "financing"},
          "closing_cash": {"opening_cash", "cash_change"}, "equity_closing": {"opening", "net_profit"}, "total_assets": {"cash"},
          "liabilities_and_equity": {"equity"}, "balance_check": {"assets", "equity"}, "project_value": {"growth_pct"},
          "profit_after_tax": {"profit_before_tax"}, "total_current_assets": {"cash"}, "total_equity": {"equity"}}


def _fail(calc, code, message, **extra):
    r = {"ok": False, "calc": calc, "code": code, "message": message}
    r.update(extra)
    return r


def _ok(calc, inputs, value, unit):
    try:
        display = M.FORMATTERS[unit](value)
    except M.MathLimit:
        return _fail(calc, "impossible", MSG_TOO_BIG)
    return {"ok": True, "calc": calc, "inputs": inputs, "value": value, "unit": unit, "display": display}


def _prep(calc, named):
    """Sahkan semua input. Pulang (nilai Decimal, None) atau (None, hasil gagal). Yang tiada diperiksa dahulu, kemudian yang tidak sah.
    Medan dalam `SIGNED[calc]` menerima nombor bertanda; yang lain mesti sifar atau lebih."""
    for k, v in named.items():
        if v is None:
            return None, _fail(calc, "missing", MSG_MISSING + ": " + LABELS[k], field=k)
    vals = {}
    for k, v in named.items():
        signed = k in SIGNED.get(calc, ())
        d = M.to_decimal(v, signed=signed)
        if d is None:
            return None, _fail(calc, "invalid", (MSG_INVALID_SIGNED if signed else MSG_INVALID) + ": " + LABELS[k], field=k)
        vals[k] = d
    return vals, None


def _unit_ok(calc, unit):
    return None if unit in M.FORMATTERS else _fail(calc, "invalid", "unit tidak dikenali", field="unit")


# ---------- Mikro ----------

def gross_margin(revenue, variable_cost):
    """Margin kasar sebagai peratus hasil: (hasil tolak kos berubah) bahagi hasil darab 100. Boleh negatif jika kos melebihi hasil."""
    v, bad = _prep("gross_margin", {"revenue": revenue, "variable_cost": variable_cost})
    if bad:
        return bad
    if v["revenue"] == 0:
        return _fail("gross_margin", "zero_divide", MSG_ZERO + ": hasil jualan ialah sifar", field="revenue")
    return _ok("gross_margin", v, (v["revenue"] - v["variable_cost"]) / v["revenue"] * 100, "pct")


def unit_cost(total_cost, units):
    """Kos seunit: jumlah kos dibahagi bilangan unit yang dihasilkan."""
    v, bad = _prep("unit_cost", {"total_cost": total_cost, "units": units})
    if bad:
        return bad
    if v["units"] == 0:
        return _fail("unit_cost", "zero_divide", MSG_ZERO + ": bilangan unit ialah sifar", field="units")
    return _ok("unit_cost", v, v["total_cost"] / v["units"], "rm")


def breakeven_units(fixed_cost, unit_price, unit_cost):
    """Titik pulang dalam unit: kos tetap sebulan dibahagi untung seunit (harga tolak kos seunit), dibundar ke atas supaya kos tertutup."""
    v, bad = _prep("breakeven_units", {"fixed_cost": fixed_cost, "unit_price": unit_price, "unit_cost": unit_cost})
    if bad:
        return bad
    profit = v["unit_price"] - v["unit_cost"]
    if profit <= 0:
        return _fail("breakeven_units", "impossible", "kos seunit melebihi atau sama dengan harga: tiada untung seunit", field="unit_cost")
    return _ok("breakeven_units", v, Decimal(M.ceil_int(v["fixed_cost"] / profit)), "units")


def payback_months(startup_capital, monthly_net_profit):
    """Tempoh pulang modal: modal permulaan dibahagi untung bersih sebulan. Untung bersih bertanda: sifar atau negatif (rugi) pulang kegagalan
    `not_profitable`, bukan angka. Modal permulaan tidak boleh negatif."""
    v, bad = _prep("payback_months", {"startup_capital": startup_capital, "monthly_net_profit": monthly_net_profit})
    if bad:
        return bad
    if v["monthly_net_profit"] <= 0:
        return _fail("payback_months", "not_profitable", "bisnes belum untung pada andaian ini", field="monthly_net_profit")
    return _ok("payback_months", v, v["startup_capital"] / v["monthly_net_profit"], "months")


def cost_share(part, total):
    """Pecahan kos: bahagian kos dibahagi jumlah kos, sebagai peratus. Bahagian tidak boleh melebihi jumlah."""
    v, bad = _prep("cost_share", {"part": part, "total": total})
    if bad:
        return bad
    if v["total"] == 0:
        return _fail("cost_share", "zero_divide", MSG_ZERO + ": jumlah ialah sifar", field="total")
    if v["part"] > v["total"]:
        return _fail("cost_share", "impossible", "bahagian tidak boleh melebihi jumlah", field="part")
    return _ok("cost_share", v, v["part"] / v["total"] * 100, "pct")


# ---------- Mikro: perakaunan kos dan pengurusan (tahap 1) ----------
# Margin bersih ialah `gross_margin` dengan semua kos dimasukkan sebagai kos; tiada fungsi berasingan.

TYPE_FIXED, TYPE_VARIABLE = "tetap", "berubah"
COST_TYPES = (TYPE_FIXED, TYPE_VARIABLE)
DIRECTIONS = ("markup_to_margin", "margin_to_markup")
HUNDRED = Decimal(100)


def contribution_margin_unit(price, variable_cost_unit):
    """Margin sumbangan seunit: harga jual tolak kos berubah seunit. Negatif jika kos berubah melebihi harga."""
    v, bad = _prep("contribution_margin_unit", {"price": price, "variable_cost_unit": variable_cost_unit})
    if bad:
        return bad
    return _ok("contribution_margin_unit", v, v["price"] - v["variable_cost_unit"], "rm")


def contribution_margin_ratio(price, variable_cost_unit):
    """Nisbah margin sumbangan sebagai peratus harga: margin sumbangan seunit (daripada `contribution_margin_unit`) bahagi harga darab 100."""
    v, bad = _prep("contribution_margin_ratio", {"price": price, "variable_cost_unit": variable_cost_unit})
    if bad:
        return bad
    if v["price"] == 0:
        return _fail("contribution_margin_ratio", "zero_divide", MSG_ZERO + ": harga jual ialah sifar", field="price")
    cm = contribution_margin_unit(v["price"], v["variable_cost_unit"])["value"]
    return _ok("contribution_margin_ratio", v, cm / v["price"] * 100, "pct")


def breakeven_sales_rm(fixed_cost, cm_ratio):
    """Jualan dalam ringgit untuk pulang modal: kos tetap bahagi nisbah margin sumbangan (peratus bahagi 100). Nisbah (bertanda, kerana boleh datang daripada margin sumbangan negatif) mesti lebih daripada 0 hingga 100."""
    v, bad = _prep("breakeven_sales_rm", {"fixed_cost": fixed_cost, "cm_ratio": cm_ratio})
    if bad:
        return bad
    if v["cm_ratio"] <= 0 or v["cm_ratio"] > HUNDRED:
        return _fail("breakeven_sales_rm", "impossible", "nisbah margin sumbangan mesti lebih daripada 0 dan tidak melebihi 100 peratus", field="cm_ratio")
    return _ok("breakeven_sales_rm", v, v["fixed_cost"] / (v["cm_ratio"] / HUNDRED), "rm")


def margin_of_safety(actual_sales, breakeven_sales):
    """Margin keselamatan sebagai peratus jualan sebenar: (jualan sebenar tolak jualan titik pulang modal) bahagi jualan sebenar darab 100.
    Negatif bermaksud jualan sebenar di bawah titik pulang modal."""
    v, bad = _prep("margin_of_safety", {"actual_sales": actual_sales, "breakeven_sales": breakeven_sales})
    if bad:
        return bad
    if v["actual_sales"] == 0:
        return _fail("margin_of_safety", "zero_divide", MSG_ZERO + ": jualan sebenar ialah sifar", field="actual_sales")
    return _ok("margin_of_safety", v, (v["actual_sales"] - v["breakeven_sales"]) / v["actual_sales"] * 100, "pct")


def target_profit_units(fixed_cost, target_profit, cm_unit):
    """Unit untuk capai untung sasaran: (kos tetap tambah untung sasaran) bahagi margin sumbangan seunit, dibundar ke atas.
    Margin sumbangan seunit (bertanda) mesti lebih daripada sifar."""
    v, bad = _prep("target_profit_units", {"fixed_cost": fixed_cost, "target_profit": target_profit, "cm_unit": cm_unit})
    if bad:
        return bad
    if v["cm_unit"] <= 0:
        return _fail("target_profit_units", "impossible", "margin sumbangan seunit sifar atau negatif: sasaran tidak boleh dicapai", field="cm_unit")
    return _ok("target_profit_units", v, Decimal(M.ceil_int((v["fixed_cost"] + v["target_profit"]) / v["cm_unit"])), "units")


def markup_from_cost(cost, price):
    """Markup sebagai peratus kos: (harga tolak kos) bahagi kos darab 100. Negatif jika harga di bawah kos."""
    v, bad = _prep("markup_from_cost", {"cost": cost, "price": price})
    if bad:
        return bad
    if v["cost"] == 0:
        return _fail("markup_from_cost", "zero_divide", MSG_ZERO + ": kos ialah sifar", field="cost")
    return _ok("markup_from_cost", v, (v["price"] - v["cost"]) / v["cost"] * 100, "pct")


def markup_margin_convert(value, direction):
    """Tukar antara markup dan margin (kedua-duanya peratus). `markup_to_margin`: margin = markup / (1 + markup).
    `margin_to_markup`: markup = margin / (1 - margin); margin mesti kurang daripada 100 peratus."""
    if direction not in DIRECTIONS:
        return _fail("markup_margin_convert", "invalid", "arah penukaran tidak dikenali", field="direction")
    v, bad = _prep("markup_margin_convert", {"value": value})
    if bad:
        return bad
    x = v["value"]
    if direction == "markup_to_margin":
        out = x / (HUNDRED + x) * HUNDRED
    else:
        if x >= HUNDRED:
            return _fail("markup_margin_convert", "impossible", "margin mesti kurang daripada 100 peratus", field="value")
        out = x / (HUNDRED - x) * HUNDRED
    return _ok("markup_margin_convert", dict(v, direction=direction), out, "pct")


def cost_plus_price(cost, markup_pct):
    """Harga kos tambah: kos darab (1 tambah markup peratus bahagi 100)."""
    v, bad = _prep("cost_plus_price", {"cost": cost, "markup_pct": markup_pct})
    if bad:
        return bad
    return _ok("cost_plus_price", v, v["cost"] * (1 + v["markup_pct"] / HUNDRED), "rm")


def price_for_target_margin(cost, margin_pct):
    """Harga untuk margin sasaran: kos bahagi (1 tolak margin peratus bahagi 100). Margin 100 peratus atau lebih ditolak."""
    v, bad = _prep("price_for_target_margin", {"cost": cost, "margin_pct": margin_pct})
    if bad:
        return bad
    if v["margin_pct"] >= HUNDRED:
        return _fail("price_for_target_margin", "impossible", "margin mesti kurang daripada 100 peratus", field="margin_pct")
    return _ok("price_for_target_margin", v, v["cost"] / (1 - v["margin_pct"] / HUNDRED), "rm")


def cogs(opening_stock, purchases, closing_stock):
    """Kos barang dijual: stok awal tambah belian tolak stok akhir. Stok akhir melebihi stok awal tambah belian mustahil dan ditolak."""
    v, bad = _prep("cogs", {"opening_stock": opening_stock, "purchases": purchases, "closing_stock": closing_stock})
    if bad:
        return bad
    available = v["opening_stock"] + v["purchases"]
    if v["closing_stock"] > available:
        return _fail("cogs", "impossible", "stok akhir tidak boleh melebihi stok awal tambah belian", field="closing_stock")
    return _ok("cogs", v, available - v["closing_stock"], "rm")


def total_by_type(items, kind):
    """Jumlah kos tetap atau kos berubah daripada senarai (nama, jumlah, jenis). Jenis (`tetap` atau `berubah`) dilabel PENGGUNA; kod tidak meneka.
    Item tanpa jenis atau jenis tidak dikenali menggagalkan pengiraan dengan `ask` (satu soalan penjelasan) dan tiada jumlah dikira.
    `kind` memilih jumlah yang dipulangkan."""
    if kind not in COST_TYPES:
        return _fail("total_by_type", "invalid", "jenis kos mesti tetap atau berubah", field="kind")
    if not isinstance(items, (list, tuple)) or len(items) == 0:
        return _fail("total_by_type", "missing", MSG_MISSING + ": " + LABELS["items"], field="items")
    clean = []
    for it in items:
        if not isinstance(it, (list, tuple)) or len(it) != 3 or not isinstance(it[0], str) or not it[0].strip():
            return _fail("total_by_type", "invalid", "setiap item mesti pasangan nama, jumlah dan jenis", field="items")
        name, amount, label = it[0].strip(), M.to_decimal(it[1]), it[2].strip().lower() if isinstance(it[2], str) else None
        if amount is None:
            return _fail("total_by_type", "missing" if it[1] is None else "invalid",
                         (MSG_MISSING if it[1] is None else MSG_INVALID) + ": jumlah " + name, field="items")
        if label not in COST_TYPES:
            why = "belum dilabel" if not label else "jenis tidak dikenali"
            return _fail("total_by_type", "missing" if not label else "invalid", "kos %s %s: pengguna perlu menyatakan tetap atau berubah" % (name, why),
                         field="items", ask=style.normalize_question("Adakah kos %s tetap atau berubah mengikut jualan" % name))
        clean.append((name, amount, label))
    total = sum((a for _, a, lb in clean if lb == kind), Decimal(0))
    return _ok("total_by_type", {"items": tuple(clean), "kind": kind}, total, "rm")


# ---------- Mikro: penyata berpaut dan ramalan (tahap 2) ----------
# Semua angka datang daripada pengguna; tiada kadar cukai rasmi. Kaedah tidak langsung. Baki boleh negatif hanya di tempat munasabah
# (untung bersih, perubahan modal kerja, aliran tunai, tunai dan ekuiti); hasil, kos, belanja modal dan baki aset lain tidak.

def net_profit(revenue, cost_of_goods, operating_cost, depreciation, interest, tax):
    """Untung bersih: hasil tolak kos barang dijual, kos operasi, susut nilai, faedah dan cukai. Cukai ialah jumlah berkait SST yang pengguna
    masukkan sendiri (kod tidak mengira cukai). Negatif bermaksud rugi."""
    v, bad = _prep("net_profit", {"revenue": revenue, "cost_of_goods": cost_of_goods, "operating_cost": operating_cost,
                                  "depreciation": depreciation, "interest": interest, "tax": tax})
    if bad:
        return bad
    return _ok("net_profit", v, v["revenue"] - v["cost_of_goods"] - v["operating_cost"] - v["depreciation"] - v["interest"] - v["tax"], "rm")


def profit_before_tax(revenue, cost_of_goods, operating_cost, depreciation, interest, other_income):
    """Untung sebelum cukai: hasil tolak kos barang dijual, kos operasi, susut nilai dan faedah, tambah pendapatan lain. Cukai belum ditolak.
    Negatif bermaksud rugi."""
    v, bad = _prep("profit_before_tax", {"revenue": revenue, "cost_of_goods": cost_of_goods, "operating_cost": operating_cost,
                                         "depreciation": depreciation, "interest": interest, "other_income": other_income})
    if bad:
        return bad
    return _ok("profit_before_tax", v, v["revenue"] - v["cost_of_goods"] - v["operating_cost"] - v["depreciation"] - v["interest"] + v["other_income"], "rm")


def profit_after_tax(profit_before_tax, tax):
    """Untung bersih selepas cukai: untung sebelum cukai (bertanda) tolak cukai berkait SST yang pengguna masukkan sendiri (kod tidak mengira cukai).
    Dengan pendapatan lain sifar, hasilnya sama dengan `net_profit`."""
    v, bad = _prep("profit_after_tax", {"profit_before_tax": profit_before_tax, "tax": tax})
    if bad:
        return bad
    return _ok("profit_after_tax", v, v["profit_before_tax"] - v["tax"], "rm")


def working_capital_change(opening_other_assets, closing_other_assets, opening_payables, closing_payables):
    """Perubahan modal kerja: perubahan aset semasa lain (penghutang dan stok) tolak perubahan pemiutang. Positif bermaksud tunai terikat dalam
    modal kerja; negatif bermaksud modal kerja melepaskan tunai."""
    v, bad = _prep("working_capital_change", {"opening_other_assets": opening_other_assets, "closing_other_assets": closing_other_assets,
                                              "opening_payables": opening_payables, "closing_payables": closing_payables})
    if bad:
        return bad
    return _ok("working_capital_change", v, (v["closing_other_assets"] - v["opening_other_assets"]) - (v["closing_payables"] - v["opening_payables"]), "rm")


def operating_cash_flow(net_profit, depreciation, wc_change):
    """Aliran tunai operasi (kaedah tidak langsung): untung bersih tambah susut nilai (bukan keluar tunai) tolak perubahan modal kerja."""
    v, bad = _prep("operating_cash_flow", {"net_profit": net_profit, "depreciation": depreciation, "wc_change": wc_change})
    if bad:
        return bad
    return _ok("operating_cash_flow", v, v["net_profit"] + v["depreciation"] - v["wc_change"], "rm")


def investing_cash_flow(capex):
    """Aliran tunai pelaburan: tolak belanja modal (wang keluar untuk aset tetap)."""
    v, bad = _prep("investing_cash_flow", {"capex": capex})
    if bad:
        return bad
    return _ok("investing_cash_flow", v, -v["capex"], "rm")


def financing_cash_flow(loan_received, loan_repaid, equity_added, drawings):
    """Aliran tunai pembiayaan: pinjaman diterima tolak bayaran balik pinjaman, tambah modal tambahan, tolak ambilan atau dividen pemilik."""
    v, bad = _prep("financing_cash_flow", {"loan_received": loan_received, "loan_repaid": loan_repaid, "equity_added": equity_added, "drawings": drawings})
    if bad:
        return bad
    return _ok("financing_cash_flow", v, v["loan_received"] - v["loan_repaid"] + v["equity_added"] - v["drawings"], "rm")


def cash_change(operating, investing, financing):
    """Perubahan tunai: jumlah aliran tunai operasi, pelaburan dan pembiayaan."""
    v, bad = _prep("cash_change", {"operating": operating, "investing": investing, "financing": financing})
    if bad:
        return bad
    return _ok("cash_change", v, v["operating"] + v["investing"] + v["financing"], "rm")


def closing_cash(opening_cash, cash_change):
    """Tunai akhir: tunai awal tambah perubahan tunai. Boleh negatif (kekurangan tunai); kod tidak menutupnya."""
    v, bad = _prep("closing_cash", {"opening_cash": opening_cash, "cash_change": cash_change})
    if bad:
        return bad
    return _ok("closing_cash", v, v["opening_cash"] + v["cash_change"], "rm")


def fixed_assets_closing(opening, capex, depreciation):
    """Aset tetap bersih akhir: baki awal tambah belanja modal tolak susut nilai. Susut nilai yang menjadikan baki negatif mustahil dan ditolak."""
    v, bad = _prep("fixed_assets_closing", {"opening": opening, "capex": capex, "depreciation": depreciation})
    if bad:
        return bad
    value = v["opening"] + v["capex"] - v["depreciation"]
    if value < 0:
        return _fail("fixed_assets_closing", "impossible", "susut nilai melebihi aset tetap awal tambah belanja modal", field="depreciation")
    return _ok("fixed_assets_closing", v, value, "rm")


def loan_closing(opening, received, repaid):
    """Baki pinjaman akhir: baki awal tambah pinjaman diterima tolak bayaran balik. Bayaran balik melebihi baki mustahil dan ditolak."""
    v, bad = _prep("loan_closing", {"opening": opening, "received": received, "repaid": repaid})
    if bad:
        return bad
    value = v["opening"] + v["received"] - v["repaid"]
    if value < 0:
        return _fail("loan_closing", "impossible", "bayaran balik pinjaman melebihi baki pinjaman tambah pinjaman diterima", field="repaid")
    return _ok("loan_closing", v, value, "rm")


def loan_total(current_loans, noncurrent_loans):
    """Jumlah pinjaman: bahagian semasa (jatuh tempo dalam 12 bulan) tambah bahagian bukan semasa (selepas 12 bulan)."""
    v, bad = _prep("loan_total", {"current_loans": current_loans, "noncurrent_loans": noncurrent_loans})
    if bad:
        return bad
    return _ok("loan_total", v, v["current_loans"] + v["noncurrent_loans"], "rm")


def loan_noncurrent_portion(loans, current_loans):
    """Bahagian bukan semasa pinjaman: jumlah pinjaman tolak bahagian semasa. Bahagian semasa ialah input pengguna (kod tidak meneka) dan tidak boleh
    melebihi jumlah pinjaman."""
    v, bad = _prep("loan_noncurrent_portion", {"loans": loans, "current_loans": current_loans})
    if bad:
        return bad
    if v["current_loans"] > v["loans"]:
        return _fail("loan_noncurrent_portion", "impossible", "bahagian semasa pinjaman (%s) melebihi jumlah pinjaman (%s); sila semak semula angka bahagian semasa"
                     % (M.rm(v["current_loans"]), M.rm(v["loans"])), field="current_loans")
    return _ok("loan_noncurrent_portion", v, v["loans"] - v["current_loans"], "rm")


def equity_closing(opening, net_profit, equity_added, drawings):
    """Ekuiti akhir: ekuiti awal tambah untung bersih, tambah modal tambahan, tolak ambilan atau dividen pemilik. Boleh negatif."""
    v, bad = _prep("equity_closing", {"opening": opening, "net_profit": net_profit, "equity_added": equity_added, "drawings": drawings})
    if bad:
        return bad
    return _ok("equity_closing", v, v["opening"] + v["net_profit"] + v["equity_added"] - v["drawings"], "rm")


def total_assets(cash, other_assets, fixed_assets):
    """Jumlah aset: tunai tambah aset semasa lain tambah aset tetap bersih."""
    v, bad = _prep("total_assets", {"cash": cash, "other_assets": other_assets, "fixed_assets": fixed_assets})
    if bad:
        return bad
    return _ok("total_assets", v, v["cash"] + v["other_assets"] + v["fixed_assets"], "rm")


def total_liabilities(payables, loans):
    """Jumlah liabiliti: pemiutang tambah pinjaman."""
    v, bad = _prep("total_liabilities", {"payables": payables, "loans": loans})
    if bad:
        return bad
    return _ok("total_liabilities", v, v["payables"] + v["loans"], "rm")


def total_current_assets(cash, other_assets):
    """Jumlah aset semasa: tunai tambah aset semasa lain (penghutang dan stok)."""
    v, bad = _prep("total_current_assets", {"cash": cash, "other_assets": other_assets})
    if bad:
        return bad
    return _ok("total_current_assets", v, v["cash"] + v["other_assets"], "rm")


def total_noncurrent_assets(fixed_assets):
    """Jumlah aset bukan semasa: aset tetap bersih (satu-satunya aset bukan semasa dalam format asas)."""
    v, bad = _prep("total_noncurrent_assets", {"fixed_assets": fixed_assets})
    if bad:
        return bad
    return _ok("total_noncurrent_assets", v, v["fixed_assets"], "rm")


def total_current_liabilities(payables, current_loans):
    """Jumlah liabiliti semasa: pemiutang tambah pinjaman bahagian semasa."""
    v, bad = _prep("total_current_liabilities", {"payables": payables, "current_loans": current_loans})
    if bad:
        return bad
    return _ok("total_current_liabilities", v, v["payables"] + v["current_loans"], "rm")


def total_noncurrent_liabilities(noncurrent_loans):
    """Jumlah liabiliti bukan semasa: pinjaman bahagian bukan semasa (selepas 12 bulan)."""
    v, bad = _prep("total_noncurrent_liabilities", {"noncurrent_loans": noncurrent_loans})
    if bad:
        return bad
    return _ok("total_noncurrent_liabilities", v, v["noncurrent_loans"], "rm")


def total_equity(equity):
    """Jumlah ekuiti: ekuiti pemilik (boleh negatif jika defisit)."""
    v, bad = _prep("total_equity", {"equity": equity})
    if bad:
        return bad
    return _ok("total_equity", v, v["equity"], "rm")


def liabilities_and_equity(liabilities, equity):
    """Liabiliti tambah ekuiti: sisi kanan kunci kira-kira, yang mesti sama dengan jumlah aset."""
    v, bad = _prep("liabilities_and_equity", {"liabilities": liabilities, "equity": equity})
    if bad:
        return bad
    return _ok("liabilities_and_equity", v, v["liabilities"] + v["equity"], "rm")


def balance_check(assets, liabilities, equity):
    """Semakan imbangan: jumlah aset mesti sama tepat dengan liabiliti tambah ekuiti (Decimal tepat, tanpa toleransi). Jika sama, nilainya sifar;
    jika tidak, pengiraan gagal (`impossible`) dan mesej menyebut bezanya. Kod tidak meneka atau memaksa mana-mana angka supaya seimbang."""
    v, bad = _prep("balance_check", {"assets": assets, "liabilities": liabilities, "equity": equity})
    if bad:
        return bad
    try:
        for x in v.values():
            M.round_half_up(x)  # nilai terlalu besar tidak boleh dibandingkan dengan tepat
        gap = v["assets"] - v["liabilities"] - v["equity"]
        if gap != 0:
            return _fail("balance_check", "impossible", "kunci kira-kira tidak seimbang: aset %s, liabiliti tambah ekuiti %s, beza %s; angka tidak diteka atau dipaksa seimbang"
                         % (M.rm(v["assets"]), M.rm(v["liabilities"] + v["equity"]), M.rm(gap)), field="equity")
    except M.MathLimit:
        return _fail("balance_check", "impossible", MSG_TOO_BIG)
    return _ok("balance_check", v, Decimal(0), "rm")


def project_value(base, growth_pct):
    """Nilai tempoh seterusnya: nilai asas darab (1 tambah pertumbuhan peratus bahagi 100). Pertumbuhan bertanda; susut 100 peratus atau lebih ditolak."""
    v, bad = _prep("project_value", {"base": base, "growth_pct": growth_pct})
    if bad:
        return bad
    if v["growth_pct"] <= -HUNDRED:
        return _fail("project_value", "impossible", "pertumbuhan mesti lebih daripada tolak 100 peratus", field="growth_pct")
    return _ok("project_value", v, v["base"] * (1 + v["growth_pct"] / HUNDRED), "rm")


def percent_of(base, pct):
    """Peratus daripada nilai asas: nilai asas darab peratus bahagi 100 (contoh kos barang dijual sebagai peratus hasil)."""
    v, bad = _prep("percent_of", {"base": base, "pct": pct})
    if bad:
        return bad
    return _ok("percent_of", v, v["base"] * v["pct"] / HUNDRED, "rm")


# ---------- Makro ----------

def average(values, unit="number"):
    """Purata: jumlah nilai dibahagi bilangan nilai. Perlu sekurang-kurangnya satu nilai; `unit` menentukan format (rm, pct, units, months, number)."""
    bad = _unit_ok("average", unit)
    if bad:
        return bad
    if not isinstance(values, (list, tuple)) or len(values) == 0:
        return _fail("average", "missing", MSG_MISSING + ": " + LABELS["values"], field="values")
    items = []
    for x in values:
        d = M.to_decimal(x)
        if d is None:
            return _fail("average", "missing" if x is None else "invalid", (MSG_MISSING if x is None else MSG_INVALID) + ": " + LABELS["values"],
                         field="values")
        items.append(d)
    return _ok("average", {"values": tuple(items)}, sum(items) / len(items), unit)


def percent_change(old, new):
    """Perubahan peratus antara dua nilai: (baharu tolak asal) bahagi nilai mutlak asal darab 100. Negatif bermaksud turun. Nilai bertanda diterima
    (contoh untung bersih rugi); pembahagi ialah nilai mutlak asal supaya arah perubahan kekal betul. Nilai asal sifar ditolak."""
    v, bad = _prep("percent_change", {"old": old, "new": new})
    if bad:
        return bad
    if v["old"] == 0:
        return _fail("percent_change", "zero_divide", MSG_ZERO + ": nilai asal ialah sifar", field="old")
    return _ok("percent_change", v, (v["new"] - v["old"]) / abs(v["old"]) * 100, "pct")


def growth_rate(start, end, periods):
    """Kadar pertumbuhan setiap tempoh (kadar tumbuh kompaun): (akhir bahagi awal) kuasa (1 bahagi bilangan tempoh) tolak 1, sebagai peratus.
    Nilai awal dan bilangan tempoh mesti lebih daripada sifar."""
    v, bad = _prep("growth_rate", {"start": start, "end": end, "periods": periods})
    if bad:
        return bad
    if v["start"] == 0:
        return _fail("growth_rate", "zero_divide", MSG_ZERO + ": nilai awal ialah sifar", field="start")
    if v["periods"] == 0:
        return _fail("growth_rate", "zero_divide", MSG_ZERO + ": bilangan tempoh ialah sifar", field="periods")
    try:
        value = ((v["end"] / v["start"]) ** (1 / v["periods"]) - 1) * 100
    except (Overflow, InvalidOperation):
        return _fail("growth_rate", "impossible", "nilai terlalu besar atau tempoh terlalu kecil untuk dikira", field="periods")
    return _ok("growth_rate", v, value, "pct")


def difference(a, b, unit="number"):
    """Beza dua nilai: nilai kedua tolak nilai pertama (negatif jika kedua lebih kecil). Nilai bertanda diterima. `unit` menentukan format."""
    bad = _unit_ok("difference", unit)
    if bad:
        return bad
    v, bad = _prep("difference", {"a": a, "b": b})
    if bad:
        return bad
    return _ok("difference", v, v["b"] - v["a"], unit)


# Istilah dan takrif ringkas (kata sendiri). `fn` ialah fungsi; `level` mikro atau makro.
CALCS = {
    "gross_margin": {"fn": gross_margin, "level": "mikro", "term": "Margin kasar",
                     "definition": "Bahagian hasil jualan yang tinggal selepas kos berubah ditolak, dinyatakan sebagai peratus."},
    "unit_cost": {"fn": unit_cost, "level": "mikro", "term": "Kos seunit",
                  "definition": "Berapa ringgit kos untuk menghasilkan satu unit, iaitu jumlah kos dibahagi bilangan unit."},
    "breakeven_units": {"fn": breakeven_units, "level": "mikro", "term": "Titik pulang modal (unit)",
                        "definition": "Bilangan unit yang perlu dijual sebulan supaya untung kasar cukup menutup kos tetap."},
    "payback_months": {"fn": payback_months, "level": "mikro", "term": "Tempoh pulang modal",
                       "definition": "Berapa bulan untung bersih sebulan diperlukan untuk menampung semula modal permulaan."},
    "cost_share": {"fn": cost_share, "level": "mikro", "term": "Pecahan kos",
                   "definition": "Sebahagian kos berbanding jumlah kos, dinyatakan sebagai peratus."},
    "contribution_margin_unit": {"fn": contribution_margin_unit, "level": "mikro", "term": "Margin sumbangan seunit",
                                 "definition": "Wang yang tinggal daripada satu unit jualan selepas kos berubah seunit ditolak, untuk menutup kos tetap dan memberi untung."},
    "contribution_margin_ratio": {"fn": contribution_margin_ratio, "level": "mikro", "term": "Nisbah margin sumbangan",
                                  "definition": "Margin sumbangan seunit sebagai peratus harga jual."},
    "breakeven_sales_rm": {"fn": breakeven_sales_rm, "level": "mikro", "term": "Titik pulang modal (RM jualan)",
                           "definition": "Jumlah jualan dalam ringgit yang perlu dicapai sebulan supaya kos tetap tertutup."},
    "margin_of_safety": {"fn": margin_of_safety, "level": "mikro", "term": "Margin keselamatan",
                         "definition": "Berapa peratus jualan sebenar boleh jatuh sebelum bisnes mula rugi."},
    "target_profit_units": {"fn": target_profit_units, "level": "mikro", "term": "Unit untuk untung sasaran",
                            "definition": "Bilangan unit yang perlu dijual untuk menutup kos tetap dan mencapai untung yang disasarkan."},
    "markup_from_cost": {"fn": markup_from_cost, "level": "mikro", "term": "Markup",
                         "definition": "Berapa peratus harga jual melebihi kos, dikira atas kos."},
    "markup_margin_convert": {"fn": markup_margin_convert, "level": "mikro", "term": "Markup dan margin",
                              "definition": "Markup dikira atas kos, margin dikira atas harga jual; nilai yang sama nampak lebih kecil sebagai margin."},
    "cost_plus_price": {"fn": cost_plus_price, "level": "mikro", "term": "Harga kos tambah",
                        "definition": "Harga jual yang diperoleh dengan menambah peratus markup pada kos seunit."},
    "price_for_target_margin": {"fn": price_for_target_margin, "level": "mikro", "term": "Harga untuk margin sasaran",
                                "definition": "Harga jual yang diperlukan supaya margin atas harga mencapai peratus sasaran."},
    "cogs": {"fn": cogs, "level": "mikro", "term": "Kos barang dijual",
             "definition": "Kos stok yang sudah dijual dalam tempoh itu: stok awal tambah belian tolak stok akhir."},
    "total_by_type": {"fn": total_by_type, "level": "mikro", "term": "Jumlah kos mengikut jenis",
                      "definition": "Jumlah kos tetap atau kos berubah daripada senarai kos yang pengguna sendiri labelkan."},
    "net_profit": {"fn": net_profit, "level": "mikro", "term": "Untung bersih",
                  "definition": "Hasil selepas semua kos, susut nilai, faedah dan cukai berkait SST yang anda masukkan ditolak; negatif bermaksud rugi."},
    "profit_before_tax": {"fn": profit_before_tax, "level": "mikro", "term": "Untung sebelum cukai",
                  "definition": "Hasil selepas kos, susut nilai dan faedah ditolak dan pendapatan lain ditambah, sebelum cukai berkait SST; negatif bermaksud rugi."},
    "profit_after_tax": {"fn": profit_after_tax, "level": "mikro", "term": "Untung bersih",
                  "definition": "Untung sebelum cukai ditolak cukai berkait SST yang anda masukkan; negatif bermaksud rugi."},
    "working_capital_change": {"fn": working_capital_change, "level": "mikro", "term": "Perubahan modal kerja",
                  "definition": "Berapa tunai terikat (positif) atau terlepas (negatif) kerana penghutang, stok dan pemiutang berubah antara awal dan akhir tempoh."},
    "operating_cash_flow": {"fn": operating_cash_flow, "level": "mikro", "term": "Aliran tunai operasi",
                  "definition": "Tunai daripada kegiatan harian: untung bersih ditambah susut nilai (bukan keluar tunai) dan dilaraskan untuk perubahan modal kerja."},
    "investing_cash_flow": {"fn": investing_cash_flow, "level": "mikro", "term": "Aliran tunai pelaburan",
                  "definition": "Tunai keluar untuk membeli aset tetap dalam tempoh itu, ditulis sebagai angka negatif."},
    "financing_cash_flow": {"fn": financing_cash_flow, "level": "mikro", "term": "Aliran tunai pembiayaan",
                  "definition": "Tunai masuk atau keluar daripada pinjaman, modal tambahan dan ambilan atau dividen pemilik."},
    "cash_change": {"fn": cash_change, "level": "mikro", "term": "Perubahan tunai",
                  "definition": "Jumlah aliran tunai operasi, pelaburan dan pembiayaan dalam tempoh itu."},
    "closing_cash": {"fn": closing_cash, "level": "mikro", "term": "Tunai akhir",
                  "definition": "Tunai di awal tempoh ditambah perubahan tunai; negatif bermaksud kekurangan tunai."},
    "fixed_assets_closing": {"fn": fixed_assets_closing, "level": "mikro", "term": "Aset tetap bersih akhir",
                  "definition": "Aset tetap di awal tempoh ditambah belanja modal, ditolak susut nilai."},
    "loan_closing": {"fn": loan_closing, "level": "mikro", "term": "Baki pinjaman akhir",
                  "definition": "Baki pinjaman di awal tempoh ditambah pinjaman diterima, ditolak bayaran balik."},
    "loan_total": {"fn": loan_total, "level": "mikro", "term": "Jumlah pinjaman",
                  "definition": "Pinjaman yang jatuh tempo dalam 12 bulan ditambah pinjaman yang jatuh tempo selepas 12 bulan."},
    "loan_noncurrent_portion": {"fn": loan_noncurrent_portion, "level": "mikro", "term": "Pinjaman bukan semasa",
                  "definition": "Bahagian pinjaman yang jatuh tempo selepas 12 bulan: jumlah pinjaman ditolak bahagian semasa yang anda nyatakan."},
    "equity_closing": {"fn": equity_closing, "level": "mikro", "term": "Ekuiti akhir",
                  "definition": "Ekuiti di awal tempoh ditambah untung bersih dan modal tambahan, ditolak ambilan atau dividen pemilik."},
    "total_assets": {"fn": total_assets, "level": "mikro", "term": "Jumlah aset",
                  "definition": "Tunai, aset semasa lain (penghutang dan stok) dan aset tetap bersih dicampur."},
    "total_current_assets": {"fn": total_current_assets, "level": "mikro", "term": "Jumlah aset semasa",
                  "definition": "Tunai dan aset semasa lain (penghutang dan stok) dicampur."},
    "total_noncurrent_assets": {"fn": total_noncurrent_assets, "level": "mikro", "term": "Jumlah aset bukan semasa",
                  "definition": "Aset tetap bersih, iaitu aset jangka panjang yang bukan tunai atau stok."},
    "total_current_liabilities": {"fn": total_current_liabilities, "level": "mikro", "term": "Jumlah liabiliti semasa",
                  "definition": "Pemiutang dan pinjaman yang jatuh tempo dalam 12 bulan."},
    "total_noncurrent_liabilities": {"fn": total_noncurrent_liabilities, "level": "mikro", "term": "Jumlah liabiliti bukan semasa",
                  "definition": "Pinjaman yang jatuh tempo selepas 12 bulan."},
    "total_equity": {"fn": total_equity, "level": "mikro", "term": "Jumlah ekuiti",
                  "definition": "Bahagian pemilik dalam bisnes; negatif bermaksud defisit."},
    "total_liabilities": {"fn": total_liabilities, "level": "mikro", "term": "Jumlah liabiliti",
                  "definition": "Wang yang masih terhutang: pemiutang dan pinjaman."},
    "liabilities_and_equity": {"fn": liabilities_and_equity, "level": "mikro", "term": "Liabiliti tambah ekuiti",
                  "definition": "Sisi kanan kunci kira-kira: apa yang terhutang ditambah bahagian pemilik; mesti sama dengan jumlah aset."},
    "balance_check": {"fn": balance_check, "level": "mikro", "term": "Semakan imbangan",
                  "definition": "Jumlah aset mesti sama tepat dengan liabiliti tambah ekuiti; jika tidak, penyata ditolak dan angka tidak diteka."},
    "project_value": {"fn": project_value, "level": "mikro", "term": "Nilai tempoh seterusnya",
                  "definition": "Nilai asas dinaikkan atau diturunkan mengikut peratus pertumbuhan yang anda andaikan."},
    "percent_of": {"fn": percent_of, "level": "mikro", "term": "Peratus daripada nilai",
                  "definition": "Sebahagian daripada nilai asas mengikut peratus yang diberi, contoh kos barang dijual sebagai peratus hasil."},
    "average": {"fn": average, "level": "makro", "term": "Purata",
                "definition": "Jumlah beberapa nilai dibahagi bilangan nilai itu."},
    "percent_change": {"fn": percent_change, "level": "makro", "term": "Perubahan peratus",
                       "definition": "Berapa peratus nilai baharu naik atau turun berbanding nilai asal. Dengan asal negatif, perubahan dikira berbanding nilai mutlak asal."},
    "growth_rate": {"fn": growth_rate, "level": "makro", "term": "Kadar pertumbuhan",
                    "definition": "Purata kenaikan peratus bagi setiap tempoh antara nilai awal dan nilai akhir, dikira secara kompaun."},
    "difference": {"fn": difference, "level": "makro", "term": "Beza",
                   "definition": "Selisih antara dua nilai, nilai kedua tolak nilai pertama."},
}


def exists(key):
    return key in CALCS


def describe(key):
    """Pulang (istilah, takrif) bagi pengiraan; KeyError jika tiada."""
    c = CALCS[key]
    return c["term"], c["definition"]


def run(key, **kwargs):
    """Jalankan pengiraan mengikut nama. Nama tidak dikenali menaikkan KeyError (bukan hasil gagal), kerana ia silap kod, bukan input pengguna."""
    return CALCS[key]["fn"](**kwargs)
