import unittest, datetime as dt
from app import access, auth
from app.db import DB

T0 = dt.datetime(2026, 10, 22, 12, 0, 0)


class TestAccess(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T0)
        self.b = auth.add_user(self.db, "b@contoh.my", T0)
        self.room_a = access.create_room(self.db, self.a, "Ruangan A", T0)
        self.room_b = access.create_room(self.db, self.b, "Ruangan B", T0)

    def tearDown(self):
        self.db.close()

    def test_pengguna_baca_ruangan_sendiri(self):
        self.assertEqual(access.get_room(self.db, self.a, self.room_a)["title"], "Ruangan A")

    def test_pengguna_a_tidak_dapat_baca_ruangan_pengguna_b_dengan_ubah_id(self):
        with self.assertRaises(access.Forbidden) as cm:
            access.get_room(self.db, self.a, self.room_b)
        self.assertEqual(cm.exception.status, 403)
        with self.assertRaises(access.Forbidden):
            access.get_room(self.db, self.b, self.room_a)

    def test_id_tidak_wujud_dapat_jawapan_sama_dengan_bukan_milik(self):
        with self.assertRaises(access.Forbidden) as cm:
            access.get_room(self.db, self.a, "id-tiada")
        self.assertEqual(cm.exception.status, 403)

    def test_cubaan_suntikan_dalam_id_tidak_membocor(self):
        with self.assertRaises(access.Forbidden):
            access.get_room(self.db, self.a, "x' OR '1'='1")

    def test_senarai_hanya_ruangan_sendiri(self):
        access.create_room(self.db, self.a, "Ruangan A2", T0)
        self.assertEqual({r["title"] for r in access.list_rooms(self.db, self.a)}, {"Ruangan A", "Ruangan A2"})
        self.assertEqual([r["title"] for r in access.list_rooms(self.db, self.b)], ["Ruangan B"])

    def test_tanpa_sesi_ialah_401(self):
        for raw in (None, "", "palsu"):
            with self.assertRaises(access.Unauthorized) as cm:
                access.require_session(self.db, raw, T0)
            self.assertEqual(cm.exception.status, 401)

    def test_sesi_sah_memberi_pengguna_dan_sesi_tamat_ditolak(self):
        raw = auth.create_session(self.db, self.a, T0)
        self.assertEqual(access.require_session(self.db, raw, T0 + dt.timedelta(days=1)), self.a)
        with self.assertRaises(access.Unauthorized):
            access.require_session(self.db, raw, T0 + dt.timedelta(days=31))

    def test_aliran_penuh_sesi_a_tidak_boleh_buka_ruangan_b(self):
        raw_a = auth.create_session(self.db, self.a, T0)
        uid = access.require_session(self.db, raw_a, T0)
        with self.assertRaises(access.Forbidden):
            access.get_room(self.db, uid, self.room_b)


if __name__ == "__main__":
    unittest.main()
