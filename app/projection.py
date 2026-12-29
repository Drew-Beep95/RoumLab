"""Unjuran Pendapatan (kemahiran 9, dokumen 7 "Modul pengiraan: Unjuran Pendapatan"). Semua pengiraan dibuat oleh KOD dengan Decimal;
model hanya menerangkan keputusan melalui penanda {f#}, jadi angka unjuran tidak pernah ditaip model.
`compute(inputs)` ialah fungsi tulen (tiada model, tiada pangkalan, tiada rangkaian). `extract_inputs(haiku, question)` ialah satu
panggilan Haiku yang mengekstrak input ke JSON; KOD mengesahkan hasilnya (nombor sahaja, medan dikenali sahaja, setiap nombor mesti
wujud dalam teks soalan). Input wajib yang tiada menjadi SATU soalan penjelasan dan tiada apa-apa dikira. Bilangan jualan tidak pernah direka.
Nombor dalam soalan dikenal oleh pengecam nombor am (`app/kamus/nombor.py`), termasuk nombor dieja (contoh "empat ratus", "four hundred") dan
skala (k, ribu, juta). Kod tidak meneka: nilai yang model petik mesti ada dalam soalan DAN jenis nombor itu jelas serasi dengan medan
(harga ialah wang, bilangan jualan ialah bilangan, hari beroperasi ialah tempoh); contoh "2 bulan" atau "10%" tidak diterima sebagai
bilangan jualan, nilai itu dibuang dan pengguna ditanya semula. Nombor yang diterima menjadi kad (dari dimasukkan_pengguna, status
user_entered, tentang nama medan) dalam hasil `extract_inputs`.
Pengganda senario (0.7 dan 1.3) ialah pemalar dalam `limits.py` (dokumen 8 bahagian 6)."""
import hashlib, json, re
from decimal import Decimal
from . import calc, evidence, mathbase, style
from .kamus import nombor
from . import limits as L
from .error_handler import BadModelOutput, ModelTimeout, call_with_retry, estimate_input_tokens

LABEL_INPUT = "andaian anda"
LABEL_ESTIMATE = "anggaran"
LABEL_RESULT = "unjuran berdasarkan andaian"
SOURCE_CALC = "Pengiraan Marketing Tools (kod)"  # sumber angka hasil kod (dipakai juga oleh app/kira.py)
SOURCE_USER = "Pengguna"
DISCLAIMER = "Unjuran ialah senario berdasarkan andaian yang diberikan, bukan jaminan hasil."
EXCLUSION_NOTE = "Unjuran ini tidak termasuk cukai, SST dan kos pemasaran melainkan anda memasukkannya dalam kos tetap."
MSG_NO_UNIT_PROFIT = "kos seunit melebihi atau sama dengan harga: tiada untung seunit"
MSG_NOT_PROFITABLE = "bisnes belum untung pada andaian ini"
MSG_ONLY_NUMBERS = "semua nilai mesti nombor sifar atau lebih"
MSG_SOLD_OVER_PRODUCED = "bilangan jualan tidak boleh melebihi bilangan dihasilkan"
MSG_DAYS_RANGE = "hari beroperasi sebulan mesti antara 1 hingga 31"
MSG_TOO_BIG = "Nilai terlalu besar untuk dikira, sila semak angka yang dimasukkan"

REQUIRED = ("unit_price", "unit_cost", "units_sold")
NUMERIC_FIELDS = ("unit_price", "unit_cost", "units_sold", "units_produced", "operating_days_per_month", "monthly_fixed_cost", "startup_capital")
KNOWN_FIELDS = NUMERIC_FIELDS + ("period",)
PERIODS = ("day", "month")
SCENARIOS = (("conservative", "Konservatif"), ("moderate", "Sederhana"), ("optimistic", "Optimis"))
FIELD_LABELS = {"unit_price": "harga jual seunit", "unit_cost": "kos seunit", "units_sold": "bilangan jualan",
                "units_produced": "bilangan dihasilkan", "operating_days_per_month": "hari beroperasi sebulan",
                "monthly_fixed_cost": "kos tetap sebulan", "startup_capital": "modal permulaan"}
_LABEL_TO_FIELD = {label: field for field, label in FIELD_LABELS.items()}
# Soalan penjelasan (satu sahaja, ditulis kod). Susunan: harga, kos, jualan, tempoh, hari beroperasi.
ASK = {"unit_price": "Berapakah harga jual seunit dalam ringgit?",
       "unit_cost": "Berapakah kos seunit dalam ringgit?",
       "units_sold": "Berapakah bilangan unit yang anda jangka dapat jual?",
       "period": "Adakah bilangan jualan itu sehari atau sebulan?",
       "operating_days_per_month": "Berapa hari sebulan anda beroperasi?"}

