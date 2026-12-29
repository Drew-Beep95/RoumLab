"""Sandaran, IP pelanggan di belakang Railway dan halaman jana kunci (Faz setuju 2026-12-25)."""
import json, os, re, tempfile, threading, unittest, urllib.error, urllib.request
from app import api, auth, sandaran, server, sulit, tetapan, uji_dalaman
from app.db import DB
from app.kb import load
from app.metrics import Store
from app.tests.test_bilik_kerja import SEKARANG

AKAR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K1, K2 = sulit.generate_key(), sulit.generate_key()


class TestJanaKunci(unittest.TestCase):
    def test_kunci_halaman_jana_kunci_diterima(self):
        html = open(os.path.join(AKAR, "internal", "jana-kunci.html"), encoding="utf-8").read()
        self.assertNotRegex(html, r"fetch\(|XMLHttp|sendBeacon|WebSocket|https?://|localStorage|<img|<form")  # kunci tidak meninggalkan pelayar
        self.assertEqual(set(re.findall(r"\['([A-Z_]+)'", html)), {"ADMIN_TOKEN", "MESSAGES_KEY", "TOTP_KEY"})


class TestSandaran(unittest.TestCase):
    def setUp(self):
        self.lama = {k: os.environ.get(k) for k in ("MESSAGES_KEY", "TOTP_KEY")}
        os.environ.update(MESSAGES_KEY=K1, TOTP_KEY=K2)
        self.folder = tempfile.mkdtemp()
        self.masa = SEKARANG
        self.app, self.outbox = self.bina("a")

    def tearDown(self):
        for k, v in self.lama.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def bina(self, nama):
        utama, uji = (DB(os.path.join(self.folder, "%s-%s.db" % (nama, x))) for x in ("akaun", "bilik"))
        kotak = auth.Outbox()
        return api.App(utama, kotak, uji=uji_dalaman.Bilik(uji, utama, load()), clock=lambda: self.masa), kotak

    def daftar(self, a, kotak, emel_):
        a.handle("POST", "/api/register", {"email": emel_, "password": "kata laluan panjang", "display_name": "Faz", "terms_consent": True, "privacy_consent": True, "saving_consent": True}, None, "1.1.1.1", {})
        a.handle("POST", "/api/verify", {"token": kotak.messages[-1]["body"].split("t=")[1]}, None, "1.1.1.1", {})
        return a.handle("POST", "/api/login", {"email": emel_, "password": "kata laluan panjang"}, None, "1.1.1.1", {})

    def test_pusingan_penuh_ke_pelayan_baharu(self):
        kuki = self.daftar(self.app, self.outbox, "faz@contoh.my")[2]
        rid = self.app.handle("POST", "/api/rooms", {}, kuki, "1.1.1.1", {})[1]["room_id"]
        self.app.uji.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.app.misi.matlamat("Kaji kraf", SEKARANG)
        fail = self.app.sandaran()
        for rahsia in (b"faz@contoh.my", b"SQLite", b"kata laluan"):
            self.assertNotIn(rahsia, fail)
        b, kotak = self.bina("b")
        self.daftar(b, kotak, "lain@contoh.my")
        self.assertTrue(b.pulih(fail, self.folder).startswith("2026-"))
        self.assertEqual([r["email"] for r in b.db.all("SELECT email FROM users")], ["faz@contoh.my"])
        self.assertEqual(b.db.one("SELECT COUNT(*) AS n FROM sessions")["n"], 0)
        self.assertEqual(b.handle("GET", "/api/rooms", None, kuki, "1.1.1.1", {})[0], 401)
        masuk = b.handle("POST", "/api/login", {"email": "faz@contoh.my", "password": "kata laluan panjang"}, None, "2.2.2.2", {})
        self.assertEqual(masuk[0], 200)
        self.assertEqual(b.handle("GET", "/api/rooms/" + rid, None, masuk[2], "1.1.1.1", {})[0], 200)
        self.assertEqual((len(b.uji.senarai()), b.misi.senarai(SEKARANG)["misi"][0]["tajuk"]), (1, "Kaji kraf"))
        nama = b.sebelum_pulih(self.folder)
        self.assertEqual(len(nama), 1)
        b.pulih(fail, self.folder)  # pemulihan kedua tidak menulis ganti salinan pertama
        self.assertEqual(len(b.sebelum_pulih(self.folder)), 2)
        b.pulih(b.sebelum_pulih(self.folder, nama[0]), self.folder)
        self.assertEqual([r["email"] for r in b.db.all("SELECT email FROM users")], ["lain@contoh.my"])

    def test_fail_salah_ditolak_tanpa_menyentuh_data(self):
        self.daftar(self.app, self.outbox, "faz@contoh.my")
        fail = self.app.sandaran()
        os.environ["MESSAGES_KEY"] = K2
        lain = self.app.sandaran()
        os.environ["MESSAGES_KEY"] = K1
        kosong = sandaran.TANDA + sulit._fernet().encrypt(b"bukan zip")
        for x in (b"", b"abc", fail[:-20], fail[:200] + bytes([fail[200] ^ 1]) + fail[201:], lain, kosong, sandaran.TANDA):
            with self.assertRaises(sandaran.SandaranError):
                self.app.pulih(x, self.folder)
        self.assertEqual(self.app.db.one("SELECT COUNT(*) AS n FROM users")["n"], 1)
        self.assertEqual(self.app.sebelum_pulih(self.folder), [])

    def test_gagal_di_tengah_mengembalikan_data_asal(self):
        fail = self.app.sandaran()
        self.daftar(self.app, self.outbox, "faz@contoh.my")
        self.app._sedia = lambda: 1 / 0
        with self.assertRaises(sandaran.SandaranError):
            self.app.pulih(fail, self.folder)
        self.assertEqual(self.app.db.one("SELECT email FROM users")["email"], "faz@contoh.my")

    def test_salinan_dihadkan_dan_laluan_lain_ditolak(self):
        fail = self.app.sandaran()
        for _ in range(7):
            self.app.pulih(fail, self.folder)
        nama = self.app.sebelum_pulih(self.folder)
        self.assertEqual(len(nama), sandaran.SIMPAN)
        lama = os.path.join(self.folder, nama[0])
        os.utime(lama, (1, 1))
        self.assertNotIn(nama[0], self.app.sebelum_pulih(self.folder))
        for x in ("../a-akaun.db", "a-akaun.db", "senarai/..", nama[0]):
            with self.assertRaises(sandaran.SandaranError):
                self.app.sebelum_pulih(self.folder, x)

    def test_sandaran_versi_lama_dilengkapkan(self):
        for t in ("agent_notes", "room_summaries"):
            self.app.db.conn.execute("DROP TABLE " + t)
        fail = self.app.sandaran()
        b, _ = self.bina("b")
        b.pulih(fail, self.folder)
        self.assertEqual(b.db.one("SELECT COUNT(*) AS n FROM agent_notes")["n"], 0)

    def test_data_melebihi_had_tidak_memberi_fail_rosak(self):
        had, sandaran.MAKS = sandaran.MAKS, 100
        try:
            with self.assertRaises(sandaran.SandaranError):
                self.app.sandaran()
        finally:
            sandaran.MAKS = had

    def test_daftar_dikunci_kepada_satu_emel(self):
        self.app.emel_sahaja = "faz@contoh.my"
        badan = {"email": "lain@contoh.my", "password": "kata laluan panjang", "display_name": "x", "terms_consent": True, "privacy_consent": True, "saving_consent": True}
        lain = self.app.handle("POST", "/api/register", badan, None, "1.1.1.1", {})
        pendek = [self.app.handle("POST", "/api/register", dict(badan, email=e, password="x"), None, "1.1.1.1", {})[:2] for e in ("lain@contoh.my", "faz@contoh.my")]
        self.assertEqual(pendek[0], pendek[1])  # jawapan tidak mendedahkan emel mana yang dibenarkan
        self.assertEqual(lain[0], 202)
        self.assertEqual((self.outbox.messages, self.app.db.one("SELECT COUNT(*) AS n FROM users")["n"]), ([], 0))
        self.assertEqual(self.daftar(self.app, self.outbox, "Faz@Contoh.my")[0], 200)

    def test_penjaga_berkala_membuang_yang_lama(self):
        lama, separuh, baru = (os.path.join(self.folder, n) for n in ("sebelum-pulih-20260101-000000.roumlab", "sebelum-pulih-20260101-000001.roumlab.tmp", "sebelum-pulih-20260101-000002.roumlab"))
        for p in (lama, separuh, baru):
            open(p, "wb").close()
        for p in (lama, separuh):
            os.utime(p, (1, 1))
        jam = [1000.0]
        self.app.limiter = auth.RateLimiter(clock=lambda: jam[0])
        self.app.limiter.allow("x", "1.1.1.1", 5)
        jam[0] += 23 * 3600 + 1
        self.app.limiter.allow("x", "2.2.2.2", 5)
        henti = threading.Event()
        henti.set()
        server._penjaga(self.app, self.folder, henti)
        self.assertEqual([os.path.exists(p) for p in (lama, separuh, baru)], [False, False, True])
        self.assertEqual(len(self.app.limiter.hits), 1)

    def test_henti_ai_dan_kos_tidak_hilang(self):
        fail = self.app.sandaran()
        tetapan.set_flag(self.app.db, tetapan.STOP_AI, True)
        self.app.db.execute("INSERT INTO daily_costs (date, model, cost_micro_usd) VALUES ('2026-12-25', 'haiku', 500)")
        self.app.pulih(fail, self.folder)
        self.assertTrue(tetapan.get_flag(self.app.db, tetapan.STOP_AI))
        self.assertEqual(self.app.db.one("SELECT cost_micro_usd AS c FROM daily_costs")["c"], 500)

    def test_http_sesi_ip_dan_binari(self):
        srv = server.Pelayan(("127.0.0.1", 0), server.make_handler(Store(":memory:"), "t" * 30, {"public": str, "internal": str}, None, self.app, True, None, "X-Real-IP", self.folder))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        asas = "http://127.0.0.1:%d" % srv.server_address[1]

        def minta(laluan, data=None, **k):
            try:
                with urllib.request.urlopen(urllib.request.Request(asas + laluan, data, {a.replace("_", "-"): b for a, b in k.items()})) as r:
                    return r.status, r.read(), r.headers
            except urllib.error.HTTPError as e:
                return e.code, e.read(), e.headers
        J = {"Content_Type": "application/json"}
        B = {"Content_Type": "application/octet-stream"}
        self.assertEqual(minta("/api/admin/sandaran")[0], 403)
        self.assertEqual(minta("/api/admin/sandaran/pulih", b"x", **B)[0], 403)
        for _ in range(server.ADMIN_CUBAAN_IP):
            self.assertEqual(minta("/api/admin/masuk", b'{"token":"salah"}', X_Real_IP="9.9.9.9", X_Forwarded_For="1.2.3.4, 5.6.7.8", **J)[0], 403)
        self.assertEqual(minta("/api/admin/masuk", b'{"token":"%s"}' % (b"t" * 30), X_Real_IP="9.9.9.9", X_Forwarded_For="0.0.0.1", **J)[0], 429)  # IP daripada X-Real-IP sahaja
        for i in range(server.ADMIN_CUBAAN_IP):
            minta("/api/admin/masuk", b'{"token":"salah"}', X_Real_IP="2001:db8::%d" % i, **J)
        self.assertEqual(minta("/api/admin/masuk", b'{"token":"salah"}', X_Real_IP="2001:db8::ffff", **J)[0], 429)  # satu /64 satu pelanggan
        s, _, h = minta("/api/admin/masuk", b'{"token":"%s"}' % (b"t" * 30), X_Real_IP="8.8.8.8", X_Forwarded_For="1.2.3.4, 5.6.7.8", **J)
        kuki = {"Cookie": h["Set-Cookie"].split(";")[0]}
        s, fail, h = minta("/api/admin/sandaran", **kuki)
        self.assertEqual((s, h["Content-Type"]), (200, "application/octet-stream"))
        self.assertIn(".roumlab", h["Content-Disposition"])
        self.assertEqual(minta("/api/admin/sandaran/pulih", fail, **J, **kuki)[0], 415)
        self.assertEqual(minta("/api/admin/sandaran/pulih", fail, **B, **kuki)[0], 200)
        self.assertEqual(minta("/api/admin/sandaran/pulih", b"abc", **B, **kuki)[0], 400)
        self.assertEqual(minta("/api/admin/sandaran/pulih", **kuki)[0], 404)
        nama = json.loads(minta("/api/admin/sandaran?salinan=senarai", **kuki)[1])["salinan"][0]
        self.assertTrue(minta("/api/admin/sandaran?salinan=" + nama, **kuki)[1].startswith(sandaran.TANDA))
        self.assertEqual(minta("/api/admin/sandaran?salinan=../akaun.db", **kuki)[0], 400)
        srv.shutdown()


if __name__ == "__main__":
    unittest.main()
