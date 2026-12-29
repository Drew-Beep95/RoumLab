import datetime as dt, unittest
from app import auth, cost, gate, limits as L, quota
from app.access import Forbidden
from app.db import DB
from app.error_handler import BudgetBlocked
from app.quota import QuotaExceeded

# HARGA UJIAN SAHAJA, bukan harga sebenar model (harga rasmi ada dalam dokumen 8 bahagian 7).
HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})
SEKARANG = dt.datetime(2026, 10, 22, 4, 0, 0)
USD = 1000000


class TestGate(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.b = auth.add_user(self.db, "b@contoh.my", SEKARANG)
        self.room = quota.start_room(self.db, self.a, "ujian", SEKARANG)

    def tearDown(self):
        self.db.close()

    def test_lulus_bila_kuota_dan_kos_ok(self):
        d = gate.precheck(self.db, self.a, self.room, SEKARANG)
        self.assertEqual((d.allow, d.model, d.level), (True, "haiku", "normal"))

    def test_tiada_had_bilangan_mesej_ruangan(self):
        for _ in range(20):
            quota.record_usage(self.db, self.a, self.room, 1, 1)
        d = gate.precheck(self.db, self.a, self.room, SEKARANG)
        self.assertTrue(d.allow)

    def test_jaring_token_ruangan_ditolak(self):
        quota.record_usage(self.db, self.a, self.room, L.TOKENS_PER_REGISTERED_ROOM, 0)
        with self.assertRaises(QuotaExceeded) as c:
            gate.precheck(self.db, self.a, self.room, SEKARANG)
        self.assertEqual((c.exception.status, c.exception.code), (429, "room_full"))

    def test_ruangan_orang_lain_403(self):
        with self.assertRaises(Forbidden):
            gate.precheck(self.db, self.b, self.room, SEKARANG)
        with self.assertRaises(Forbidden):
            gate.settle(self.db, self.b, self.room, SEKARANG, [("haiku", 1, 1)], HARGA)

    def test_kill_switch_100_peratus_ditolak_kecuali_ruangan_aktif(self):
        cost.record_call(self.db, SEKARANG, "haiku", 100 * USD, 0, HARGA)
        with self.assertRaises(BudgetBlocked) as c:
            gate.precheck(self.db, self.a, self.room, SEKARANG)
        self.assertEqual((c.exception.status, c.exception.level), (503, "tiada_sonnet"))
        d = gate.precheck(self.db, self.a, self.room, SEKARANG, active_room=True)
        self.assertEqual((d.allow, d.model), (True, "haiku"))

    def test_siling_110_peratus_semua_ditolak(self):
        cost.record_call(self.db, SEKARANG, "haiku", 110 * USD, 0, HARGA)
        with self.assertRaises(BudgetBlocked):
            gate.precheck(self.db, self.a, self.room, SEKARANG, active_room=True)

    def test_settle_catat_kos_setiap_panggilan_dan_satu_mesej(self):
        meter = gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 40, 20), ("haiku", 120, 60)], HARGA)
        u = self.db.one("SELECT message_count, tokens_used FROM rooms WHERE id=?", (self.room,))
        self.assertEqual((u["message_count"], u["tokens_used"]), (1, 240))
        r = self.db.one("SELECT input_tokens, output_tokens, cost_micro_usd FROM daily_costs WHERE model='haiku'")
        self.assertEqual((r["input_tokens"], r["output_tokens"], r["cost_micro_usd"]), (160, 80, 240))
        self.assertEqual(meter["usage_percent"], 0)  # 240 daripada 62,500 token, kurang satu peratus

    def test_harga_tiada_tiada_catatan_separuh_jalan(self):
        tanpa = cost.Pricing({"sonnet": ("1", "1")})
        with self.assertRaises(ValueError):
            gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 1, 1)], tanpa)
        self.assertEqual(self.db.one("SELECT message_count FROM rooms WHERE id=?", (self.room,))["message_count"], 0)
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 0)

    def test_baki_untuk_paparan_tanpa_token(self):
        gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 10, 10)], HARGA)
        b = gate.remaining(self.db, self.a, self.room, SEKARANG)
        self.assertEqual(b, {"rooms_remaining": L.REGISTERED_ROOMS_PER_MONTH - 1, "room_percent_remaining": 100})

    def test_settle_atomik_kegagalan_di_tengah_tiada_catatan_separuh_jalan(self):
        from unittest import mock
        asal = quota.record_usage

        def gagal(*a, **k):
            asal(*a, **k)  # penggunaan ruangan sudah ditulis, kemudian gagal
            raise RuntimeError("gagal di tengah")
        with mock.patch.object(gate.quota, "record_usage", gagal):
            with self.assertRaises(RuntimeError):
                gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 40, 20), ("haiku", 120, 60)], HARGA)
        u = self.db.one("SELECT message_count, tokens_used, last_message_at FROM rooms WHERE id=?", (self.room,))
        self.assertEqual(tuple(u), (0, 0, None))
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 0)
        self.assertEqual(self.db.all("SELECT * FROM daily_costs"), [])

    def test_settle_atomik_kegagalan_pada_panggilan_kedua_membatalkan_yang_pertama(self):
        from unittest import mock
        asal = cost.record_call
        n = {"i": 0}

        def gagal_kali_kedua(*a, **k):
            n["i"] += 1
            if n["i"] == 2:
                raise RuntimeError("gagal")
            return asal(*a, **k)
        with mock.patch.object(gate.cost, "record_call", gagal_kali_kedua):
            with self.assertRaises(RuntimeError):
                gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 40, 20), ("haiku", 120, 60)], HARGA)
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 0)
        self.assertEqual(self.db.one("SELECT message_count FROM rooms WHERE id=?", (self.room,))["message_count"], 0)
        gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 40, 20)], HARGA)  # sambungan berfungsi selepas rollback
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 60)

    def test_ruangan_orang_lain_settle_tidak_meninggalkan_kos(self):
        with self.assertRaises(Forbidden):
            gate.settle(self.db, self.b, self.room, SEKARANG, [("haiku", 40, 20)], HARGA)
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 0)

    def test_ruangan_aktif_dikira_daripada_mesej_terakhir_30_minit(self):
        cost.record_call(self.db, SEKARANG, "haiku", 100 * USD, 0, HARGA)  # 100 peratus: hanya ruangan aktif dilayan
        with self.assertRaises(BudgetBlocked):
            gate.precheck(self.db, self.a, self.room, SEKARANG)  # belum ada mesej
        gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 1, 1)], HARGA)
        minit = dt.timedelta(minutes=1)
        d = gate.precheck(self.db, self.a, self.room, SEKARANG + L.ACTIVE_ROOM_WINDOW_MINUTES * minit)
        self.assertEqual((d.allow, d.model), (True, "haiku"))
        with self.assertRaises(BudgetBlocked):
            gate.precheck(self.db, self.a, self.room, SEKARANG + (L.ACTIVE_ROOM_WINDOW_MINUTES + 1) * minit)

    def test_parameter_active_room_menggantikan_pengiraan(self):
        cost.record_call(self.db, SEKARANG, "haiku", 100 * USD, 0, HARGA)
        gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 1, 1)], HARGA)  # ruangan aktif mengikut pengiraan
        with self.assertRaises(BudgetBlocked):
            gate.precheck(self.db, self.a, self.room, SEKARANG, active_room=False)
        self.assertTrue(gate.precheck(self.db, self.a, self.room, SEKARANG, active_room=True).allow)
        lain = quota.start_room(self.db, self.a, "lain", SEKARANG)  # tiada mesej, tetapi override True
        self.assertTrue(gate.precheck(self.db, self.a, lain, SEKARANG, active_room=True).allow)


if __name__ == "__main__":
    unittest.main()
