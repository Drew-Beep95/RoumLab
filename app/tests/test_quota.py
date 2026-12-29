import unittest, datetime as dt
from app.access import Forbidden
from app import access, auth, limits as L, quota
from app.db import DB

# 2026-10-22 ialah hari Khamis. Hari pertama Oktober 2026 00:00 waktu Malaysia = 2026-09-30 16:00 UTC.
KHAMIS = dt.datetime(2026, 10, 22, 4, 0, 0)  # 12:00 waktu Malaysia


class TestQuota(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", KHAMIS)
        self.b = auth.add_user(self.db, "b@contoh.my", KHAMIS)

    def tearDown(self):
        self.db.close()

    def test_permulaan_bulan_waktu_malaysia(self):
        self.assertEqual(quota.my_month_start(KHAMIS), dt.datetime(2026, 9, 30, 16, 0, 0))
        self.assertEqual(quota.my_month_start(dt.datetime(2026, 10, 31, 15, 59, 59)), dt.datetime(2026, 9, 30, 16, 0, 0))
        self.assertEqual(quota.my_month_start(dt.datetime(2026, 10, 31, 16, 0, 0)), dt.datetime(2026, 10, 31, 16, 0, 0))
        self.assertEqual(quota.my_next_month_start(KHAMIS), dt.datetime(2026, 10, 31, 16, 0, 0))
        self.assertEqual(quota.my_next_month_start(dt.datetime(2026, 12, 31, 4, 0, 0)), dt.datetime(2026, 12, 31, 16, 0, 0))

    def test_status_kuota_awal_dan_masa_reset(self):
        s = quota.quota_status(self.db, self.a, KHAMIS)
        self.assertEqual((s["rooms_total"], s["rooms_remaining"]), (8, 8))
        self.assertEqual(s["resets_at"], "2026-11-01T00:00:00+08:00")
        self.assertEqual(quota.quota_status(self.db, self.a, dt.datetime(2026, 12, 20, 4, 0, 0))["resets_at"], "2027-01-01T00:00:00+08:00")
        self.assertEqual(set(s), {"rooms_total", "rooms_remaining", "resets_at"})

    def test_had_sebulan_8_ruangan_dan_mesej_manusiawi(self):
        for i in range(8):
            quota.start_room(self.db, self.a, "R%d" % i, KHAMIS)
        self.assertEqual(quota.quota_status(self.db, self.a, KHAMIS)["rooms_remaining"], 0)
        with self.assertRaises(quota.QuotaExceeded) as cm:
            quota.start_room(self.db, self.a, "R9", KHAMIS)
        self.assertEqual((cm.exception.status, cm.exception.code), (429, "monthly"))
        self.assertIn("bulan depan", cm.exception.message)
        self.assertEqual(len(access.list_rooms(self.db, self.a)), 8)

    def test_reset_pada_hari_pertama_bulan_tengah_malam_waktu_malaysia(self):
        for i in range(8):
            quota.start_room(self.db, self.a, "R", dt.datetime(2026, 10, 31, 15, 59, 0))
        with self.assertRaises(quota.QuotaExceeded):
            quota.start_room(self.db, self.a, "R", dt.datetime(2026, 10, 31, 15, 59, 59))
        quota.start_room(self.db, self.a, "R", dt.datetime(2026, 10, 31, 16, 0, 0))

    def test_ruangan_dicipta_dalam_bulan_lain_tidak_dikira(self):
        for i in range(8):
            quota.start_room(self.db, self.a, "R", dt.datetime(2026, 9, 10, 4, 0, 0))
        self.assertEqual(quota.quota_status(self.db, self.a, KHAMIS)["rooms_remaining"], 8)

    def test_bahagian_ruangan_ialah_jumlah_bulanan_dibahagi_lapan(self):
        self.assertEqual((L.REGISTERED_ROOMS_PER_MONTH, L.MONTHLY_TOKENS_PER_ACCOUNT, L.TOKENS_PER_REGISTERED_ROOM), (8, 500000, 62500))
        self.assertEqual(L.REGISTERED_ROOMS_PER_MONTH * L.TOKENS_PER_REGISTERED_ROOM, L.MONTHLY_TOKENS_PER_ACCOUNT)

    def test_kuota_pengguna_a_tidak_menjejaskan_pengguna_b(self):
        for i in range(8):
            quota.start_room(self.db, self.a, "R", KHAMIS)
        self.assertEqual(quota.quota_status(self.db, self.b, KHAMIS)["rooms_remaining"], 8)
        quota.start_room(self.db, self.b, "R", KHAMIS)

    def test_tiada_had_bilangan_mesej_dalam_ruangan(self):
        rid = quota.start_room(self.db, self.a, "R", KHAMIS)
        for i in range(30):  # jauh lebih daripada 8 mesej lama
            quota.check_message(self.db, self.a, rid)
            quota.record_usage(self.db, self.a, rid, 500, 200)
        quota.check_message(self.db, self.a, rid)
        self.assertEqual(self.db.one("SELECT message_count FROM rooms")["message_count"], 30)

    def test_jaring_token_per_ruangan_menutup_ruangan(self):
        rid = quota.start_room(self.db, self.a, "R", KHAMIS)
        separuh = L.TOKENS_PER_REGISTERED_ROOM // 2
        quota.record_usage(self.db, self.a, rid, separuh - 1000, 1000)
        quota.check_message(self.db, self.a, rid)  # belum penuh
        quota.record_usage(self.db, self.a, rid, L.TOKENS_PER_REGISTERED_ROOM - separuh - 1000, 1000)  # jumlah tepat pada jaring
        with self.assertRaises(quota.QuotaExceeded) as cm:
            quota.check_message(self.db, self.a, rid)
        self.assertEqual((cm.exception.status, cm.exception.code), (429, "room_full"))
        self.assertIn("ruangan baharu", cm.exception.message)
        self.assertEqual(self.db.one("SELECT message_count FROM rooms")["message_count"], 2)

    def test_meter_ruangan_amaran_pada_80_peratus_tanpa_dedah_token(self):
        rid = quota.start_room(self.db, self.a, "R", KHAMIS)
        m = quota.record_usage(self.db, self.a, rid, 20000, 5000)  # 25,000 daripada 62,500
        self.assertEqual(m, {"usage_percent": 40, "warning": False})
        m = quota.record_usage(self.db, self.a, rid, 20000, 4000)  # 49,000
        self.assertEqual(m, {"usage_percent": 78, "warning": False})
        m = quota.record_usage(self.db, self.a, rid, 1000, 1000)  # 51,000
        self.assertEqual(m, {"usage_percent": 81, "warning": True})
        self.assertNotIn("tokens", " ".join(m))

    def test_pengguna_lain_tidak_boleh_semak_atau_catat_ruangan(self):
        rid = quota.start_room(self.db, self.a, "R", KHAMIS)
        with self.assertRaises(access.Forbidden):
            quota.check_message(self.db, self.b, rid)
        with self.assertRaises(access.Forbidden):
            quota.record_usage(self.db, self.b, rid, 10, 10)
        with self.assertRaises(access.Forbidden):
            quota.room_meter(self.db, self.b, rid)
        self.assertEqual(self.db.one("SELECT message_count, tokens_used FROM rooms")["tokens_used"], 0)

    def test_token_tidak_sah_ditolak(self):
        rid = quota.start_room(self.db, self.a, "R", KHAMIS)
        for bad in (-1, 1.5, "10", True, None):
            with self.assertRaises(ValueError):
                quota.record_usage(self.db, self.a, rid, bad, 0)

    def test_last_message_at_dikemas_kini_hanya_bila_now_diberi(self):
        self.room = quota.start_room(self.db, self.a, "t", KHAMIS)
        self.assertIsNone(self.db.one("SELECT last_message_at FROM rooms WHERE id=?", (self.room,))["last_message_at"])
        quota.record_usage(self.db, self.a, self.room, 1, 1)  # panggilan sedia ada tanpa now
        self.assertIsNone(self.db.one("SELECT last_message_at FROM rooms WHERE id=?", (self.room,))["last_message_at"])
        quota.record_usage(self.db, self.a, self.room, 1, 1, KHAMIS)
        self.assertEqual(self.db.one("SELECT last_message_at FROM rooms WHERE id=?", (self.room,))["last_message_at"], "2026-10-22T04:00:00")
        quota.record_usage(self.db, self.a, self.room, 1, 1)  # tanpa now tidak memadam nilai lama
        self.assertEqual(self.db.one("SELECT last_message_at FROM rooms WHERE id=?", (self.room,))["last_message_at"], "2026-10-22T04:00:00")

    def test_ruangan_aktif_dalam_30_minit_dari_mesej_terakhir(self):
        self.room = quota.start_room(self.db, self.a, "t", KHAMIS)
        self.assertFalse(quota.room_is_active(self.db, self.a, self.room, KHAMIS))  # belum ada mesej
        quota.record_usage(self.db, self.a, self.room, 1, 1, KHAMIS)
        minit = dt.timedelta(minutes=1)
        self.assertTrue(quota.room_is_active(self.db, self.a, self.room, KHAMIS + (L.ACTIVE_ROOM_WINDOW_MINUTES) * minit))
        self.assertFalse(quota.room_is_active(self.db, self.a, self.room, KHAMIS + (L.ACTIVE_ROOM_WINDOW_MINUTES + 1) * minit))
        with self.assertRaises(Forbidden):
            quota.room_is_active(self.db, self.b, self.room, KHAMIS)


if __name__ == "__main__":
    unittest.main()
