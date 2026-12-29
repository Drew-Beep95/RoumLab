import unittest
from app import error_handler as E
from app import limits as L
from app.access import Forbidden, Unauthorized
from app.cost import MSG_BUSY
from app.quota import QuotaExceeded, MSG_MONTH
from app.style import has_dash


class TestErrorHandler(unittest.TestCase):
    def test_semua_mesej_tanpa_dash_dan_tanpa_ralat_mentah(self):
        for kod, (status, mesej) in E.MESSAGES.items():
            self.assertFalse(has_dash(mesej), kod)
            for buruk in ("Traceback", "Exception", "Error", "error"):
                self.assertNotIn(buruk, mesej, kod)
            self.assertTrue(mesej.strip(), kod)
            self.assertIn(status, (200, 400, 500, 503), kod)

    def test_kuota_kekal_429_dan_mesej_sedia_ada(self):
        r = E.from_exception(QuotaExceeded("monthly", MSG_MONTH))
        self.assertEqual((r["ok"], r["status"], r["message"], r["code"]), (False, 429, MSG_MONTH, "quota_monthly"))

    def test_kill_switch_503_mesej_sibuk(self):
        r = E.from_exception(E.BudgetBlocked("siling"))
        self.assertEqual((r["status"], r["message"], r["code"]), (503, MSG_BUSY, "busy"))

    def test_model_gagal_mesej_manusiawi(self):
        self.assertEqual(E.from_exception(E.ModelTimeout("x"))["code"], "timeout")
        self.assertEqual(E.from_exception(E.ModelUnavailable("x"))["code"], "model_down")
        self.assertEqual(E.from_exception(E.BadModelOutput("x"))["code"], "bad_output")
        self.assertEqual(E.from_exception(E.ClassifierError("x"))["code"], "unclear")

    def test_bukan_pemilik_ruangan_403_tanpa_dedah_sebab(self):
        r = E.from_exception(Forbidden("bukan milik pengguna ini"))
        self.assertEqual(r["status"], 403)
        self.assertNotIn("bukan milik", r["message"])
        self.assertEqual(E.from_exception(Unauthorized("sesi"))["status"], 401)

    def test_ralat_tidak_dikenali_tidak_bocor(self):
        r = E.from_exception(RuntimeError("kata laluan db=rahsia123 gagal"))
        self.assertEqual((r["status"], r["code"]), (500, "internal"))
        self.assertNotIn("rahsia123", r["message"])

    def test_cuba_semula_sekali_kemudian_menyerah(self):
        n = {"x": 0}

        def fn():
            n["x"] += 1
            raise E.ModelTimeout("lambat")
        with self.assertRaises(E.ModelTimeout):
            E.call_with_retry(fn)
        self.assertEqual(n["x"], 1 + L.API_RETRY_COUNT)

    def test_cuba_semula_berjaya_pada_percubaan_kedua(self):
        n = {"x": 0}

        def fn():
            n["x"] += 1
            if n["x"] == 1:
                raise E.ModelUnavailable("down")
            return "ok"
        self.assertEqual(E.call_with_retry(fn), "ok")

    def test_ralat_lain_tidak_dicuba_semula(self):
        n = {"x": 0}

        def fn():
            n["x"] += 1
            raise E.BadModelOutput("rosak")
        with self.assertRaises(E.BadModelOutput):
            E.call_with_retry(fn)
        self.assertEqual(n["x"], 1)

    def test_luar_skop_dan_tiada_data_menyebut_industri_dari_kod(self):
        from app.kb import KUMPULAN_ADA
        for kod in ("out_of_scope", "no_data"):
            for nama in KUMPULAN_ADA.values():
                self.assertIn(nama, E.reply(kod)["message"])

    def test_401_mesej_log_masuk_bukan_mesej_akses_ruangan(self):
        r = E.from_exception(Unauthorized("sesi"))
        self.assertEqual((r["status"], r["code"], r["message"]), (401, "unauthorized", E.MSG_LOGIN))
        self.assertIn("log masuk", r["message"])
        self.assertNotIn("ruangan", r["message"])
        f = E.from_exception(Forbidden("x"))
        self.assertEqual((f["status"], f["code"]), (403, "forbidden"))
        self.assertIn("akses ke ruangan", f["message"])
        self.assertFalse(has_dash(E.MSG_LOGIN))

    def test_anggaran_token_input_aksara_dibahagi_empat_dibundarkan_ke_atas(self):
        self.assertEqual(L.CHARS_PER_TOKEN_ESTIMATE, 4)
        self.assertEqual(E.estimate_input_tokens("a" * 8), 2)
        self.assertEqual(E.estimate_input_tokens("a" * 9), 3)
        self.assertEqual(E.estimate_input_tokens("abcd", "efgh", None), 2)
        self.assertEqual(E.estimate_input_tokens(""), 0)
        self.assertIsNone(E.ModelTimeout("x").usage)


if __name__ == "__main__":
    unittest.main()
