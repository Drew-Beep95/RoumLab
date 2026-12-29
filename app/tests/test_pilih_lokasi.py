"""Ujian satu lokasi bagi setiap soalan (app/pilih_lokasi.py, 2026-12-21): pengecaman nama tempat, keutamaan, ingatan akaun dan privasi."""
import ast, datetime as dt, os, unittest
from app import auth, persetujuan, pilih_lokasi as P
from app.db import DB
from app.lokasi import LokasiError

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestKesanTempat(unittest.TestCase):
    def test_daerah_atau_negeri(self):
        kes = {"nak buka kedai di Johor Bahru": [("Johor", "Johor Bahru")], "kedai makan di johor": [("Johor", None)],
               "Perlis": [("Perlis", "Perlis")], "Kuala Lumpur": [("W.P. Kuala Lumpur", "W.P. Kuala Lumpur")],
               "kedai di labuan": [("W.P. Labuan", "W.P. Labuan")], "W.P. Putrajaya": [("W.P. Putrajaya", "W.P. Putrajaya")],
               "Larut dan Matang": [("Perak", "Larut Dan Matang")], "berapa modal?": [], "": [], None: []}
        for teks, jangka in kes.items():
            self.assertEqual(P.kesan_tempat(teks), jangka, teks)

    def test_padanan_lebih_panjang_didahulukan(self):
        self.assertEqual(P.kesan_tempat("Johor Bahru"), [("Johor", "Johor Bahru")])  # bukan negeri Johor
        self.assertEqual(P.kesan_tempat("Kuala Selangor"), [("Selangor", "Kuala Selangor")])

    def test_negeri_bersama_daerahnya_ialah_satu_tempat(self):
        self.assertEqual(P.kesan_tempat("di Selama, Perak"), [("Perak", "Selama")])
        self.assertEqual(P.kesan_tempat("Johor Bahru, Johor"), [("Johor", "Johor Bahru")])
        self.assertEqual(P.kesan_tempat("Kuching dan Sarawak"), [("Sarawak", "Kuching")])

    def test_banyak_tempat_ikut_turutan_disebut(self):
        self.assertEqual(P.kesan_tempat("Kuching dan Johor Bahru"), [("Sarawak", "Kuching"), ("Johor", "Johor Bahru")])
        self.assertEqual(P.kesan_tempat("Johor dan Kedah"), [("Johor", None), ("Kedah", None)])

    def test_alias_umum_dan_ejaan_lain(self):
        self.assertEqual(P.kesan_tempat("bisnes di KL"), [("W.P. Kuala Lumpur", "W.P. Kuala Lumpur")])
        self.assertEqual(P.kesan_tempat("kedai di penang"), [("Pulau Pinang", None)])
        self.assertEqual(P.kesan_tempat("hulu langat"), [("Selangor", "Ulu Langat")])
        self.assertEqual(P.kesan_tempat("Hulu Selangor"), [("Selangor", "Ulu Selangor")])

    def test_nama_biasa_hanya_selepas_kata_penunjuk(self):
        for teks in ("bau busuk dekat longkang", "pekan kecil", "selama ini saya", "lagu song terbaik", "jeli buah"):
            self.assertEqual(P.kesan_tempat(teks), [], teks)
        self.assertEqual(P.kesan_tempat("kedai di Pekan"), [("Pahang", "Pekan")])
        self.assertEqual(P.kesan_tempat("daerah Bau"), [("Sarawak", "Bau")])
        self.assertEqual(P.kesan_tempat("di Selama"), [("Perak", "Selama")])

    def test_bukan_sebahagian_perkataan_lain(self):
        self.assertEqual(P.kesan_tempat("Johoran"), [])
        self.assertEqual(P.kesan_tempat("xkl yklz"), [])

    def test_semua_daerah_dikenali_bila_ditulis_penuh(self):
        from app import lokasi
        gagal = []
        for d in lokasi.senarai_daerah():
            nama = d.daerah if d.daerah.lower() not in P.NAMA_BIASA else "di " + d.daerah
            hasil = P.kesan_tempat("kedai di " + nama if d.daerah.lower() not in P.NAMA_BIASA else nama)
            if (d.negeri, d.daerah) not in hasil:
                gagal.append(d.daerah)
        self.assertEqual(gagal, [])