# Jenis nombor yang dijangka bagi setiap medan (digunakan `nombor.serasi`); medan lain (period) bukan nombor.
FIELD_JENIS = {"unit_price": "wang", "unit_cost": "wang", "units_sold": "bilangan", "units_produced": "bilangan",
               "operating_days_per_month": "tempoh", "monthly_fixed_cost": "wang", "startup_capital": "wang"}


_dec, _rm, _pct, _units = mathbase.to_decimal, mathbase.rm, mathbase.pct, mathbase.units


def _fail(code, message, **extra):
    r = {"ok": False, "code": code, "message": message}
    r.update(extra)
    return r


def _suffix(field, period):
    if field in ("units_sold", "units_produced"):
        return " unit sehari" if period == "day" else " unit sebulan"
    return " hari" if field == "operating_days_per_month" else ""


def compute(inputs):
    """Kira unjuran. `inputs` ialah dict (kunci dalam KNOWN_FIELDS). Pulang dict dengan `ok` True dan hasil, atau `ok` False dengan
    `code` (missing, invalid, no_unit_profit, impossible) dan `message`. Tiada kesan sampingan. Pembundaran: RM 2 tempat, titik pulang
    unit ke atas, peratus 1 tempat, tempoh pulang modal 2 tempat (bundar biasa). Ini satu-satunya pagar MathLimit modul ini: nilai terlalu
    besar (daripada pemformatan atau calc) menjadi kegagalan `impossible` tanpa angka."""
    try:
        return _compute(inputs)
    except mathbase.MathLimit:
        return _fail("impossible", MSG_TOO_BIG)


def _calc_value(r):
    """Nilai hasil calc, atau None bagi kegagalan biasa (contoh margin dengan hasil sifar). Kegagalan `impossible` (nilai terlalu besar)
    dinaikkan sebagai MathLimit untuk ditangkap oleh pagar di `compute`."""
    if r["ok"]:
        return r["value"]
    if r["code"] == "impossible":
        raise mathbase.MathLimit(r["message"])
    return None


