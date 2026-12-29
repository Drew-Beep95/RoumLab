"""Spesifikasi format (dokumen 7 "Spesifikasi format dan pustaka pengiraan"), satu tempat. Setiap topik ada bahagian, medan, pengiraan yang dirujuk
(nama dalam `calc.CALCS`), jenis carta dan label; semuanya ditulis dalam kod ini, bukan oleh model. Pengiraan dipisahkan daripada format:
spesifikasi hanya menamakan pengiraan dan memetakan medan ke hujahnya; `resolve` memanggil `calc` dan menghasilkan struktur neutral
(baris dengan nilai dan paparan). Struktur itu tidak bergantung pada sembang, jadi pemapar lain (slaid, dashboard) boleh ditambah kemudian
tanpa mengubah spesifikasi atau pengiraan. Pemapar sembang: `render_chat.py`. Spesifikasi disahkan semasa import (`validate_spec`).

Jenis medan:
- input: nilai daripada pengguna atau data bersumber. `unit` ialah kunci dalam `mathbase.FORMATTERS`, atau "@unit" (ikut parameter `unit`).
  `signed` benar menerima nombor bertanda (untung bersih yang boleh rugi, nilai perbandingan); lalai tidak negatif.
- param: parameter tidak dipaparkan (hanya `unit`).
- calc: panggilan pengiraan; `args` memetakan nama hujah pengiraan kepada kunci medan input, param atau calc yang lebih awal dalam topik
  (hasilnya dipakai sebagai nilai; jika medan itu "Tiada data", hujah dianggap tiada). `consts` ialah hujah tetap (contoh arah penukaran).
  Hujah dalam `args` dan `consts` mesti sepadan tepat dengan hujah pengiraan. `required` benar bermakna
  kegagalan menggagalkan seluruh topik; jika tidak, baris itu dipaparkan sebagai "Tiada data" bersama sebabnya. `term` dan `definition`
  (pilihan) menggantikan istilah dan takrif daripada `calc.CALCS` bagi baris itu sahaja (contoh untung kasar yang memakai `difference`).
  `arg_labels` (pilihan) menamakan semula label hujah dalam mesej kegagalan supaya sepadan dengan medan topik (contoh harga, bukan hasil jualan).
- parts: senarai (nama, jumlah) dengan pengiraan bahagian (hujah `part` dan `total`) bagi setiap satu terhadap medan jumlah. Jika jumlah
  bahagian kurang daripada medan jumlah, nota neutral ditambah; jika lebih, nota amaran (`note_kind` "amaran").
- check: item senarai semak, benar, salah atau belum disemak.
- ref: ambil satu medan (input atau calc) topik lain (`topic`, `field`). Topik dirujuk diselesaikan dengan `values` yang SAMA, jadi medan input
  yang sama kunci tidak ditanya dua kali; input wajibnya yang tiada menggagalkan topik ini dengan medan dan mesej yang sama (satu soalan).
  Semasa import: topik dan medan dirujuk mesti wujud, TIADA kitaran rujukan, dan kunci input yang dikongsi mesti sama unit, tanda dan lalai.
  Input pilihan boleh ada `default` (Decimal dalam teks, contoh "0"): jika tiada, nilai itu dipakai dan baris diberi nota yang jelas.
- periods: ramalan berbilang tempoh. Setiap tempoh menyelesaikan topik `topic` (yang merujuk topik lain) dengan nilai yang diterbitkan kod:
  `start` (keadaan awal tempoh pertama daripada input), `steps` (pengiraan `calc` untuk menerbitkan input tempoh, contoh hasil bertumbuh),
  dan `next` (baris tempoh ini yang menjadi keadaan awal tempoh berikutnya). Kunci kira-kira akhir satu tempoh ialah awal tempoh seterusnya.
  Semua nilai tetap datang daripada input pengguna; bilangan tempoh dihadkan `limits.MAX_FORECAST_PERIODS`. `show` menamakan baris yang
  dipaparkan (topik, kunci) dan `change` baris yang diberi perubahan peratus tempoh pertama ke terakhir."""
import inspect
from . import calc, mathbase, style
from . import limits as L
from .disclaimer import DISCLAIMER

CHART_TYPES = ("bar", "pie")
KINDS = ("input", "param", "calc", "parts", "check", "ref", "periods")
VALUE_KINDS = ("input", "param", "calc", "ref")
NO_DATA = style.NO_DATA_LABEL


class SpecError(ValueError):
    """Spesifikasi format tidak sah (contoh pengiraan yang dirujuk tiada)."""


PARTS_SHORT_NOTE = "senarai bahagian belum meliputi seluruh kos"
PARTS_OVER_NOTE = "jumlah bahagian melebihi jumlah kos, jadi peratusan tidak boleh dipercayai"
PARTS_ARGS = {"part", "total"}


def _inp(key, label, unit, optional=False, signed=False, default=None):
    return {"kind": "input", "key": key, "label": label, "unit": unit, "optional": optional, "signed": signed, "default": default}


def _ref(key, label, topic, field):
    return {"kind": "ref", "key": key, "label": label, "topic": topic, "field": field}


def _zero(key, label):
    """Input RM pilihan yang dikira sifar (dengan nota jelas) jika pengguna tidak memasukkannya."""
    return _inp(key, label, "rm", True, default="0")


def _calc(key, label, name, args, required=False, consts=None, term=None, definition=None, arg_labels=None):
    return {"kind": "calc", "key": key, "label": label, "calc": name, "args": args, "required": required, "consts": consts or {},
            "term": term, "definition": definition, "arg_labels": arg_labels or {}}


