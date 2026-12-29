import os, re, unittest
from decimal import Decimal
from app import limits as L

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOC = os.path.join(ROOT, "docs", "08-teknikal-c-kuota-akaun-api-keselamatan.md")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")

# kunci dokumen 8 bahagian 6 -> nilai dalam app/limits.py
PADANAN = {
    "registered_rooms_per_month": L.REGISTERED_ROOMS_PER_MONTH,
    "monthly_tokens_per_account": L.MONTHLY_TOKENS_PER_ACCOUNT,
    "tokens_per_registered_room": L.TOKENS_PER_REGISTERED_ROOM,
    "max_tokens_answer": L.MAX_TOKENS_ANSWER,
    "max_tokens_report": L.MAX_TOKENS_REPORT,
    "max_tokens_extract": L.MAX_TOKENS_EXTRACT,
    "max_tokens_claims": L.MAX_TOKENS_CLAIMS,
    "chars_per_token_estimate": L.CHARS_PER_TOKEN_ESTIMATE,
    "scenario_multiplier_conservative": L.SCENARIO_MULTIPLIER_CONSERVATIVE,
    "scenario_multiplier_optimistic": L.SCENARIO_MULTIPLIER_OPTIMISTIC,
    "compare_min_common_fields": L.COMPARE_MIN_COMMON_FIELDS,
    "api_retry_count": L.API_RETRY_COUNT,
    "api_call_timeout": L.API_CALL_TIMEOUT_SECONDS,
    "max_input_length_chars": L.MAX_INPUT_LENGTH_CHARS,
    "room_meter_warning_percent": L.ROOM_METER_WARNING_PERCENT,
    "claude_monthly_budget_usd": L.CLAUDE_MONTHLY_BUDGET_USD,
    "warning_threshold": L.WARNING_THRESHOLD_PCT,
    "all_haiku_threshold": L.ALL_HAIKU_THRESHOLD_PCT,
    "block_new_public_threshold": L.BLOCK_NEW_THRESHOLD_PCT,
    "kill_switch_hard_ceiling_pct": L.KILL_SWITCH_HARD_CEILING_PCT,
    "sonnet_daily_cost_limit_usd": L.SONNET_DAILY_COST_LIMIT_USD,
    "active_room_window_minutes": L.ACTIVE_ROOM_WINDOW_MINUTES,
}


def jadual():
    rows = {}
    with open(DOC, encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and re.fullmatch(r"[a-z_]+", cells[0]):
                rows[cells[0]] = cells[1]
    return rows


class TestLimits(unittest.TestCase):
    def test_nilai_sepadan_dengan_jadual_dokumen_8(self):
        rows = jadual()
        for kunci, nilai in PADANAN.items():
            self.assertIn(kunci, rows, kunci)
            doc = Decimal(NUM.search(rows[kunci]).group(0).replace(",", ""))
            self.assertEqual(doc, Decimal(str(nilai)), "%s: dokumen %s, kod %s" % (kunci, doc, nilai))

    def test_pengganda_senario_dan_ambang_perbandingan_munasabah(self):
        self.assertLess(Decimal(L.SCENARIO_MULTIPLIER_CONSERVATIVE), 1)
        self.assertGreater(Decimal(L.SCENARIO_MULTIPLIER_OPTIMISTIC), 1)
        self.assertTrue(1 <= L.COMPARE_MIN_COMMON_FIELDS <= 7)

    def test_ambang_kill_switch_menaik(self):
        self.assertLess(L.WARNING_THRESHOLD_PCT, L.ALL_HAIKU_THRESHOLD_PCT)
        self.assertLess(L.ALL_HAIKU_THRESHOLD_PCT, L.BLOCK_NEW_THRESHOLD_PCT)
        self.assertLess(L.BLOCK_NEW_THRESHOLD_PCT, L.KILL_SWITCH_HARD_CEILING_PCT)


if __name__ == "__main__":
    unittest.main()