def _compute(inputs):
    inputs = inputs or {}
    missing = [k for k in REQUIRED if inputs.get(k) is None]
    if missing:
        return _fail("missing", "input wajib tiada", missing=missing)
    vals = {}
    for k in NUMERIC_FIELDS:
        if inputs.get(k) is None:
            continue
        d = _dec(inputs[k])
        if d is None:
            return _fail("invalid", MSG_ONLY_NUMBERS, field=k)
        vals[k] = d
    period = inputs.get("period") or "month"
    if period not in PERIODS:
        return _fail("invalid", MSG_ONLY_NUMBERS, field="period")
    price, cost, sold = vals["unit_price"], vals["unit_cost"], vals["units_sold"]
    if price <= cost:
        return _fail("no_unit_profit", MSG_NO_UNIT_PROFIT)
    if period == "day":
        if "operating_days_per_month" not in vals:
            return _fail("missing", "hari beroperasi sebulan tiada", missing=["operating_days_per_month"])
        days = vals["operating_days_per_month"]
        if not 1 <= days <= 31:
            return _fail("invalid", MSG_DAYS_RANGE, field="operating_days_per_month")
        factor = days
    else:
        factor = Decimal(1)
    produced = vals.get("units_produced")
    if produced is not None and sold > produced:
        return _fail("invalid", MSG_SOLD_OVER_PRODUCED, field="units_sold")
    fixed = vals.get("monthly_fixed_cost", Decimal(0))
    capital = vals.get("startup_capital")
    base_sold = sold * factor
    base_produced = produced * factor if produced is not None else None
    multipliers = {"conservative": Decimal(L.SCENARIO_MULTIPLIER_CONSERVATIVE), "moderate": Decimal(1),
                   "optimistic": Decimal(L.SCENARIO_MULTIPLIER_OPTIMISTIC)}
    notes = [EXCLUSION_NOTE]
    if "monthly_fixed_cost" not in vals:
        notes.append("Kos tetap sebulan tiada, jadi dikira %s." % _rm(Decimal(0)))
    scenarios = []
    for key, title in SCENARIOS:
        s_sold = base_sold * multipliers[key]
        capped = False
        if base_produced is not None and s_sold > base_produced:
            s_sold, capped = base_produced, True  # tidak boleh jual melebihi yang dihasilkan
        s_prod = base_produced if base_produced is not None else s_sold
        revenue = price * s_sold
        variable = cost * s_prod
        gross = revenue - variable
        m = calc.gross_margin(revenue, variable)  # rumus margin di calc.py sahaja
        margin = _calc_value(m)
        net = gross - fixed
        payback = None
        if capital is not None and net > 0:
            pb = calc.payback_months(capital, net)
            payback = _calc_value(pb)
        sc = {"key": key, "title": title, "units_sold": s_sold, "units_produced": s_prod, "capped": capped, "revenue": revenue,
              "variable_cost": variable, "gross_profit": gross, "gross_margin": margin, "net_profit": net, "payback_months": payback,
              "profitable": net > 0}
        sc["display"] = {"units_sold": _units(s_sold), "revenue": _rm(revenue), "variable_cost": _rm(variable), "gross_profit": _rm(gross),
                         "gross_margin": _pct(margin) if margin is not None else None, "net_profit": _rm(net),
                         "payback_months": mathbase.months(payback) if payback is not None else None}
        if capped:
            notes.append("Senario %s dihadkan kepada bilangan dihasilkan." % title.lower())
        scenarios.append(sc)
    be = calc.breakeven_units(fixed, price, cost)
    if not be["ok"]:
        return _fail("impossible", MSG_TOO_BIG)
    breakeven = int(be["value"])
    messages = []
    if not scenarios[1]["profitable"]:
        messages.append(MSG_NOT_PROFITABLE)
    elif capital is None:
        notes.append("Modal permulaan tiada, jadi tempoh pulang modal tidak dikira.")
    assumptions = [(FIELD_LABELS[k], _rm(vals[k]) if k in ("unit_price", "unit_cost", "monthly_fixed_cost", "startup_capital")
                    else _units(vals[k]) + _suffix(k, period)) for k in NUMERIC_FIELDS if k in vals]
    fingerprint = hashlib.sha256(json.dumps({k: str(v) for k, v in sorted(vals.items())} | {"period": period}).encode()).hexdigest()[:12]
    return {"ok": True, "period": period, "inputs": vals, "monthly_units_sold": base_sold, "breakeven_units": breakeven,
            "scenarios": scenarios, "messages": messages, "notes": notes, "assumptions": assumptions, "fingerprint": fingerprint,
            "labels": {"input": LABEL_INPUT, "estimate": LABEL_ESTIMATE, "result": LABEL_RESULT}, "disclaimer": DISCLAIMER}


def render_text(result):
    """Blok teks unjuran yang dibina KOD (andaian, tiga senario, titik pulang, mesej, nota dan disclaimer). Bahasa: unjuran dan senario."""
    lines = ["Hasil ialah %s (tiga senario):" % LABEL_RESULT,
             "• Andaian anda: " + "; ".join("%s %s" % (name, val) for name, val in result["assumptions"]) + "."]
    for sc in result["scenarios"]:
        d = sc["display"]
        part = "• Senario %s (jualan %s unit sebulan): hasil %s, untung kasar %s" % (sc["title"], d["units_sold"], d["revenue"], d["gross_profit"])
        if d["gross_margin"]:
            part += " (margin kasar %s)" % d["gross_margin"]
        part += ", untung bersih %s" % d["net_profit"]
        if d["payback_months"]:
            part += ", tempoh pulang modal %s" % d["payback_months"]
        lines.append(part + ".")
    lines.append("• Titik pulang: %s unit sebulan (daripada andaian anda)." % "{:,}".format(result["breakeven_units"]))
    for m in result["messages"]:
        lines.append("• " + m[0].upper() + m[1:] + ".")
    lines += ["• " + n for n in result["notes"]]
    lines.append(result["disclaimer"])
    return "\n".join(lines)


def calculation_text(result):
    """Teks bahagian PENGIRAAN untuk model: ringkasan nilai beridentiti (penanda) disusun oleh `figures`; di sini hanya nota ringkas."""
    return ("Unjuran sudah dikira oleh kod. Terangkan hanya melalui penanda angka dalam DATA; jangan kira sendiri. "
            + " ".join(result["messages"] + result["notes"]))