TOPICS = {
    "margin": {
        "title": "Margin kasar",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("revenue", "Hasil jualan", "rm"), _inp("variable_cost", "Kos berubah", "rm")],
             "chart": {"type": "bar", "label": "Hasil jualan dan kos berubah", "series": ["revenue", "variable_cost"]}},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                {"kind": "calc", "key": "margin", "label": "Margin kasar", "calc": "gross_margin",
                 "args": {"revenue": "revenue", "variable_cost": "variable_cost"}, "required": True}]},
        ],
    },
    "breakeven": {
        "title": "Titik pulang modal",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("fixed_cost", "Kos tetap sebulan", "rm"), _inp("unit_price", "Harga jual seunit", "rm"),
                _inp("unit_cost", "Kos seunit", "rm"), _inp("startup_capital", "Modal permulaan", "rm", True),
                _inp("monthly_net_profit", "Untung bersih sebulan (negatif jika rugi)", "rm", True, signed=True)]},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                {"kind": "calc", "key": "breakeven", "label": "Titik pulang sebulan", "calc": "breakeven_units",
                 "args": {"fixed_cost": "fixed_cost", "unit_price": "unit_price", "unit_cost": "unit_cost"}, "required": True},
                {"kind": "calc", "key": "payback", "label": "Tempoh pulang modal", "calc": "payback_months",
                 "args": {"startup_capital": "startup_capital", "monthly_net_profit": "monthly_net_profit"}, "required": False}]},
        ],
    },
    "cost_breakdown": {
        "title": "Pecahan kos",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [_inp("total_cost", "Jumlah kos", "rm")]},
            {"id": "pecahan", "heading": "Pecahan setiap kos", "fields": [
                {"kind": "parts", "key": "parts", "label": "Kos", "total": "total_cost", "calc": "cost_share",
                 "name_label": "Jenis kos", "amount_label": "Jumlah", "share_label": "Bahagian"}],
             "chart": {"type": "pie", "label": "Pecahan kos", "series": ["parts"]}},
        ],
    },
    "comparison": {
        "title": "Perbandingan dua nilai",
        "sections": [
            {"id": "input", "heading": "Nilai yang dibandingkan", "fields": [
                {"kind": "param", "key": "unit"}, _inp("a", "Nilai pertama", "@unit", signed=True), _inp("b", "Nilai kedua", "@unit", signed=True)],
             "chart": {"type": "bar", "label": "Dua nilai yang dibandingkan", "series": ["a", "b"]}},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                {"kind": "calc", "key": "diff", "label": "Beza", "calc": "difference",
                 "args": {"a": "a", "b": "b", "unit": "unit"}, "required": True},
                {"kind": "calc", "key": "change", "label": "Perubahan peratus", "calc": "percent_change",
                 "args": {"old": "a", "new": "b"}, "required": False}]},
        ],
    },
    "contribution": {
        "title": "Margin sumbangan",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("price", "Harga jual seunit", "rm"), _inp("variable_cost_unit", "Kos berubah seunit", "rm")]},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                _calc("cm_unit", "Margin sumbangan seunit", "contribution_margin_unit",
                      {"price": "price", "variable_cost_unit": "variable_cost_unit"}, True),
                _calc("cm_ratio", "Nisbah margin sumbangan", "contribution_margin_ratio",
                      {"price": "price", "variable_cost_unit": "variable_cost_unit"})]},
        ],
    },
    "breakeven_rm": {
        "title": "Titik pulang modal dalam ringgit",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("fixed_cost", "Kos tetap sebulan", "rm"), _inp("price", "Harga jual seunit", "rm"),
                _inp("variable_cost_unit", "Kos berubah seunit", "rm"), _inp("actual_sales", "Jualan sebenar sebulan", "rm", True)]},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                _calc("cm_ratio", "Nisbah margin sumbangan", "contribution_margin_ratio",
                      {"price": "price", "variable_cost_unit": "variable_cost_unit"}, True),
                _calc("breakeven_sales", "Jualan untuk pulang modal sebulan", "breakeven_sales_rm",
                      {"fixed_cost": "fixed_cost", "cm_ratio": "cm_ratio"}, True),
                _calc("safety", "Margin keselamatan", "margin_of_safety",
                      {"actual_sales": "actual_sales", "breakeven_sales": "breakeven_sales"})]},
        ],
    },
    "pricing": {
        "title": "Harga, markup dan margin",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("cost", "Kos seunit", "rm"), _inp("price", "Harga jual seunit", "rm", True),
                _inp("markup_pct", "Markup yang dimahukan", "pct", True), _inp("margin_pct", "Margin sasaran", "pct", True)]},
            {"id": "semasa", "heading": "Harga semasa", "fields": [
                _calc("markup_now", "Markup semasa", "markup_from_cost", {"cost": "cost", "price": "price"}),
                _calc("margin_now", "Margin semasa", "gross_margin", {"revenue": "price", "variable_cost": "cost"},
                      arg_labels={"revenue": "harga jual seunit", "variable_cost": "kos seunit"})]},
            {"id": "tukar", "heading": "Markup lawan margin", "fields": [
                _calc("margin_of_markup", "Margin bagi markup itu", "markup_margin_convert", {"value": "markup_pct"},
                      consts={"direction": "markup_to_margin"}),
                _calc("markup_of_margin", "Markup bagi margin itu", "markup_margin_convert", {"value": "margin_pct"},
                      consts={"direction": "margin_to_markup"})]},
            {"id": "cadangan", "heading": "Harga yang dikira", "fields": [
                _calc("cost_plus", "Harga kos tambah", "cost_plus_price", {"cost": "cost", "markup_pct": "markup_pct"}),
                _calc("target_price", "Harga untuk margin sasaran", "price_for_target_margin", {"cost": "cost", "margin_pct": "margin_pct"})]},
        ],
    },
    "cogs": {
        "title": "Kos barang dijual",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("opening_stock", "Stok awal", "rm"), _inp("purchases", "Belian dalam tempoh", "rm"), _inp("closing_stock", "Stok akhir", "rm")]},
            {"id": "hasil", "heading": "Hasil pengiraan", "fields": [
                _calc("cogs", "Kos barang dijual", "cogs",
                      {"opening_stock": "opening_stock", "purchases": "purchases", "closing_stock": "closing_stock"}, True)]},
        ],
    },
    "income_statement": {
        "title": "Penyata untung rugi ringkas",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("revenue", "Hasil", "rm"), _inp("cost_of_goods", "Kos barang dijual", "rm"), _inp("operating_cost", "Kos operasi", "rm")]},
            {"id": "hasil", "heading": "Penyata (belum termasuk cukai dan SST)", "fields": [
                _calc("gross_profit", "Untung kasar", "difference", {"a": "cost_of_goods", "b": "revenue"}, True, {"unit": "rm"},
                      term="Untung kasar", definition="Hasil tolak kos barang dijual, sebelum kos operasi."),
                _calc("net_profit", "Untung bersih (belum termasuk cukai dan SST)", "difference",
                      {"a": "operating_cost", "b": "gross_profit"}, True, {"unit": "rm"},
                      term="Untung bersih", definition="Untung kasar tolak kos operasi; negatif bermaksud rugi."),
                _calc("total_cost", "Jumlah semua kos", "difference", {"a": "net_profit", "b": "revenue"}, True, {"unit": "rm"},
                      term="Jumlah semua kos", definition="Kos barang dijual tambah kos operasi, iaitu hasil tolak untung bersih."),
                _calc("gross_margin", "Margin untung kasar", "gross_margin", {"revenue": "revenue", "variable_cost": "cost_of_goods"},
                      term="Margin untung kasar", definition="Untung kasar sebagai peratus hasil.",
                      arg_labels={"revenue": "hasil", "variable_cost": "kos barang dijual"}),
                _calc("net_margin", "Margin bersih", "gross_margin", {"revenue": "revenue", "variable_cost": "total_cost"},
                      term="Margin bersih", definition="Untung bersih sebagai peratus hasil, selepas semua kos ditolak.",
                      arg_labels={"revenue": "hasil", "variable_cost": "jumlah semua kos"})]},
        ],
    },
    "penyata_untung_rugi_berpaut": {
        "title": "Penyata untung rugi berpaut",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("revenue", "Hasil", "rm"), _inp("cost_of_goods", "Kos barang dijual", "rm"), _inp("operating_cost", "Kos operasi", "rm"),
                _inp("depreciation", "Susut nilai", "rm"), _inp("interest", "Faedah", "rm"),
                _zero("other_income", "Pendapatan lain"),
                _zero("tax", "Cukai berkait SST (jumlah yang anda masukkan sendiri)")]},
            {"id": "hasil", "heading": "Penyata (belum termasuk cukai dan SST melainkan anda memasukkannya)", "fields": [
                _calc("gross_profit", "Untung kasar", "difference", {"a": "cost_of_goods", "b": "revenue"}, True, {"unit": "rm"},
                      term="Untung kasar", definition="Hasil tolak kos barang dijual, sebelum kos operasi."),
                _calc("profit_before_tax", "Untung sebelum cukai (selepas susut nilai dan faedah, sebelum cukai berkait SST)", "profit_before_tax",
                      {"revenue": "revenue", "cost_of_goods": "cost_of_goods", "operating_cost": "operating_cost",
                       "depreciation": "depreciation", "interest": "interest", "other_income": "other_income"}, True),
                _calc("net_profit", "Untung bersih (belum termasuk cukai dan SST melainkan anda masukkan)", "profit_after_tax",
                      {"profit_before_tax": "profit_before_tax", "tax": "tax"}, True)]},
        ],
    },
    "aliran_tunai": {
        "title": "Aliran tunai (kaedah tidak langsung)",
        "sections": [
            {"id": "input", "heading": "Nilai yang dipakai", "fields": [
                _inp("cash_open", "Tunai awal (negatif jika overdraf)", "rm", signed=True),
                _inp("oca_open", "Aset semasa lain awal (penghutang dan stok)", "rm"), _inp("oca_close", "Aset semasa lain akhir", "rm"),
                _inp("payables_open", "Pemiutang awal", "rm"), _inp("payables_close", "Pemiutang akhir", "rm"),
                _inp("capex", "Belanja modal", "rm"), _zero("loan_received", "Pinjaman diterima"), _zero("loan_repaid", "Bayaran balik pinjaman"),
                _zero("equity_added", "Modal tambahan"), _zero("drawings", "Ambilan atau dividen pemilik")]},
            {"id": "penyata", "heading": "Daripada penyata untung rugi", "fields": [
                _ref("net_profit", "Untung bersih", "penyata_untung_rugi_berpaut", "net_profit"),
                _ref("depreciation", "Susut nilai", "penyata_untung_rugi_berpaut", "depreciation")]},
            {"id": "hasil", "heading": "Aliran tunai", "fields": [
                _calc("wc_change", "Perubahan modal kerja (negatif melepaskan tunai)", "working_capital_change",
                      {"opening_other_assets": "oca_open", "closing_other_assets": "oca_close", "opening_payables": "payables_open",
                       "closing_payables": "payables_close"}, True),
                _calc("operating_cf", "Aliran tunai operasi", "operating_cash_flow",
                      {"net_profit": "net_profit", "depreciation": "depreciation", "wc_change": "wc_change"}, True),
                _calc("investing_cf", "Aliran tunai pelaburan", "investing_cash_flow", {"capex": "capex"}, True),
                _calc("financing_cf", "Aliran tunai pembiayaan", "financing_cash_flow",
                      {"loan_received": "loan_received", "loan_repaid": "loan_repaid", "equity_added": "equity_added", "drawings": "drawings"}, True),
                _calc("cash_change", "Perubahan tunai", "cash_change",
                      {"operating": "operating_cf", "investing": "investing_cf", "financing": "financing_cf"}, True),
                _calc("closing_cash", "Tunai akhir", "closing_cash", {"opening_cash": "cash_open", "cash_change": "cash_change"}, True)]},
        ],
    },
    "kunci_kira_kira": {
        "title": "Kunci kira-kira berpaut",
        "sections": [
            {"id": "awal", "heading": "Kunci kira-kira awal (mesti seimbang)", "fields": [
                _inp("cash_open", "Tunai awal (negatif jika overdraf)", "rm", signed=True),
                _inp("oca_open", "Aset semasa lain awal (penghutang dan stok)", "rm"), _inp("fa_open", "Aset tetap bersih awal", "rm"),
                _inp("payables_open", "Pemiutang awal", "rm"),
                _inp("loan_open_cur", "Pinjaman awal, bahagian jatuh tempo dalam setahun", "rm"),
                _inp("loan_open_nc", "Pinjaman awal, bahagian jatuh tempo selepas setahun", "rm"),
                _inp("equity_open", "Ekuiti awal (negatif jika defisit)", "rm", signed=True),
                _calc("loan_open", "Jumlah pinjaman awal", "loan_total", {"current_loans": "loan_open_cur", "noncurrent_loans": "loan_open_nc"}, True),
                _calc("ca_open", "Jumlah aset semasa awal", "total_current_assets", {"cash": "cash_open", "other_assets": "oca_open"}, True),
                _calc("nca_open", "Jumlah aset bukan semasa awal", "total_noncurrent_assets", {"fixed_assets": "fa_open"}, True),
                _calc("cl_open", "Jumlah liabiliti semasa awal", "total_current_liabilities",
                      {"payables": "payables_open", "current_loans": "loan_open_cur"}, True),
                _calc("ncl_open", "Jumlah liabiliti bukan semasa awal", "total_noncurrent_liabilities", {"noncurrent_loans": "loan_open_nc"}, True),
                _calc("eq_open", "Jumlah ekuiti awal", "total_equity", {"equity": "equity_open"}, True),
                _calc("assets_open", "Jumlah aset awal", "total_assets", {"cash": "cash_open", "other_assets": "oca_open", "fixed_assets": "fa_open"}, True),
                _calc("liab_open", "Jumlah liabiliti awal", "total_liabilities", {"payables": "payables_open", "loans": "loan_open"}, True),
                _calc("balance_open", "Semakan imbangan awal (beza aset dan liabiliti tambah ekuiti)", "balance_check",
                      {"assets": "assets_open", "liabilities": "liab_open", "equity": "equity_open"}, True)]},
            {"id": "penyata", "heading": "Daripada penyata untung rugi dan aliran tunai", "fields": [
                _ref("net_profit", "Untung bersih", "penyata_untung_rugi_berpaut", "net_profit"),
                _ref("depreciation", "Susut nilai", "penyata_untung_rugi_berpaut", "depreciation"),
                _ref("oca_close", "Aset semasa lain akhir", "aliran_tunai", "oca_close"),
                _ref("payables_close", "Pemiutang akhir", "aliran_tunai", "payables_close"),
                _ref("capex", "Belanja modal", "aliran_tunai", "capex"), _ref("loan_received", "Pinjaman diterima", "aliran_tunai", "loan_received"),
                _ref("loan_repaid", "Bayaran balik pinjaman", "aliran_tunai", "loan_repaid"),
                _ref("equity_added", "Modal tambahan", "aliran_tunai", "equity_added"),
                _ref("drawings", "Ambilan atau dividen pemilik", "aliran_tunai", "drawings"),
                _ref("closing_cash", "Tunai akhir", "aliran_tunai", "closing_cash")]},
            {"id": "akhir", "heading": "Kunci kira-kira akhir", "fields": [
                _zero("loan_cur_close", "Pinjaman akhir, bahagian jatuh tempo dalam setahun (diandaikan sifar jika tidak dimasukkan)"),
                _calc("fa_close", "Aset tetap bersih akhir", "fixed_assets_closing", {"opening": "fa_open", "capex": "capex", "depreciation": "depreciation"}, True),
                _calc("loan_close", "Pinjaman akhir", "loan_closing", {"opening": "loan_open", "received": "loan_received", "repaid": "loan_repaid"}, True),
                _calc("loan_nc_close", "Pinjaman akhir, bahagian jatuh tempo selepas setahun", "loan_noncurrent_portion",
                      {"loans": "loan_close", "current_loans": "loan_cur_close"}, True),
                _calc("equity_close", "Ekuiti akhir", "equity_closing",
                      {"opening": "equity_open", "net_profit": "net_profit", "equity_added": "equity_added", "drawings": "drawings"}, True),
                _calc("ca_close", "Jumlah aset semasa akhir", "total_current_assets", {"cash": "closing_cash", "other_assets": "oca_close"}, True),
                _calc("nca_close", "Jumlah aset bukan semasa akhir", "total_noncurrent_assets", {"fixed_assets": "fa_close"}, True),
                _calc("cl_close", "Jumlah liabiliti semasa akhir", "total_current_liabilities",
                      {"payables": "payables_close", "current_loans": "loan_cur_close"}, True),
                _calc("ncl_close", "Jumlah liabiliti bukan semasa akhir", "total_noncurrent_liabilities", {"noncurrent_loans": "loan_nc_close"}, True),
                _calc("eq_close", "Jumlah ekuiti akhir", "total_equity", {"equity": "equity_close"}, True),
                _calc("assets_close", "Jumlah aset akhir", "total_assets", {"cash": "closing_cash", "other_assets": "oca_close", "fixed_assets": "fa_close"}, True),
                _calc("liab_close", "Jumlah liabiliti akhir", "total_liabilities", {"payables": "payables_close", "loans": "loan_close"}, True),
                _calc("le_close", "Liabiliti tambah ekuiti akhir", "liabilities_and_equity", {"liabilities": "liab_close", "equity": "equity_close"}, True),
                _calc("balance_close", "Semakan imbangan akhir (beza)", "balance_check",
                      {"assets": "assets_close", "liabilities": "liab_close", "equity": "equity_close"}, True)]},
        ],
    },
    "ramalan": {
        "title": "Ramalan berbilang tempoh",
        "sections": [
            {"id": "andaian", "heading": "Andaian anda (bukan jangkaan)", "fields": [
                _inp("periods", "Bilangan tempoh", "units"), _inp("base_revenue", "Hasil tempoh terkini (asas ramalan)", "rm"),
                _inp("growth_pct", "Pertumbuhan hasil setiap tempoh (negatif jika turun)", "pct", signed=True),
                _inp("cogs_pct", "Kos barang dijual sebagai peratus hasil", "pct"),
                _inp("oca_pct", "Aset semasa lain akhir sebagai peratus hasil", "pct"),
                _inp("payables_pct", "Pemiutang akhir sebagai peratus kos barang dijual", "pct"),
                _inp("operating_cost", "Kos operasi setiap tempoh", "rm"), _inp("depreciation", "Susut nilai setiap tempoh", "rm"),
                _inp("interest", "Faedah setiap tempoh", "rm"), _inp("capex", "Belanja modal setiap tempoh", "rm"),
                _zero("other_income", "Pendapatan lain setiap tempoh"),
                _zero("tax", "Cukai berkait SST setiap tempoh (jumlah yang anda masukkan sendiri)"),
                _zero("loan_cur_close", "Pinjaman akhir setiap tempoh, bahagian jatuh tempo dalam setahun (diandaikan sifar jika tidak dimasukkan)"),
                _zero("loan_received", "Pinjaman diterima setiap tempoh"), _zero("loan_repaid", "Bayaran balik pinjaman setiap tempoh"),
                _zero("equity_added", "Modal tambahan setiap tempoh"), _zero("drawings", "Ambilan atau dividen pemilik setiap tempoh")]},
            {"id": "awal", "heading": "Kunci kira-kira awal tempoh pertama (mesti seimbang)", "fields": [
                _inp("cash_open", "Tunai awal (negatif jika overdraf)", "rm", signed=True),
                _inp("oca_open", "Aset semasa lain awal (penghutang dan stok)", "rm"), _inp("fa_open", "Aset tetap bersih awal", "rm"),
                _inp("payables_open", "Pemiutang awal", "rm"),
                _inp("loan_open_cur", "Pinjaman awal, bahagian jatuh tempo dalam setahun", "rm"),
                _inp("loan_open_nc", "Pinjaman awal, bahagian jatuh tempo selepas setahun", "rm"),
                _inp("equity_open", "Ekuiti awal (negatif jika defisit)", "rm", signed=True)]},
            {"id": "jadual", "heading": "Ramalan berasaskan andaian anda, bukan jangkaan (belum termasuk cukai dan SST melainkan anda memasukkannya)", "fields": [
                {"kind": "periods", "key": "jadual", "label": "Ramalan setiap tempoh", "topic": "kunci_kira_kira", "count": "periods",
                 "start": {"prev_revenue": "base_revenue"},
                 "steps": [
                     {"into": "revenue", "calc": "project_value", "args": {"base": "prev_revenue", "growth_pct": "growth_pct"}},
                     {"into": "cost_of_goods", "calc": "percent_of", "args": {"base": "revenue", "pct": "cogs_pct"}},
                     {"into": "oca_close", "calc": "percent_of", "args": {"base": "revenue", "pct": "oca_pct"}},
                     {"into": "payables_close", "calc": "percent_of", "args": {"base": "cost_of_goods", "pct": "payables_pct"}}],
                 "next": {"prev_revenue": "revenue", "cash_open": "closing_cash", "oca_open": "oca_close", "fa_open": "fa_close",
                          "payables_open": "payables_close", "loan_open_cur": "loan_cur_close", "loan_open_nc": "loan_nc_close",
                          "equity_open": "equity_close"},
                 "show": [("penyata_untung_rugi_berpaut", "revenue"), ("penyata_untung_rugi_berpaut", "net_profit"),
                          ("aliran_tunai", "wc_change"), ("aliran_tunai", "operating_cf"), ("aliran_tunai", "investing_cf"),
                          ("aliran_tunai", "financing_cf"), ("aliran_tunai", "cash_change"), ("aliran_tunai", "closing_cash"),
                          ("kunci_kira_kira", "assets_close"), ("kunci_kira_kira", "liab_close"), ("kunci_kira_kira", "equity_close"),
                          ("kunci_kira_kira", "balance_close")],
                 "opening_check": "balance_open",
                 "negative_notes": {"closing_cash": "tunai negatif dalam tempoh %s (overdraf atau kekurangan)",
                                    "equity_close": "ekuiti negatif dalam tempoh %s (defisit)"},
                 "change": ["revenue", "net_profit", "closing_cash"], "change_label": "Perubahan peratus tempoh pertama ke terakhir"}]},
        ],
    },
    "checklist": {
        "title": "Senarai semak input pengiraan",
        "sections": [
            {"id": "semak", "heading": "Semak sebelum mengira", "fields": [
                {"kind": "check", "key": "price", "label": "Harga jual seunit sudah ada"},
                {"kind": "check", "key": "cost", "label": "Kos seunit sudah ada"},
                {"kind": "check", "key": "sales", "label": "Anggaran bilangan jualan sudah ada"},
                {"kind": "check", "key": "fixed", "label": "Kos tetap sebulan sudah dimasukkan"},
                {"kind": "check", "key": "capital", "label": "Modal permulaan sudah dimasukkan"},
                {"kind": "check", "key": "tax", "label": "Cukai, SST dan kos pemasaran sudah dinyatakan sama ada termasuk atau tidak"}]},
        ],
    },
}


