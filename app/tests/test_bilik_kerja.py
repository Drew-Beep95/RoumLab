"""Bilik kerja dalaman (Faz setuju 2026-12-24): log masuk, sembang ujian, papan sebenar, soalan tak terjawab dan keselamatan."""
import datetime as dt, json, os, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from app import api, auth, build_command_room, channel, cost, messages, pantau, quota, server, tetapan, uji_dalaman
from app.db import DB
from app.metrics import Store
from app.tests.fakes import FakeHaiku, good_reply
from app.tests.test_catatan import Memori
from app.tests.test_channel import HARGA, RECORDS, SEKARANG

TOKEN = "token-ujian-yang-panjang"


def jawab(*balasan):
    model = FakeHaiku(list(balasan) or [good_reply()])
    return lambda db, uid, rid, q, now: channel.answer(db, uid, rid, q, now, RECORDS, model, HARGA)


class Asas(Memori):  # menyediakan MESSAGES_KEY, self.db (pangkalan akaun), self.a dan self.room
    def setUp(self):
        super().setUp()
        self.uji_db = DB()
        self.addCleanup(self.uji_db.close)
        self.bilik = uji_dalaman.Bilik(self.uji_db, self.db, RECORDS)
        self.app = api.App(self.db, auth.Outbox(), clock=lambda: SEKARANG, uji=self.bilik)


class TestSembangUjian(Asas):
    def test_pratonton_tanpa_claude_tidak_mereka_jawapan(self):
        r = self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.assertEqual((r["cara"], r["pratonton"], r["tokens_in"], r["kos_usd"]), ("Fakta", True, 0, "0.0000"))
        self.assertTrue(r["figures"])
        for f in r["figures"]:
            self.assertTrue(f["source"] and f["status_label"], f)
        for q, cara in (("Buat caption kedai kek", "Kerja"), ("Nasihat pelaburan saham", "Ditolak"), ("hari ini hujan lebat", "Luar skop")):
            self.assertEqual(self.bilik.tanya(None, q, SEKARANG)["cara"], cara, q)

    def test_dengan_model_kos_masuk_bajet_tetapi_bukan_pengguna(self):
        self.bilik.jawab = jawab()
        sebelum = self.app.admin("GET", "/api/admin/panel")[1]["users"]
        r = self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.assertEqual((r["cara"], r["tokens_in"], r["tokens_out"], r["pratonton"]), ("Fakta", 120, 60, False))
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 180)
        self.bilik.tanya(r["room_id"], "Berapa modal kedai makan?", SEKARANG)
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 360)  # jumlah lama tidak dikira dua kali
        self.assertEqual(self.app.admin("GET", "/api/admin/panel")[1]["users"], sebelum)
        papan = self.app.admin("GET", "/api/admin/papan")[1]
        self.assertEqual((sum(papan["soalan"]), papan["industri"], papan["uji"]["jumlah"]), (0, [], 2))

    def test_cara_kerja_dan_susulan_dikenal(self):
        self.bilik.jawab = jawab("Kek lembut untuk minum petang.", "Kek lembut.")
        r = self.bilik.tanya(None, "Buat caption kedai kek", SEKARANG)
        self.assertEqual((r["cara"], self.bilik.tanya(r["room_id"], "Pendekkan lagi", SEKARANG)["cara"]), ("Kerja", "Kerja"))

    def test_henti_kecemasan_dan_bajet_syarikat_berkuat_kuasa(self):
        self.bilik.jawab = jawab()
        tetapan.set_flag(self.db, tetapan.STOP_AI, True)
        self.assertEqual(self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)["text"], cost.MSG_BUSY)
        tetapan.set_flag(self.db, tetapan.STOP_AI, False)
        self.db.execute("INSERT INTO daily_costs (date, model, cost_micro_usd) VALUES ('2026-10-01','haiku',200000000)")
        self.assertEqual(self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)["text"], cost.MSG_BUSY)

    def test_kos_dicatat_walaupun_saluran_gagal(self):
        def rosak(db, uid, rid, q, now):
            cost.record_call(db, now, "haiku", 10, 5, HARGA)
            raise RuntimeError("x")
        self.bilik.jawab = rosak
        self.assertEqual(self.app.admin("POST", "/api/admin/uji", {"text": "Berapa modal kedai makan?"})[0], 500)
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 15)

    def test_tanda_nota_tapis_dan_padam(self):
        a, b = (self.bilik.tanya(None, q, SEKARANG)["id"] for q in ("Berapa modal kedai makan?", "Buat caption kedai kek"))
        minta = lambda laluan, badan: self.app.admin("POST", "/api/admin/uji" + laluan, badan)
        self.assertEqual(minta("/tanda", {"id": a, "tanda": "tak_kena", "nota": "terlalu panjang, tel 012-3456789"})[0], 200)
        r = self.app.admin("GET", "/api/admin/uji", query={"tanda": "tak_kena"})[1]["ujian"]
        self.assertEqual([(x["id"], x["nota"]) for x in r], [(a, "terlalu panjang, tel [nombor telefon]")])
        for badan in ({"id": a, "tanda": "lain"}, {"id": "tiada", "tanda": "bagus"}, {"id": a, "tanda": "bagus", "nota": "x" * 501}):
            self.assertEqual(minta("/tanda", badan)[0], 400, badan)
        self.assertEqual(minta("/padam", {})[0], 400)
        self.assertEqual(minta("/padam", {"semua": True})[1], {"dipadam": 2})
        self.assertEqual(self.uji_db.one("SELECT COUNT(*) AS n FROM rooms")["n"], 0)

    def test_padam_semua_tidak_menyentuh_akaun_sebenar(self):
        self.bilik.db = self.db  # seolah-olah kedua-dua pangkalan tersalah disambung kepada fail yang sama
        with self.db.lock:
            self.db.conn.executescript(uji_dalaman.SCHEMA)
        n = self.db.one("SELECT COUNT(*) AS n FROM users")["n"]
        self.bilik._ruangan(None, SEKARANG)
        self.bilik.padam()
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM users")["n"], n)

    def test_simpanan_disulitkan_dan_data_peribadi_ditutup(self):
        r = self.bilik.tanya(None, "Buat poster kek, hubungi 012-3456789", SEKARANG)
        self.assertNotIn("3456789", json.dumps(r))
        mentah = " ".join(str(tuple(x)) for x in self.uji_db.all("SELECT * FROM ujian"))
        self.assertNotIn("poster", mentah)

    def test_tanpa_pangkalan_ujian_atau_kunci(self):
        self.app.uji = None
        self.assertEqual(self.app.admin("GET", "/api/admin/uji")[0], 400)
        self.app.uji = self.bilik
        kunci = os.environ.pop("MESSAGES_KEY")
        try:
            self.assertEqual(self.app.admin("POST", "/api/admin/uji", {"text": "Berapa modal kedai makan?"})[0], 503)
        finally:
            os.environ["MESSAGES_KEY"] = kunci


