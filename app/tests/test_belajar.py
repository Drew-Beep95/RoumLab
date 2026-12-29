"""Belajar tanpa identiti dan tiga kemahiran baharu (Faz setuju 2026-12-27)."""
import datetime as dt, json
from app import auth, belajar, kemahiran, kuasa, kunci, persetujuan, tetapan
from app.tests.test_catatan import Memori
from app.tests.test_kuasa import balas, tanya as tanya_kuasa, teks
from app.tests.test_saluran_mesej import SEKARANG


class TestKesan(Memori):
    def test_data_diambil_dan_borak_diabaikan(self):
        harga = lambda q: [(b["kind"], b["item"], b["unit"], b["value"]) for b in belajar.kesan(q) if b["value"]]
        for q, jangka in (("Saya jual nasi lemak RM5 sebungkus, kos bahan RM2.50.", [("jual", "nasi lemak", "sebungkus", "5"), ("kos", "nasi lemak", "unit tidak disebut", "2.5")]),
                          ("sewa gerai RM1,200 sebulan", [("sewa", "gerai", "sebulan", "1200")]), ("Lesen perniagaan RM150 setahun", [("lesen", "lesen perniagaan", "setahun", "150")]),
                          ("Harga telur RM12 sekotak", [("jual", "telur", "sekotak", "12")]), ("Harga karipap 80 sen sebiji", [("jual", "karipap", "sebiji", "0.8")]),
                          ("Saya jual keris Tok Mat RM90", [("jual", belajar.BELUM, "unit tidak disebut", "90")]),
                          ("hai, apa khabar", []), ("Kalau jual RM5 untung tak?", []), ("Saya nak jual kek RM30", []), ("Harga RM5 okay ke?", []), ("Berapa harga nasi lemak?", []),
                          ("Gaji saya RM3000", []), ("Hutang kedai RM500", []), ("Semalam jualan RM300", []), ("Modal saya RM400", []), ("Harga RM5 hingga RM8", [])):
            self.assertEqual(harga(q), jangka, q)

    def test_cara_dan_peringkat(self):
        b = {(x["kind"], x["item"]) for x in belajar.kesan("Saya jual kek batik dari rumah")}
        self.assertEqual(b, {("cara", "dari rumah"), ("peringkat", "Sudah berniaga"), ("minat", "kek batik")})