def _fields(topic):
    for sec in topic["sections"]:
        for f in sec["fields"]:
            yield f


def validate_spec(topics):
    """Sahkan spesifikasi: jenis medan sah, kunci medan unik dalam topik, setiap pengiraan yang dirujuk wujud dalam `calc` dengan hujah yang
    betul, rujukan medan wujud, jenis carta sah, dan label tiada tanda sengkang. Menaikkan SpecError pada kesilapan pertama."""
    for tk, topic in topics.items():
        if not topic.get("title") or not topic.get("sections"):
            raise SpecError("%s: tajuk dan bahagian diperlukan" % tk)
        keys = {}
        order = {}
        for f in _fields(topic):
            if f.get("kind") not in KINDS:
                raise SpecError("%s: jenis medan tidak dikenali: %r" % (tk, f.get("kind")))
            if not f.get("key") or f["key"] in keys:
                raise SpecError("%s: kunci medan hilang atau berganda: %r" % (tk, f.get("key")))
            keys[f["key"]] = f
            order[f["key"]] = len(order)
        for sec in topic["sections"]:
            if not sec.get("heading") or not sec.get("id"):
                raise SpecError("%s: bahagian tanpa id atau tajuk" % tk)
        texts = [topic["title"]] + [s["heading"] for s in topic["sections"]]
        for f in keys.values():
            texts += [str(f[x]) for x in ("label", "name_label", "amount_label", "share_label") if x in f]
        for sec in topic["sections"]:
            if sec.get("chart"):
                texts.append(sec["chart"]["label"])
        for t in texts:
            if style.has_dash(t):
                raise SpecError("%s: label mengandungi tanda sengkang: %r" % (tk, t))
        for f in keys.values():
            if f["kind"] in ("calc", "parts"):
                if not calc.exists(f["calc"]):
                    raise SpecError("%s: pengiraan tiada dalam calc: %r" % (tk, f["calc"]))
            if f["kind"] == "calc":
                params = inspect.signature(calc.CALCS[f["calc"]]["fn"]).parameters
                consts = f.get("consts", {})
                if set(f["args"]) & set(consts) or set(f["args"]) | set(consts) != set(params):
                    raise SpecError("%s: hujah %r tidak sepadan dengan %s%s" % (tk, sorted(set(f["args"]) | set(consts)), f["calc"], sorted(params)))
                if not set(f.get("arg_labels", {})) <= set(f["args"]):
                    raise SpecError("%s: arg_labels merujuk hujah yang tiada dalam %s" % (tk, f["calc"]))
                for ref in f["args"].values():
                    kind = keys.get(ref, {}).get("kind")
                    if kind not in VALUE_KINDS or (kind in ("calc", "ref") and order[ref] >= order[f["key"]]):
                        raise SpecError("%s: hujah merujuk medan input, param atau calc terdahulu yang tiada: %r" % (tk, ref))
            elif f["kind"] == "parts":
                if set(inspect.signature(calc.CALCS[f["calc"]]["fn"]).parameters) != PARTS_ARGS:
                    raise SpecError("%s: pengiraan parts mesti ada hujah part dan total sahaja: %r" % (tk, f["calc"]))
                if keys.get(f["total"], {}).get("kind") != "input":
                    raise SpecError("%s: jumlah merujuk medan input yang tiada: %r" % (tk, f["total"]))
            elif f["kind"] == "ref":
                _check_ref(tk, f, topics)
            elif f["kind"] == "periods":
                _check_periods(tk, f, topics, keys)
            elif f["kind"] == "input":
                if f["unit"] != "@unit" and f["unit"] not in mathbase.FORMATTERS:
                    raise SpecError("%s: unit tidak dikenali: %r" % (tk, f["unit"]))
                if f.get("default") is not None and (not f["optional"] or mathbase.to_decimal(f["default"], signed=f.get("signed", False)) is None):
                    raise SpecError("%s: lalai hanya untuk input pilihan dan mesti nombor sah: %r" % (tk, f["key"]))
                if f["unit"] == "@unit" and keys.get("unit", {}).get("kind") != "param":
                    raise SpecError("%s: unit @unit memerlukan medan param unit" % tk)
        for sec in topic["sections"]:
            ch = sec.get("chart")
            if ch:
                if ch.get("type") not in CHART_TYPES or not ch.get("label") or not ch.get("series"):
                    raise SpecError("%s: carta tidak sah" % tk)
                for s in ch["series"]:
                    if s not in keys or keys[s]["kind"] not in ("input", "calc", "parts", "ref"):
                        raise SpecError("%s: siri carta merujuk medan yang tiada: %r" % (tk, s))
    _check_links(topics)
    return True