class TestPapan(Asas):
    def test_kosong_ialah_sifar_bukan_contoh(self):
        r = self.app.admin("GET", "/api/admin/papan")[1]
        self.assertEqual((sum(r["aktif"]), sum(r["soalan"]), r["industri"], r["topik"], r["tak_terjawab"], r["model"]), (0, 0, [], [], [], False))
        self.assertFalse(any(x["amaran"] for x in r["keselamatan"]))

    def test_soalan_pengguna_dikira_tanpa_teks(self):
        hasil = {"Berapa sewa rahsia Encik Ali di kedai makan?": {"ok": False, "code": "no_data", "status": 200, "message": "x"}, "Berapa modal kedai makan?": {"ok": True, "text": "x"},
                 "Lesen kedai makan": {"ok": False, "code": "busy", "status": 503, "message": "x"}}
        self.app.jawab = lambda db, uid, rid, q, now: (messages.save_message(db, uid, rid, "user", q, now), hasil[q])[1]
        s = auth.create_session(self.db, self.a, SEKARANG)
        for q in hasil:
            self.app.handle("POST", "/api/rooms/%s/messages" % self.room, {"text": q}, s)
        r = self.app.admin("GET", "/api/admin/papan")[1]
        self.assertEqual((r["soalan"][-1], r["aktif"][-1], r["aktif_unik"]), (2, 1, 1))
        self.assertEqual(sum(r["soalan"]), sum(n for _, n in r["topik"]))  # ralat sistem (busy) tidak dikira
        self.assertEqual(r["tak_terjawab"], [["Sewa dan tempat (Makanan dan minuman)", 1]])
        self.assertEqual(sorted(r["topik"]), [["Modal", 1], ["Sewa dan tempat", 1]])
        semua = " ".join(str(tuple(x)) for x in self.db.all("SELECT * FROM question_topics"))
        self.assertNotIn("Ali", semua)
        self.assertNotIn(self.a, semua)

    def test_hari_ikut_waktu_malaysia(self):
        lewat = dt.datetime(2026, 10, 21, 17, 0)  # 01:00 pagi 22 Oktober di Malaysia
        messages.save_message(self.db, self.a, self.room, "user", "x", lewat)
        self.assertEqual(pantau.ringkasan(self.db, SEKARANG)["aktif"][-2:], [0, 1])

    def test_isyarat_keselamatan(self):
        for _ in range(3):
            self.app.handle("POST", "/api/login", {"email": "a@contoh.my", "password": "salah"}, ip="1.2.3.4")
        for _ in range(3):
            self.app.isyarat(pantau.ADMIN_GAGAL)
        r = {x["nama"]: x for x in pantau.keselamatan(self.db, SEKARANG)}
        self.assertEqual((r["Log masuk pengguna gagal"]["hari_ini"], r["Log masuk pengguna gagal"]["amaran"]), ("3", False))
        self.assertTrue(r["Token bilik kerja salah"]["amaran"])
        self.assertNotIn("1.2.3.4", " ".join(str(tuple(x)) for x in self.db.all("SELECT * FROM security_events")))
        self.db.execute("INSERT INTO daily_costs (date, model, cost_micro_usd) VALUES ('2026-10-22','haiku',11000000)")
        self.assertTrue(pantau.keselamatan(self.db, SEKARANG)[-1]["amaran"])

    def test_baris_lama_dibuang(self):
        pantau.catat_keselamatan(self.db, pantau.KOD_SALAH, SEKARANG - dt.timedelta(days=100))
        pantau.catat_keselamatan(self.db, pantau.KOD_SALAH, SEKARANG)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM security_events")["n"], 1)


