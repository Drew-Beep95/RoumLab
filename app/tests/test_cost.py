import unittest, datetime as dt
from decimal import Decimal
from app import cost
from app.db import DB

# HARGA UJIAN SAHAJA. Bukan harga sebenar model; harga rasmi ada dalam dokumen 8 bahagian 7 dan tidak boleh disalin daripada ujian ini.
HARGA_UJIAN = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})  # 1 mikro-USD setiap token supaya kiraan mudah
JUN = dt.datetime(2026, 10, 22, 4, 0, 0)  # 12:00 waktu Malaysia
USD = 1000000


class TestCost(unittest.TestCase):
    def setUp(self):
        self.db = DB()

    def tearDown(self):
        self.db.close()

    def isi(self, usd, model="haiku", now=JUN):
        cost.record_call(self.db, now, model, int(usd * USD), 0, HARGA_UJIAN)

    def test_tiada_harga_ditolak_bukan_direka(self):
        with self.assertRaises(ValueError):
            cost.Pricing({}).cost_micro("haiku", 1000, 1000)
        with self.assertRaises(ValueError):
            cost.Pricing({"haiku": ("1", "5")}).cost_micro("sonnet", 1, 1)

    def test_kiraan_kos_bulat_ke_atas_dan_tepat(self):
        p = cost.Pricing({"haiku": ("0.8", "4")})
        self.assertEqual(p.cost_micro("haiku", 1000, 500), 2800)
        self.assertEqual(p.cost_micro("haiku", 1, 0), 1)  # 0.8 dibulatkan ke atas
        self.assertEqual(p.cost_micro("haiku", 0, 0), 0)

    def test_rekod_panggilan_terkumpul_mengikut_hari_dan_model(self):
        cost.record_call(self.db, JUN, "haiku", 1000, 200, HARGA_UJIAN)
        cost.record_call(self.db, JUN, "haiku", 500, 100, HARGA_UJIAN)
        cost.record_call(self.db, JUN, "sonnet", 100, 50, HARGA_UJIAN)
        r = self.db.one("SELECT input_tokens, output_tokens, cost_micro_usd FROM daily_costs WHERE model='haiku'")
        self.assertEqual((r["input_tokens"], r["output_tokens"], r["cost_micro_usd"]), (1500, 300, 1800))
        self.assertEqual(cost.month_cost_micro(self.db, JUN), 1950)
        self.assertEqual(cost.sonnet_day_cost_micro(self.db, JUN), 150)
        with self.assertRaises(ValueError):
            cost.record_call(self.db, JUN, "opus", 1, 1, HARGA_UJIAN)

    def test_kos_bulan_baharu_bermula_semula_waktu_malaysia(self):
        self.isi(50, now=dt.datetime(2026, 10, 31, 15, 59, 0))  # 31 Okt 23:59 MY
        self.assertEqual(cost.month_cost_micro(self.db, dt.datetime(2026, 10, 31, 15, 59, 0)), 50 * USD)
        self.assertEqual(cost.month_cost_micro(self.db, dt.datetime(2026, 10, 31, 16, 0, 0)), 0)  # 1 Nov 00:00 MY

    def test_tahap_ikut_ambang_tepat(self):
        for usd, tahap in ((0, "normal"), (59.999999, "normal"), (60, "amaran"), (79.999999, "amaran"), (80, "semua_haiku"),
                           (99.999999, "semua_haiku"), (100, "tiada_sonnet"), (109.999999, "tiada_sonnet"), (110, "siling")):
            self.assertEqual(cost.level_for(round(usd * USD)), tahap, usd)

    def test_normal_beri_model_diminta(self):
        d = cost.decide(self.db, JUN, "sonnet", report=True)
        self.assertEqual((d.allow, d.model, d.level, d.downgraded), (True, "sonnet", "normal", False))
        self.assertEqual(cost.decide(self.db, JUN, "haiku").model, "haiku")

    def test_had_sonnet_sehari_mengikut_kos_kemudian_haiku(self):
        self.isi(1.29, "sonnet")
        self.assertEqual(cost.decide(self.db, JUN, "sonnet", report=True).model, "sonnet")
        self.isi(0.01, "sonnet")  # tepat 1.30
        d = cost.decide(self.db, JUN, "sonnet", report=True)
        self.assertEqual((d.allow, d.model, d.downgraded), (True, "haiku", True))
        esok = JUN + dt.timedelta(days=1)
        self.assertEqual(cost.decide(self.db, esok, "sonnet", report=True).model, "sonnet")

    def test_80_peratus_soalan_ke_haiku_laporan_sonnet_masih_boleh(self):
        self.isi(80)
        q = cost.decide(self.db, JUN, "sonnet", report=False)
        self.assertEqual((q.allow, q.model, q.level), (True, "haiku", "semua_haiku"))
        r = cost.decide(self.db, JUN, "sonnet", report=True)
        self.assertEqual((r.allow, r.model), (True, "sonnet"))

    def test_100_peratus_tiada_sonnet_ruangan_aktif_haiku_lain_ditolak_503(self):
        self.isi(100)
        d = cost.decide(self.db, JUN, "sonnet", report=True, active_room=True)
        self.assertEqual((d.allow, d.model, d.level, d.downgraded), (True, "haiku", "tiada_sonnet", True))
        d = cost.decide(self.db, JUN, "haiku", active_room=False)
        self.assertEqual((d.allow, d.status, d.message), (False, 503, cost.MSG_BUSY))

    def test_110_peratus_siling_keras_semua_ditolak(self):
        self.isi(110)
        for aktif in (True, False):
            d = cost.decide(self.db, JUN, "haiku", active_room=aktif)
            self.assertEqual((d.allow, d.status, d.level), (False, 503, "siling"))

    def test_had_sonnet_sehari_satu_mikro_di_bawah_masih_sonnet(self):
        self.isi(1.299999, "sonnet")
        self.assertEqual(cost.sonnet_day_cost_micro(self.db, JUN), 1299999)
        self.assertEqual(cost.decide(self.db, JUN, "sonnet", report=True).model, "sonnet")
        cost.record_call(self.db, JUN, "sonnet", 1, 0, HARGA_UJIAN)  # tepat 1.300000
        self.assertEqual(cost.decide(self.db, JUN, "sonnet", report=True).model, "haiku")

    def test_keputusan_pada_sempadan_60_dan_80_peratus(self):
        self.isi(59.999999)
        d = cost.decide(self.db, JUN, "sonnet")
        self.assertEqual((d.level, d.model), ("normal", "sonnet"))
        cost.record_call(self.db, JUN, "haiku", 1, 0, HARGA_UJIAN)  # tepat 60
        d = cost.decide(self.db, JUN, "sonnet")
        self.assertEqual((d.level, d.model), ("amaran", "sonnet"))
        cost.record_call(self.db, JUN, "haiku", 19 * USD + 999999, 0, HARGA_UJIAN)  # 79.999999
        self.assertEqual(cost.month_cost_micro(self.db, JUN), 79 * USD + 999999)
        d = cost.decide(self.db, JUN, "sonnet")
        self.assertEqual((d.level, d.model), ("amaran", "sonnet"))
        cost.record_call(self.db, JUN, "haiku", 1, 0, HARGA_UJIAN)  # tepat 80
        d = cost.decide(self.db, JUN, "sonnet")
        self.assertEqual((d.level, d.model, d.downgraded), ("semua_haiku", "haiku", True))

    def test_keputusan_pada_sempadan_100_dan_110_peratus(self):
        self.isi(99.999999)
        d = cost.decide(self.db, JUN, "haiku", active_room=False)
        self.assertEqual((d.allow, d.level), (True, "semua_haiku"))  # belum 100%, bukan ruangan aktif pun dilayan
        cost.record_call(self.db, JUN, "haiku", 1, 0, HARGA_UJIAN)  # tepat 100
        self.assertFalse(cost.decide(self.db, JUN, "haiku", active_room=False).allow)
        self.assertTrue(cost.decide(self.db, JUN, "haiku", active_room=True).allow)
        cost.record_call(self.db, JUN, "haiku", 10 * USD - 1, 0, HARGA_UJIAN)  # 109.999999
        d = cost.decide(self.db, JUN, "sonnet", active_room=True)
        self.assertEqual((d.allow, d.model, d.level), (True, "haiku", "tiada_sonnet"))
        cost.record_call(self.db, JUN, "haiku", 1, 0, HARGA_UJIAN)  # tepat 110
        d = cost.decide(self.db, JUN, "haiku", active_room=True)
        self.assertEqual((d.allow, d.status, d.level), (False, 503, "siling"))

    def test_model_tidak_dikenali_ditolak(self):
        with self.assertRaises(ValueError):
            cost.decide(self.db, JUN, "opus")

    def test_tiada_harga_sebenar_dalam_kod(self):
        import app.cost, app.limits, app.quota
        for modul in (app.cost, app.limits, app.quota):
            with open(modul.__file__, encoding="utf-8") as f:
                src = f.read()
            self.assertNotIn("Decimal(\"0.", src)
            for model in ("haiku", "sonnet"):
                self.assertNotRegex(src, r"%s\W{1,6}\d+\.\d+" % model, modul.__file__)


if __name__ == "__main__":
    unittest.main()