def _links(topic):
    """Topik yang dirujuk oleh topik ini (melalui medan ref dan periods), mengikut susunan."""
    return [f["topic"] for f in _fields(topic) if f["kind"] in ("ref", "periods")]


def _check_ref(tk, f, topics):
    target = topics.get(f.get("topic"))
    if target is None:
        raise SpecError("%s: topik dirujuk tiada: %r" % (tk, f.get("topic")))
    if f.get("field") not in {x["key"]: x for x in _fields(target)} or {x["key"]: x for x in _fields(target)}[f["field"]]["kind"] not in ("input", "calc", "ref"):
        raise SpecError("%s: medan dirujuk tiada atau bukan input atau calc dalam %s: %r" % (tk, f["topic"], f.get("field")))


def _closure(topics, tk, seen=None):
    """Semua topik yang dicapai daripada `tk` melalui rujukan, termasuk `tk`."""
    seen = [] if seen is None else seen
    if tk not in seen:
        seen.append(tk)
        for t in _links(topics[tk]):
            _closure(topics, t, seen)
    return seen


def _check_links(topics):
    """Tiada kitaran rujukan antara topik, dan kunci input yang dikongsi merentas topik berpaut mesti sama unit, tanda, pilihan dan lalai
    (nilainya satu sahaja, jadi ditanya sekali)."""
    state = {}

    def visit(tk, path):
        if state.get(tk) == 2:
            return
        if state.get(tk) == 1:
            raise SpecError("kitaran rujukan antara topik: %s" % " > ".join(path[path.index(tk):] + [tk]))
        state[tk] = 1
        for t in _links(topics[tk]):
            if t not in topics:
                raise SpecError("%s: topik dirujuk tiada: %r" % (tk, t))
            visit(t, path + [tk])
        state[tk] = 2
    for tk in topics:
        visit(tk, [])
    for tk in topics:
        seen = {}
        for t in _closure(topics, tk):
            for f in _fields(topics[t]):
                if f["kind"] == "input":
                    sig = (f["unit"], bool(f.get("signed")), bool(f["optional"]), f.get("default"))
                    if seen.setdefault(f["key"], (sig, t))[0] != sig:
                        raise SpecError("%s: kunci input %r dikongsi oleh %s dan %s tetapi unit, tanda, pilihan atau lalai berbeza"
                                        % (tk, f["key"], seen[f["key"]][1], t))


