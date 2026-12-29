"""Kos Claude API dan kill switch bertingkat (dokumen 8 bahagian 1 dan 6).
Harga model TIDAK ditulis dalam kod: `Pricing` menerima harga (USD bagi sejuta token) daripada konfigurasi. Harga rasmi ada dalam
dokumen 8 bahagian 7 dan dipasang oleh `app/claude.py`; `cost_micro` menolak model tanpa harga (peraturan 2: tiada angka direka).
Kos disimpan sebagai mikro-USD (integer) supaya ambang 60%, 80%, 100% dan 110% dibandingkan tepat. Nama model ialah nama logik
`haiku`, `sonnet` dan `opus`; ID model sebenar dipetakan dalam `app/claude.py`. Hari dan bulan mengikut waktu Malaysia."""
import datetime as dt
from decimal import Decimal, ROUND_CEILING
from . import limits as L, tetapan
from .quota import MY_OFFSET

MODELS = ("haiku", "sonnet", "opus")  # opus hanya untuk Kuasa Penuh (`app/kuasa.py`)
MSG_BUSY = "RoumLab sedang sibuk, cuba lagi nanti."
LEVELS = ("normal", "amaran", "semua_haiku", "tiada_sonnet", "siling")


class Pricing:
    """Harga USD bagi sejuta token: {"haiku": (input, output), ...}. Satu USD/Mtok sama dengan satu mikro-USD setiap token. `web` ialah harga USD bagi 1,000 carian internet.
    `panjang` ialah harga bagi prompt panjang: {"haiku": (had token input, input, output)}.
    `cache` ialah harga membaca cache: {"haiku": (biasa, prompt panjang)}; menulis cache lima minit ialah 1.25 kali harga input."""

    def __init__(self, prices, web=None, panjang=None, cache=None):
        self.web = None if web is None else Decimal(str(web))
        self.prices = {m: (Decimal(str(p[0])), Decimal(str(p[1]))) for m, p in prices.items()}
        self.cache = {m: tuple(Decimal(str(x)) for x in c) for m, c in (cache or {}).items()}
        self.panjang = {m: (had, Decimal(str(i)), Decimal(str(o))) for m, (had, i, o) in (panjang or {}).items()}

    def cost_micro(self, model, input_tokens, output_tokens, searches=0):
        if model not in self.prices:
            raise ValueError("harga untuk model '%s' belum ditetapkan" % model)
        if searches and self.web is None:
            raise ValueError("harga carian internet belum ditetapkan")
        pin, pout = self.prices[model]
        if model in self.panjang and input_tokens > self.panjang[model][0]:
            pin, pout = self.panjang[model][1:]
        return int((pin * input_tokens + pout * output_tokens + (self.web * L.MICRO / 1000 * searches if searches else 0)).to_integral_value(rounding=ROUND_CEILING))


    def kos_guna(self, model, usage):
        """Kos tepat daripada medan `usage` Claude, dengan cache dan carian dikira berasingan (Kuasa Penuh)."""
        baru, baca, tulis, keluar = (usage.get(x) or 0 for x in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"))
        pin, pout = self.prices[model]
        panjang = model in self.panjang and baru + baca + tulis > self.panjang[model][0]
        if panjang:
            pin, pout = self.panjang[model][1:]
        pbaca = self.cache[model][-1 if panjang else 0] if model in self.cache else pin
        cari = (usage.get("server_tool_use") or {}).get("web_search_requests") or 0
        jumlah = pin * baru + pbaca * baca + pin * tulis * 5 / 4 + pout * keluar + ((self.web or 0) * L.MICRO / 1000 * cari)
        return int(jumlah.to_integral_value(rounding=ROUND_CEILING))


class Decision:
    def __init__(self, allow, model, level, status=None, message=None, downgraded=False):
        self.allow, self.model, self.level = allow, model, level
        self.status, self.message, self.downgraded = status, message, downgraded


def _my_date(now):
    return (now + MY_OFFSET).date().isoformat()


def record_call(db, now, model, input_tokens, output_tokens, pricing, searches=0, kos=None):
    """Catat satu panggilan Claude dalam kos harian. Pulang kos dalam mikro-USD. `kos` menggantikan kiraan bila kos tepat sudah diketahui (`Pricing.kos_guna`)."""
    if model not in MODELS:
        raise ValueError("model tidak dikenali")
    cost = pricing.cost_micro(model, input_tokens, output_tokens, searches) if kos is None else kos
    with db.lock:
        db.execute("INSERT OR IGNORE INTO daily_costs (date, model) VALUES (?,?)", (_my_date(now), model))
        db.execute("UPDATE daily_costs SET input_tokens=input_tokens+?, output_tokens=output_tokens+?, cost_micro_usd=cost_micro_usd+? "
                   "WHERE date=? AND model=?", (input_tokens, output_tokens, cost, _my_date(now), model))
    return cost


def month_cost_micro(db, now):
    return db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date LIKE ?", (_my_date(now)[:7] + "-%",))["c"]


def sonnet_day_cost_micro(db, now):
    return db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date=? AND model='sonnet'", (_my_date(now),))["c"]


def level_for(cost_micro):
    budget = int(L.CLAUDE_MONTHLY_BUDGET_USD) * L.MICRO

    def at(p):
        return cost_micro * 100 >= p * budget
    if at(L.KILL_SWITCH_HARD_CEILING_PCT):
        return "siling"
    if at(L.BLOCK_NEW_THRESHOLD_PCT):
        return "tiada_sonnet"
    if at(L.ALL_HAIKU_THRESHOLD_PCT):
        return "semua_haiku"
    if at(L.WARNING_THRESHOLD_PCT):
        return "amaran"
    return "normal"


def decide(db, now, want_model, report=False, active_room=False):
    """Putuskan sama ada panggilan Claude dibenarkan dan model mana (kill switch bertingkat).
    - normal dan amaran (di bawah 80%): model diminta; Sonnet jadi Haiku jika kos Sonnet hari itu sudah mencapai had harian.
    - semua_haiku (80%): semua soalan ke Haiku; laporan Sonnet masih boleh (tertakluk had harian Sonnet).
    - tiada_sonnet (100%): tiada Sonnet; hanya pengguna dalam ruangan aktif (mesej dalam 30 minit lepas) dilayan, dengan Haiku; lain ditolak 503.
    - siling (110%): semua panggilan ditolak 503."""
    if want_model not in ("haiku", "sonnet"):  # Kuasa Penuh memilih modelnya sendiri dan hanya memakai semakan henti serta siling
        raise ValueError("model tidak dikenali")
    if tetapan.get_flag(db, tetapan.STOP_AI):  # butang henti kecemasan dalam panel admin: semua panggilan ditolak
        return Decision(False, None, "henti", 503, MSG_BUSY)
    level = level_for(month_cost_micro(db, now))
    if level == "siling" or (level == "tiada_sonnet" and not active_room):
        return Decision(False, None, level, 503, MSG_BUSY)
    if level == "tiada_sonnet":
        return Decision(True, "haiku", level, downgraded=want_model != "haiku")
    model = want_model
    if model == "sonnet":
        day_limit = int(Decimal(L.SONNET_DAILY_COST_LIMIT_USD) * L.MICRO)
        if (level == "semua_haiku" and not report) or sonnet_day_cost_micro(db, now) >= day_limit:
            model = "haiku"
    return Decision(True, model, level, downgraded=model != want_model)