class TestPilihLokasi(unittest.TestCase):
    def test_tempat_dalam_soalan_menang(self):
        r = P.pilih_lokasi("nak buka kedai di Kuching", bilik=("Johor", "Muar"), profil=("Perak", "Kinta"), ingatan=("Kedah", None))
        self.assertEqual(r, P.Lokasi("Sarawak", "Kuching", "question", False, False))

    def test_pilihan_dalam_ruangan_kemudian_profil_kemudian_ingatan(self):
        self.assertEqual(P.pilih_lokasi("berapa modal?", bilik=("Johor", "Muar"), profil=("Perak", "Kinta"), ingatan=("Kedah", None)),
                         P.Lokasi("Johor", "Muar", "room", False, False))
        self.assertEqual(P.pilih_lokasi("berapa modal?", profil=("Perak", "Kinta"), ingatan=("Kedah", None)),
                         P.Lokasi("Perak", "Kinta", "profile", True, False))
        self.assertEqual(P.pilih_lokasi("berapa modal?", ingatan=("Kedah", None)), P.Lokasi("Kedah", None, "memory", True, False))

    def test_tiada_lokasi_jawapan_umum(self):
        self.assertEqual(P.pilih_lokasi("berapa modal?"), P.Lokasi(None, None, "none", False, False))
        self.assertEqual(P.pilih_lokasi("", None, None, None).sumber, "none")

    def test_banyak_tempat_ditanda(self):
        r = P.pilih_lokasi("bandingkan Kuching dan Johor Bahru")
        self.assertEqual((r.negeri, r.daerah, r.banyak), ("Sarawak", "Kuching", True))

    def test_hanya_lokasi_lalai_dinyatakan(self):
        for sumber in ("question", "room"):
            kes = {"question": dict(soalan="kedai di Kuching"), "room": dict(soalan="modal?", bilik=("Johor", None))}[sumber]
            self.assertFalse(P.pilih_lokasi(**kes).nyatakan, sumber)
        self.assertTrue(P.pilih_lokasi("modal?", profil=("Johor", None)).nyatakan)
        self.assertTrue(P.pilih_lokasi("modal?", ingatan=("Johor", None)).nyatakan)
        self.assertFalse(P.pilih_lokasi("modal?").nyatakan)

    def test_teks_lokasi_tanpa_soalan(self):
        t = P.teks_lokasi(P.pilih_lokasi("modal?", profil=("Johor", "Johor Bahru")))
        self.assertIn("Johor Bahru, Johor", t)
        self.assertIn("daripada profil anda", t)
        t2 = P.teks_lokasi(P.pilih_lokasi("modal?", ingatan=("Kedah", None)))
        self.assertIn("Kedah", t2)
        self.assertIn("kawasan terakhir anda", t2)
        self.assertIn("seluruh Malaysia", P.teks_lokasi(P.pilih_lokasi("modal?")))
        self.assertEqual(P.teks_lokasi(P.pilih_lokasi("kedai di Kuching")), "")
        self.assertEqual(P.teks_lokasi(P.pilih_lokasi("modal?", bilik=("Johor", None))), "")
        for hasil in (P.pilih_lokasi("modal?", profil=("Johor", None)), P.pilih_lokasi("modal?", ingatan=("Kedah", None)), P.pilih_lokasi("modal?")):
            self.assertNotIn("?", P.teks_lokasi(hasil))  # Marketing Tools tidak bertanya lokasi

    def test_lokasi_kekal_dalam_ruangan_sehingga_pengguna_menyebut_tempat_lain(self):
        bilik = None
        h1 = P.pilih_lokasi("nak buka kedai makan di Kuching", bilik, profil=("Perak", "Kinta"))
        bilik = P.bilik_seterusnya(h1, bilik)
        self.assertEqual(bilik, ("Sarawak", "Kuching"))
        h2 = P.pilih_lokasi("berapa modal dia?", bilik, profil=("Perak", "Kinta"))  # susulan tanpa tempat
        self.assertEqual((h2.negeri, h2.daerah, h2.sumber), ("Sarawak", "Kuching", "room"))
        self.assertEqual(P.bilik_seterusnya(h2, bilik), ("Sarawak", "Kuching"))
        h3 = P.pilih_lokasi("kalau di Johor Bahru pula?", bilik, profil=("Perak", "Kinta"))  # pengguna tukar tempat
        self.assertEqual((h3.negeri, h3.daerah, h3.sumber), ("Johor", "Johor Bahru", "question"))
        bilik = P.bilik_seterusnya(h3, bilik)
        h4 = P.pilih_lokasi("lesen apa perlu?", bilik)
        self.assertEqual((h4.daerah, h4.sumber), ("Johor Bahru", "room"))

    def test_bandingan_dan_lokasi_lalai_tidak_menukar_ruangan(self):
        bilik = ("Perak", "Kinta")  # sengaja berbeza daripada kedua-dua tempat yang dibandingkan
        banding = P.pilih_lokasi("bandingkan Kuching dan Johor Bahru", bilik)
        self.assertTrue(banding.banyak)
        self.assertEqual(P.bilik_seterusnya(banding, bilik), bilik)
        lalai = P.pilih_lokasi("modal?", None, profil=("Perak", "Kinta"))
        self.assertIsNone(P.bilik_seterusnya(lalai, None))
        self.assertEqual(P.bilik_seterusnya(P.pilih_lokasi("modal?", bilik), bilik), bilik)

    def test_nilai_tidak_sah_ditolak(self):
        for kw in (dict(bilik=("Negeri Rekaan", None)), dict(profil=("Johor", "Kuching")), dict(ingatan=("Johor", "Tiada"))):
            with self.assertRaises(LokasiError, msg=str(kw)):
                P.pilih_lokasi("modal?", **kw)

    def test_sumber_tersenarai(self):
        self.assertEqual(P.SUMBER, ("question", "room", "profile", "memory", "none"))
        self.assertIn(P.pilih_lokasi("modal?").sumber, P.SUMBER)