def _check_periods(tk, f, topics, keys):
    target = topics.get(f.get("topic"))
    if target is None:
        raise SpecError("%s: topik ramalan tiada: %r" % (tk, f.get("topic")))
    if keys.get(f.get("count"), {}).get("kind") != "input":
        raise SpecError("%s: bilangan tempoh mesti merujuk medan input: %r" % (tk, f.get("count")))
    known = {k for k, x in keys.items() if x["kind"] == "input"} | set(f["start"])
    for k, src in f["start"].items():
        if src not in keys or keys[src]["kind"] != "input":
            raise SpecError("%s: keadaan awal merujuk input yang tiada: %r" % (tk, src))
    for st in f["steps"]:
        if not calc.exists(st["calc"]) or set(inspect.signature(calc.CALCS[st["calc"]]["fn"]).parameters) != set(st["args"]):
            raise SpecError("%s: langkah ramalan tidak sepadan dengan pengiraan: %r" % (tk, st.get("calc")))
        if not set(st["args"].values()) <= known:
            raise SpecError("%s: langkah ramalan merujuk nilai yang tiada: %r" % (tk, st["into"]))
        known.add(st["into"])
    rows = {}
    for t in _closure(topics, f["topic"]):
        for x in _fields(topics[t]):
            rows.setdefault(t, set()).add(x["key"])
            if x["kind"] == "input" and not x["optional"] and x["key"] not in known:
                raise SpecError("%s: input wajib %r bagi %s tidak diberi oleh ramalan" % (tk, x["key"], t))
    for sk, rk in f["next"].items():
        if sk not in f["start"] and sk not in known:
            raise SpecError("%s: keadaan seterusnya tiada: %r" % (tk, sk))
        if rk not in rows[f["topic"]] and rk not in known:
            raise SpecError("%s: baris keadaan seterusnya tiada: %r" % (tk, rk))
    shown = [k for _, k in f["show"]]
    if len(set(shown)) != len(shown) or not set(f["change"]) <= set(shown):
        raise SpecError("%s: baris paparan berganda atau perubahan merujuk baris yang tidak dipaparkan" % tk)
    for t, k in f["show"]:
        if k not in rows.get(t, ()):
            raise SpecError("%s: baris paparan tiada: %s.%s" % (tk, t, k))
    if f["opening_check"] not in rows[f["topic"]] or not set(f["negative_notes"]) <= set(shown) or any(style.has_dash(x) for x in f["negative_notes"].values()):
        raise SpecError("%s: semakan imbangan awal atau catatan negatif tidak sah" % tk)
    if style.has_dash(f["change_label"]):
        raise SpecError("%s: label mengandungi tanda sengkang: %r" % (tk, f["change_label"]))


