import datetime as dt, unittest
from app import access, auth, kapasiti, messages
from app.db import DB

T = dt.datetime(2026, 12, 22, 4, 0, 0)


class TestKapasiti(unittest.TestCase):
    def setUp(self):
        import os
        from unittest import mock
        from app import sulit
        env = mock.patch.dict(os.environ, {sulit.KEY_ENV: sulit.generate_key()})
        env.start()
        self.addCleanup(env.stop)
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", T)
        self.b = auth.add_user(self.db, "b@contoh.my", T)
        self.c = auth.add_user(self.db, "c@contoh.my", T)

    def tearDown(self):
        self.db.close()

    def tanya(self, uid, bila, n=1):
        rid = access.create_room(self.db, uid, "r", bila)
        for _ in range(n):
            messages.save_message(self.db, uid, rid, "user", "soalan", bila)

    def test_pengguna_sama_dikira_sekali_sehari(self):
        self.tanya(self.a, T, 3)
        self.tanya(self.a, T, 1)
        self.tanya(self.b, T)
        self.assertEqual(kapasiti.aktif_sehari(self.db, T.date()), 2)

    def test_ringkasan_harian_puncak_dan_mingguan(self):
        self.tanya(self.a, T)
        self.tanya(self.b, T)
        self.tanya(self.a, T - dt.timedelta(days=2))
        self.tanya(self.c, T - dt.timedelta(days=10))  # di luar tetingkap tujuh hari
        r = kapasiti.ringkasan(self.db, T.date())
        self.assertEqual(r["harian"][-1], ("2026-12-22", 2))
        self.assertEqual(r["harian"][-3], ("2026-12-20", 1))
        self.assertEqual((r["puncak"], r["mingguan_unik"], r["akaun"]), (2, 2, 3))

    def test_keluaran_hanya_bilangan_tanpa_identiti(self):
        self.tanya(self.a, T)
        teks = str(kapasiti.ringkasan(self.db, T.date()))
        self.assertNotIn(self.a, teks)
        self.assertNotIn("contoh.my", teks)

    def test_tiada_aktiviti_ialah_sifar(self):
        r = kapasiti.ringkasan(self.db, T.date())
        self.assertEqual((r["puncak"], r["mingguan_unik"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