class TestIngatan(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('u1','a@b.my','2026-12-21T00:00:00')")
        self.db.execute("INSERT INTO users (id, email, created_at) VALUES ('u2','c@d.my','2026-12-21T00:00:00')")
        for u in ("u1", "u2"):
            persetujuan.beri(self.db, u, persetujuan.MEMORI, dt.datetime(2026, 12, 21))

    def test_simpan_baca_padam(self):
        self.assertIsNone(P.baca_ingatan(self.db, "u1"))
        self.assertTrue(P.ingat_lokasi(self.db, "u1", "Johor", "Johor Bahru"))
        self.assertEqual(P.baca_ingatan(self.db, "u1"), ("Johor", "Johor Bahru"))
        self.assertTrue(P.ingat_lokasi(self.db, "u1", "Kedah"))  # negeri sahaja
        self.assertEqual(P.baca_ingatan(self.db, "u1"), ("Kedah", None))
        self.assertTrue(P.padam_ingatan(self.db, "u1"))
        self.assertIsNone(P.baca_ingatan(self.db, "u1"))

    def test_pengguna_lain_tidak_terjejas(self):
        P.ingat_lokasi(self.db, "u1", "Sabah", "Tawau")
        self.assertIsNone(P.baca_ingatan(self.db, "u2"))
        P.padam_ingatan(self.db, "u2")
        self.assertEqual(P.baca_ingatan(self.db, "u1"), ("Sabah", "Tawau"))

    def test_nama_tidak_sah_tidak_disimpan(self):
        for negeri, daerah in (("Rekaan", None), ("Johor", "Kuching"), (None, "Kuching")):
            with self.assertRaises(LokasiError):
                P.ingat_lokasi(self.db, "u1", negeri, daerah)
        self.assertIsNone(P.baca_ingatan(self.db, "u1"))

    def test_nama_daerah_dinormalkan(self):
        P.ingat_lokasi(self.db, "u1", "Sarawak", "kuching")
        self.assertEqual(P.baca_ingatan(self.db, "u1"), ("Sarawak", "Kuching"))

    def test_pengguna_tidak_wujud(self):
        self.assertFalse(P.ingat_lokasi(self.db, "tiada", "Johor"))
        self.assertIsNone(P.baca_ingatan(self.db, "tiada"))

    def test_padam_akaun_padam_ingatan(self):
        P.ingat_lokasi(self.db, "u1", "Johor")
        self.db.execute("DELETE FROM users WHERE id='u1'")
        self.assertIsNone(P.baca_ingatan(self.db, "u1"))

    def test_pangkalan_lama_dinaikkan(self):
        import sqlite3, tempfile
        with tempfile.TemporaryDirectory() as d:
            fail = os.path.join(d, "lama.db")
            c = sqlite3.connect(fail)
            c.executescript("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);"
                            "INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');")
            c.commit()
            c.close()
            db = DB(fail)
            try:
                persetujuan.beri(db, "u", persetujuan.MEMORI, dt.datetime(2026, 12, 21))
                self.assertTrue(P.ingat_lokasi(db, "u", "Perak", "Kinta"))
                self.assertEqual(P.baca_ingatan(db, "u"), ("Perak", "Kinta"))
            finally:
                db.close()


class TestPrivasi(unittest.TestCase):
    def test_import_terhad_dan_tiada_koordinat(self):
        with open(os.path.join(ROOT, "app", "pilih_lokasi.py"), encoding="utf-8") as f:
            pokok = ast.parse(f.read())
        modul = set()
        for n in ast.walk(pokok):
            if isinstance(n, ast.Import):
                modul |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                modul.add("app" if n.level else n.module.split(".")[0])  # import relatif ialah modul dalam pakej app
        self.assertEqual(modul, {"re", "collections", "app"})
        nama = {a.arg for n in ast.walk(pokok) if isinstance(n, ast.FunctionDef) for a in n.args.args}
        self.assertFalse(nama & {"lat", "lon", "latitud", "longitud", "koordinat"})


if __name__ == "__main__":
    unittest.main()