validate_spec(TOPICS)


def linked_closure(topic_key):
    """Topik yang dicapai daripada `topic_key` melalui rujukan, tanpa `topic_key` sendiri."""
    return _closure(TOPICS, topic_key)[1:]


def input_fields(topic_key):
    """Medan input yang pengguna beri bagi topik, tanpa pendua kunci, dengan topik yang dirujuk dahulu (penyata, aliran tunai, kunci kira-kira).
    Topik dengan medan periods hanya memakai input sendiri: nilai lain diterbitkan kod bagi setiap tempoh."""
    topic = TOPICS[topic_key]
    own = [f for f in _fields(topic) if f["kind"] == "input"]
    if any(f["kind"] == "periods" for f in _fields(topic)):
        return own
    out, seen, done = [], set(), set()

    def visit(tk):
        if tk in done:
            return
        done.add(tk)
        for t in _links(TOPICS[tk]):
            visit(t)
        for f in _fields(TOPICS[tk]):
            if f["kind"] == "input" and f["key"] not in seen:
                seen.add(f["key"])
                out.append(f)
    visit(topic_key)
    return out


def _hard(topic, code, message, field, at=None):
    return {"ok": False, "topic": topic, "code": code, "message": message, "field": field, "at": at}


def resolve(topic_key, values):
    """Hasilkan struktur neutral bagi topik: panggil `calc` dan kumpulkan baris. `values` ialah dict kunci medan kepada nilai mentah.
    Pulang {"ok": True, "topic", "title", "sections", "disclaimer"} atau {"ok": False, "code", "message", "field"} jika input wajib tiada atau
    tidak sah atau pengiraan wajib gagal. Tiada apa-apa dikira atau direka bagi input yang hilang."""
    return _resolve_topic(topic_key, values or {}, {})