def figures(result, start=1):
    """Angka unjuran sebagai `figures` bagi penanda {f#} (id bermula `start`). Input pengguna berstatus user_entered dan dilabel
    "andaian anda"; hasil berstatus estimate dan dilabel "unjuran berdasarkan andaian". Ditanda `calc` supaya tidak dikira sebagai rekod KB."""
    out = []

    def add(value, context, label, status, tentang=None):
        f = evidence.make_figure(value, SOURCE_CALC if status == "estimate" else SOURCE_USER, None, status,
                                 "calc-unjuran", result["fingerprint"])
        f.update({"id": "f%d" % (start + len(out)), "context": context, "citation": label, "calc": True})
        if tentang:
            f["tentang"] = tentang  # nama medan input pengguna; hasil pengiraan tiada medan
        out.append(f)
    for name, val in result["assumptions"]:
        add(val, name[0].upper() + name[1:], LABEL_INPUT, "user_entered", _LABEL_TO_FIELD.get(name))
    for sc in result["scenarios"]:
        d = sc["display"]
        add(d["revenue"], "Hasil senario %s sebulan" % sc["title"].lower(), LABEL_RESULT, "estimate")
        add(d["gross_profit"], "Untung kasar senario %s sebulan" % sc["title"].lower(), LABEL_RESULT, "estimate")
        add(d["net_profit"], "Untung bersih senario %s sebulan" % sc["title"].lower(), LABEL_RESULT, "estimate")
        if d["gross_margin"]:
            add(d["gross_margin"], "Margin kasar senario %s" % sc["title"].lower(), LABEL_RESULT, "estimate")
        if d["payback_months"]:
            add(d["payback_months"], "Tempoh pulang modal senario %s" % sc["title"].lower(), LABEL_RESULT, "estimate")
    add("%s unit" % "{:,}".format(result["breakeven_units"]), "Titik pulang sebulan", LABEL_RESULT, "estimate")
    return out


def validate_extracted(raw, question, kad_keluar=None):
    """KOD mengesahkan keluaran Haiku: dict, medan dikenali sahaja, nombor tidak negatif sahaja, period day atau month, dan setiap nombor
    mesti wujud dalam teks soalan sebagai kad nombor yang jenisnya serasi dengan medan (nilai yang tidak dapat dikesan atau jenis yang
    jelas tetapi lain dibuang, bukan diteka). Pulang dict input yang sah. Jika `kad_keluar` (dict) diberi, ia diisi dengan kad setiap
    medan yang diterima: dari dimasukkan_pengguna, status user_entered dan tentang nama medan itu."""
    if not isinstance(raw, dict):
        raise BadModelOutput("ekstraksi bukan objek")
    kad_soalan = nombor.kenal(question, "semua")
    out = {}
    for k, v in raw.items():
        if k not in KNOWN_FIELDS or v is None:
            continue
        if k == "period":
            if v in PERIODS:
                out[k] = v
            continue
        d = _dec(v)
        if d is None:
            continue
        padan = [c for c in kad_soalan if d in (c.nilai, c.nilai_hingga) and nombor.serasi(c, FIELD_JENIS[k])]
        if padan:
            out[k] = d
            if kad_keluar is not None:
                kad_keluar[k] = padan[0].tandai(tentang=k, dari="dimasukkan_pengguna", status="user_entered")
    return out


def next_question(inputs):
    """Satu soalan penjelasan jika input belum cukup, jika tidak None. Soalan datang daripada kod (ASK), dinormalisasi."""
    for k in REQUIRED:
        if inputs.get(k) is None:
            return style.normalize_question(ASK[k])
    if inputs.get("period") is None:
        return style.normalize_question(ASK["period"])
    if inputs["period"] == "day" and inputs.get("operating_days_per_month") is None:
        return style.normalize_question(ASK["operating_days_per_month"])
    return None


def extract_inputs(haiku, question):
    """Satu panggilan Haiku mengekstrak input; KOD mengesahkan. Pulang {"inputs", "ask", "usage"}: `ask` ialah satu soalan penjelasan
    (input wajib tiada atau tempoh jualan tidak jelas) dan jika ada, tiada apa-apa dikira. BadModelOutput atau ModelTimeout membawa `usage`."""
    user = "<soalan>\n%s\n</soalan>" % question
    try:
        text, tin, tout = call_with_retry(lambda: haiku(style.EXTRACT_PROMPT, user, L.MAX_TOKENS_EXTRACT, L.API_CALL_TIMEOUT_SECONDS))
    except ModelTimeout as exc:
        exc.usage = (estimate_input_tokens(style.EXTRACT_PROMPT, user), 0)
        raise
    try:
        t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(text or "").strip())
        try:
            raw = json.loads(t)
        except ValueError:
            raise BadModelOutput("ekstraksi bukan JSON")
        kad = {}
        inputs = validate_extracted(raw, question, kad)
    except BadModelOutput as exc:
        exc.usage = (tin, tout)
        raise
    return {"inputs": inputs, "ask": next_question(inputs), "usage": (tin, tout), "kad": kad}