class TestBelajar(Memori):
    def setUp(self):
        super().setUp()
        tetapan.set_flag(self.db, tetapan.LEARNING, True)

    def ramai(self, n, q=lambda i: "Saya jual nasi lemak RM%d sebungkus di Klang" % (4 + i), now=SEKARANG, mula=0):
        for i in range(mula, mula + n):
            u = auth.add_user(self.db, "u%d@contoh.my" % i, now)
            persetujuan.beri(self.db, u, belajar.PERSETUJUAN, now)
            belajar.catat(self.db, u, q(i), (None, None), now)

    def baris(self, jenis="Harga jual"):
        return [(s["barang"], s["tempat"], s["pengguna"], s["tengah"], s["dari"], s["hingga"]) for s in belajar.ringkasan(self.db)["siap"] if s["jenis"] == jenis]

    def test_dua_kunci_suis_dan_persetujuan(self):
        q = "Saya jual nasi lemak RM5 sebungkus"
        self.assertEqual(belajar.catat(self.db, self.a, q, (None, None), SEKARANG), 0)  # tiada persetujuan
        persetujuan.beri(self.db, self.a, belajar.PERSETUJUAN, SEKARANG)
        tetapan.set_flag(self.db, tetapan.LEARNING, False)
        self.assertEqual(belajar.catat(self.db, self.a, q, (None, None), SEKARANG), 0)  # suis mati
        self.assertIsNone(self.db.one("SELECT 1 FROM user_facts"))
        tetapan.set_flag(self.db, tetapan.LEARNING, True)
        self.assertGreater(belajar.catat(self.db, self.a, q, (None, None), SEKARANG), 0)

    def test_muncul_hanya_selepas_lima_pengguna(self):
        self.ramai(4)
        self.assertEqual(self.baris(), [])
        self.assertGreater(belajar.ringkasan(self.db)["menunggu"], 0)
        self.ramai(1, mula=4)
        self.assertEqual({(b[1], b[2], b[3], b[4], b[5]) for b in self.baris()}, {("Klang, Selangor", 5, "6", "5", "7"), ("Selangor", 5, "6", "5", "7"), ("Malaysia", 5, "6", "5", "7")})

    def test_satu_pengguna_tidak_boleh_membanjiri(self):
        persetujuan.beri(self.db, self.a, belajar.PERSETUJUAN, SEKARANG)
        for i in range(20):
            belajar.catat(self.db, self.a, "Saya jual nasi lemak RM%d sebungkus" % (900 + i), (None, None), SEKARANG)
        self.assertEqual(self.baris(), [])
        self.assertEqual(self.db.one("SELECT SUM(count) AS n FROM user_facts WHERE kind='jual'")["n"], 1)

    def test_tiada_identiti_ayat_nama_atau_kaitan(self):
        persetujuan.beri(self.db, self.a, belajar.PERSETUJUAN, SEKARANG)
        belajar.catat(self.db, self.a, "Saya Ahmad, kedai Selera Ahmad 012-3456789. Saya jual kuih Mak Leha RM2 sebiji di Klang, sewa kedai RM800 sebulan.", (None, None), SEKARANG)
        isi = json.dumps([[tuple(r) for r in self.db.all("SELECT * FROM " + j)] for j in ("user_facts", "user_fact_tags")]).lower()
        for t in ("ahmad", "selera", "leha", "3456789", self.a, self.room, SEKARANG.isoformat()[:10]):
            self.assertNotIn(str(t).lower(), isi)
        self.assertIn("800", isi)
        self.assertEqual({r["name"] for r in self.db.all("PRAGMA table_info(user_facts)")}, {"period", "kind", "item", "unit", "place", "value", "count"})  # tiada masa, turutan atau pautan antara butir
        tanda = [r["user_tag"] for r in self.db.all("SELECT user_tag FROM user_fact_tags")]
        self.assertEqual(len(tanda), len(set(tanda)))  # tanda orang berbeza bagi setiap kumpulan
        with self.assertRaises(Exception):
            self.db.one("SELECT rowid FROM user_facts")

    def test_tempat_daripada_ruangan_dan_dua_tempat_tidak_diteka(self):
        self.assertEqual(belajar._tempat("jual RM5", ("Johor", "Kluang")), ["Kluang, Johor", "Johor", "Malaysia"])
        self.assertEqual(belajar._tempat("di Klang dan Kluang", ("Johor", "Kluang")), ["Malaysia"])

    def test_simpanan_lama_dibuang(self):
        self.ramai(1, now=SEKARANG - dt.timedelta(days=500))
        self.ramai(1, mula=1)
        self.assertEqual({r["period"] for r in self.db.all("SELECT period FROM user_facts")}, {belajar.suku(SEKARANG)})

    def test_api_pilihan_pengguna_dan_papan(self):
        self.assertIs(self.panggil("GET", "/api/account")[1]["learning"], False)
        self.assertEqual(self.panggil("POST", "/api/account/learning", {"on": True}), (200, {"learning": True}))
        self.app.jawab = lambda *a, **k: {"ok": True, "text": "x"}
        self.app._jawab(self.a, self.room, "Saya jual nasi lemak RM5 sebungkus", SEKARANG)
        self.assertIsNotNone(self.db.one("SELECT 1 FROM user_facts"))
        self.assertEqual(self.panggil("POST", "/api/account/learning", {"on": False})[0], 200)
        self.assertFalse(belajar.dibenarkan(self.db, self.a))
        tetapan.set_flag(self.db, tetapan.LEARNING, False)
        self.assertIsNone(self.panggil("GET", "/api/account")[1]["learning"])  # ciri belum dibuka: skrin tidak menunjukkannya
        self.assertEqual(self.panggil("POST", "/api/account/learning", {"on": True})[0], 409)


class TestKemahiranBaharu(Memori):
    def test_kad_lapangan_dan_seo(self):
        self.assertEqual(kemahiran.pilih("Macam mana nak buat kajian lapangan di pasar malam?")[0], "lapangan")
        self.assertEqual(kemahiran.pilih("Macam mana kedai saya muncul di Google Maps?")[0], "seo")
        self.assertNotIn("seo", kemahiran.pilih("Seorang pelanggan beli dua"))
        for q in ("Nak buat kajian lapangan", "Apa itu SEO?"):
            self.assertEqual(kuasa.peringkat(q, []), "kerja", q)

    def test_tiada_data_agent_minta_pengguna_semak(self):
        self.assertIn("minta dia semak SATU perkara", json.dumps(kuasa.Kerja([], set()).cari_data({"kata": "keris"})))
        jawapan = "Data harga keris belum ada. Boleh awak semak harga keris di 3 kedai berdekatan dan taip di sini?"
        r, m, _ = tanya_kuasa(balas(teks(jawapan)), soalan="Berapa harga keris?")
        self.assertEqual((r["text"], len(m.badan)), (jawapan, 1))  # jawapan jujur tidak dipaksa menulis harga

    def test_angka_pengguna_ditanda_dalam_panel(self):
        r, _, _ = tanya_kuasa(*[balas(teks("Harga yang awak semak ialah RM6. Itu harga di satu tempat, bukan harga pasaran."))] * 3, soalan="Harga nasi lemak di gerai tu RM6 sebungkus")
        self.assertEqual([b["a"][0] for b in r["work"] if b["k"] == "pengguna"], ["Harga jual nasi lemak: RM6 sebungkus"])