def _flat(resolved):
    return {r["key"]: r for sec in resolved["sections"] for r in sec["rows"]}


def _resolve_topic(topic_key, values, memo):
    """Selesaikan satu topik; `memo` menyimpan topik yang sudah selesai dengan `values` yang sama supaya rujukan berulang tidak dikira semula."""
    if topic_key in memo:
        return memo[topic_key]
    memo[topic_key] = _resolve_new(topic_key, values, memo)
    return memo[topic_key]


def _resolve_new(topic_key, values, memo):
    topic = TOPICS[topic_key]  # KeyError jika topik tiada: silap kod
    unit_param = values.get("unit", "number")
    if unit_param not in mathbase.FORMATTERS:
        return _hard(topic_key, "invalid", "unit tidak dikenali", "unit")
    rows = {}
    out_sections = []
    for sec in topic["sections"]:
        out = []
        for f in sec["fields"]:
            row = _resolve_field(topic_key, f, values, unit_param, rows, memo)
            if row.get("hard"):
                return row["hard"]
            if row["kind"] != "param":
                out.append(row)
            rows[f["key"]] = row
        out_sections.append({"id": sec["id"], "heading": sec["heading"], "rows": out})
    for sec, spec_sec in zip(out_sections, topic["sections"]):
        sec["chart"] = _resolve_chart(spec_sec.get("chart"), rows)
    return {"ok": True, "topic": topic_key, "title": topic["title"], "sections": out_sections, "disclaimer": DISCLAIMER}


def _row(f, **kw):
    r = {"kind": f["kind"], "key": f["key"], "label": f.get("label"), "status": "ok", "display": None, "value": None,
         "calc": None, "term": None, "definition": None, "note": None, "note_kind": None}
    r.update(kw)
    return r


def _resolve_field(tk, f, values, unit_param, rows, memo):
    kind, key = f["kind"], f["key"]
    if kind == "param":
        return {"kind": "param", "key": key, "value": unit_param}
    if kind == "input":
        unit = unit_param if f["unit"] == "@unit" else f["unit"]
        raw = values.get(key)
        if raw is None and f.get("default") is not None:
            d = mathbase.to_decimal(f["default"], signed=f.get("signed", False))
            shown = mathbase.FORMATTERS[unit](d)
            return _row(f, value=d, display=shown, note="tidak dimasukkan, dikira %s" % shown)
        if raw is None and f["optional"]:
            return _row(f, status="tiada_data", display=NO_DATA)
        signed = f.get("signed", False)
        d = mathbase.to_decimal(raw, signed=signed)
        if d is None:
            code = "missing" if raw is None else "invalid"
            bad = "nilai mesti nombor: " if signed else "nilai mesti nombor sifar atau lebih: "
            return {"hard": _hard(tk, code, ("input wajib tiada: " if raw is None else bad) + f["label"], key)}
        try:
            return _row(f, value=d, display=mathbase.FORMATTERS[unit](d))
        except mathbase.MathLimit:
            return {"hard": _hard(tk, "impossible", calc.MSG_TOO_BIG + ": " + f["label"], key)}
    if kind == "calc":
        args = {a: (unit_param if rows[ref]["kind"] == "param" else rows[ref]["value"]) for a, ref in f["args"].items()}
        args.update(f.get("consts", {}))
        res = calc.run(f["calc"], **args)
        term, definition = calc.describe(f["calc"])
        term, definition = f.get("term") or term, f.get("definition") or definition
        if not res["ok"]:
            old, new = calc.LABELS.get(res.get("field")), f.get("arg_labels", {}).get(res.get("field"))
            if old and new:
                res = dict(res, message=res["message"].replace(old, new))
        if res["ok"]:
            return _row(f, value=res["value"], display=res["display"], calc=f["calc"], term=term, definition=definition)
        if f["required"]:
            return {"hard": _hard(tk, res["code"], res["message"], res.get("field"), key)}
        return _row(f, status="tiada_data", display=NO_DATA, calc=f["calc"], term=term, definition=definition, note=res["message"])
    if kind == "parts":
        return _resolve_parts(tk, f, values, rows)
    if kind == "ref":
        got = _resolve_topic(f["topic"], values, memo)
        if not got["ok"]:
            return {"hard": got}
        src = _flat(got)[f["field"]]
        return dict(src, key=f["key"], label=f["label"])
    if kind == "periods":
        return _resolve_periods(tk, f, rows)
    state = values.get(key)  # check
    if state is not None and not isinstance(state, bool):
        return {"hard": _hard(tk, "invalid", "item senarai semak mesti benar atau salah: " + f["label"], key)}
    return _row(f, value=state, status="ok" if state is not None else "belum_disemak",
                display={True: "[x]", False: "[ ]", None: "belum disemak"}[state])