class TestPintu(Asas):
    def setUp(self):
        super().setUp()
        pages = {"public": lambda: "awam", "internal": lambda: "<p>rahsia dalaman</p><script>let a = 1;</script>"}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(Store(":memory:"), TOKEN, pages, lambda: {}, self.app))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.port = srv.server_port

    def minta(self, laluan, badan=None, **pengepala):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, laluan), data=None if badan is None else json.dumps(badan).encode(),
                                     headers=dict({"Content-Type": "application/json"}, **pengepala))
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read().decode(), r.headers
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode(), e.headers

    def test_masuk_dengan_kuki_dan_keluar(self):
        s, isi, h = self.minta("/internal")
        self.assertEqual(s, 403)
        self.assertIn("Token admin", isi)
        self.assertNotIn("rahsia dalaman", isi)
        s, _, h = self.minta("/api/admin/masuk", {"token": TOKEN})
        kuki = h["Set-Cookie"]
        self.assertEqual(s, 200)
        for x in ("HttpOnly", "Secure", "SameSite=Strict"):
            self.assertIn(x, kuki)
        self.assertNotIn(TOKEN, kuki)
        k = {"Cookie": kuki.split(";")[0]}
        s, isi, h = self.minta("/internal", **k)
        self.assertEqual((s, "rahsia dalaman" in isi), (200, True))
        self.assertIn("sha256-", h["Content-Security-Policy"])
        self.assertNotIn("script-src 'unsafe-inline'", h["Content-Security-Policy"])
        self.assertEqual(self.minta("/api/admin/papan", **k)[0], 200)
        self.assertEqual(self.minta("/api/admin/keluar", {}, **k)[0], 200)
        self.assertEqual(self.minta("/api/admin/papan", **k)[0], 403)

    def test_semua_laluan_admin_tertutup_tanpa_sesi(self):
        for laluan in ("/api/admin/papan", "/api/admin/uji", "/api/admin/panel", "/api/admin/metrics", "/api/admin/kapasiti", "/api/admin/misi", "/api/admin/tiada"):
            for x in (laluan, laluan + "?token=" + TOKEN):
                self.assertEqual(self.minta(x)[0], 403, x)
        for laluan in ("/api/admin/uji", "/api/admin/uji/tanda", "/api/admin/uji/padam", "/api/admin/misi", "/api/admin/misi/putuskan", "/api/admin/misi/status", "/api/admin/misi/betulkan", "/api/admin/misi/laporan", "/api/admin/misi/nilai", "/api/admin/misi/batal", "/api/admin/switches", "/api/lokasi/gps"):
            self.assertEqual(self.minta(laluan, {})[0], 403, laluan)
        self.assertEqual(self.minta("/internal?token=" + TOKEN)[0], 403)

    def test_had_cubaan_token_salah(self):
        for _ in range(server.ADMIN_CUBAAN_IP):
            self.assertEqual(self.minta("/api/admin/masuk", {"token": "salah"})[0], 403)
        self.assertEqual(self.minta("/api/admin/masuk", {"token": TOKEN})[0], 429)
        self.assertEqual(self.minta("/api/admin/papan", **{"X-Admin-Token": TOKEN})[0], 403)  # pengepala tidak memintas had
        self.assertEqual(self.db.one("SELECT count FROM security_events WHERE kind='admin_gagal'")["count"], server.ADMIN_CUBAAN_IP)

    def test_sekatan_tamat_selepas_15_minit_dan_ikut_ip(self):
        jam = [1000.0]
        s = server.SesiAdmin(TOKEN, clock=lambda: jam[0])
        for _ in range(server.ADMIN_CUBAAN_IP):
            s.padan("salah", "1.1.1.1")
        self.assertEqual((s.padan(TOKEN, "1.1.1.1"), s.padan(TOKEN, "2.2.2.2")), (False, True))
        jam[0] += 901
        self.assertTrue(s.padan(TOKEN, "1.1.1.1"))

    def test_sesi_tamat(self):
        jam = [1000.0]
        s = server.SesiAdmin(TOKEN, clock=lambda: jam[0])
        k = s.buka()
        self.assertTrue(s.sah(k))
        jam[0] += server.ADMIN_JAM * 3600 + 1
        self.assertFalse(s.sah(k))


class TestHalaman(unittest.TestCase):
    def test_tiada_data_contoh_atau_permintaan_ke_luar(self):
        html = build_command_room.html_string()
        for x in ("SAMPLE", "DATA CONTOH", "tag-sample", "fonts.googleapis", "jenama belum dipilih", "Marketing Tools: Bilik"):
            self.assertNotIn(x, html, x)
        self.assertIn("RoumLab: Bilik kerja", html)
        self.assertEqual(server.csp_dalaman(html).count("sha256-"), 1)