def _resolve_parts(tk, f, values, rows):
    parts = values.get(f["key"])
    if not isinstance(parts, (list, tuple)) or not parts:
        return {"hard": _hard(tk, "missing", "input wajib tiada: " + f["label"], f["key"])}
    total = rows[f["total"]]["value"]
    term, definition = calc.describe(f["calc"])
    items = []
    sum_parts = 0
    for p in parts:
        if not isinstance(p, (list, tuple)) or len(p) != 2 or not isinstance(p[0], str) or not p[0].strip():
            return {"hard": _hard(tk, "invalid", "setiap kos mesti pasangan nama dan jumlah", f["key"])}
        res = calc.run(f["calc"], part=p[1], total=total)
        if not res["ok"]:
            return {"hard": _hard(tk, res["code"], res["message"], res.get("field"))}
        sum_parts += res["inputs"]["part"]
        items.append({"name": p[0].strip(), "amount": res["inputs"]["part"], "amount_display": mathbase.rm(res["inputs"]["part"]),
                      "share": res["value"], "share_display": res["display"]})
    note, kind = (None, None) if sum_parts == total else (PARTS_SHORT_NOTE, "neutral") if sum_parts < total else (PARTS_OVER_NOTE, "amaran")
    return _row(f, value=items, display=None, calc=f["calc"], term=term, definition=definition, note=note, note_kind=kind,
                headers=(f["name_label"], f["amount_label"], f["share_label"]))


def _resolve_periods(tk, f, rows):
    """Ramalan: setiap tempoh menyelesaikan topik berpaut dengan nilai yang diterbitkan kod. Tempoh pertama bermula daripada input pengguna;
    tempoh berikutnya daripada baris akhir tempoh sebelumnya. Kegagalan mana-mana tempoh menggagalkan seluruh ramalan dengan nombor tempoh."""
    n = rows[f["count"]]["value"]
    if n != n.to_integral_value() or not 1 <= n <= L.MAX_FORECAST_PERIODS:
        return {"hard": _hard(tk, "impossible", "bilangan tempoh mesti nombor bulat antara 1 dan %d" % L.MAX_FORECAST_PERIODS, f["count"])}
    ns = {k: r["value"] for k, r in rows.items() if r["kind"] == "input" and r["value"] is not None}
    ns.update({sk: ns[ik] for sk, ik in f["start"].items()})
    per = {t_k: [] for t_k in f["show"]}
    for i in range(1, int(n) + 1):
        for st in f["steps"]:
            res = calc.run(st["calc"], **{a: ns[src] for a, src in st["args"].items()})
            if not res["ok"]:
                return {"hard": _hard(tk, res["code"], "tempoh %d: %s" % (i, res["message"]), res.get("field"))}
            try:
                ns[st["into"]] = mathbase.round_half_up(res["value"])  # sen: semua nilai hiliran hasil tambah dan tolak nombor dua tempat, imbangan kekal tepat
            except mathbase.MathLimit:
                return {"hard": _hard(tk, "impossible", "tempoh %d: %s" % (i, calc.MSG_TOO_BIG), None)}
        memo = {}
        got = _resolve_topic(f["topic"], ns, memo)
        if not got["ok"]:
            if i == 1 and got.get("at") == f["opening_check"]:
                return {"hard": dict(got, topic=tk, message=got["message"].replace("kunci kira-kira tidak seimbang", "kunci kira-kira awal tidak seimbang", 1))}
            return {"hard": dict(got, topic=tk, message="tempoh %d: %s" % (i, got["message"]))}
        top = _flat(got)
        for t_k in f["show"]:
            per[t_k].append(_flat(memo[t_k[0]])[t_k[1]])
        ns.update({sk: (top[rk]["value"] if rk in top else ns[rk]) for sk, rk in f["next"].items()})
    out = []
    for (t, k), cells in per.items():
        change = None
        if n > 1 and k in f["change"]:
            pc = calc.percent_change(cells[0]["value"], cells[-1]["value"])
            change = pc["display"] if pc["ok"] else NO_DATA
        out.append({"key": k, "label": cells[0]["label"], "values": [c["value"] for c in cells], "displays": [c["display"] for c in cells], "change": change})
    notes = []
    for k, text in f["negative_notes"].items():
        cells = next(o for o in out if o["key"] == k)["values"]
        bad = [str(j) for j, v in enumerate(cells, 1) if v < 0]
        if bad:
            notes.append(text % ", ".join(bad))
    headers = ["Perkara"] + ["Tempoh %d" % i for i in range(1, int(n) + 1)] + ([f["change_label"]] if n > 1 else [])
    return _row(f, value=out, headers=tuple(headers), note="; ".join(notes) or None, note_kind="neutral" if notes else None)


def _resolve_chart(chart, rows):
    if not chart:
        return None
    points = []
    for s in chart["series"]:
        r = rows[s]
        if r["kind"] == "parts":
            points += [(p["name"], p["share"], p["share_display"]) for p in r["value"]]
        elif r["status"] == "ok":
            points.append((r["label"], r["value"], r["display"]))
    return {"type": chart["type"], "label": chart["label"], "points": points} if points else None
