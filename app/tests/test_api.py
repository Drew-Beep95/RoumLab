"""API peringkat 1b: daftar, sahkan, log masuk, 2FA, ruangan, mesej, kuota, padam akaun, pengasingan pengguna, panel admin dan HTTP."""
import datetime as dt, json, os, tempfile, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from unittest import mock
from app import access, api, auth, channel, cost, gate, ingatan, limits, messages, sulit, tetapan, totp
from app.db import DB
from app.kb import load
from app.metrics import Store
from app.server import make_handler, muat_web
from app.tests.fakes import FakeHaiku, good_reply

T0 = dt.datetime(2026, 12, 24, 4, 0, 0)
PW = "kata laluan yang panjang dan unik 2026"
HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})  # harga ujian sahaja
RECORDS = load(as_of="2026-10-01")


class Asas(unittest.TestCase):
    def setUp(self):
        kos = mock.patch.object(auth, "SCRYPT_N", 2 ** 10)
        kos.start()
        self.addCleanup(kos.stop)
        env = mock.patch.dict(os.environ, {totp.KEY_ENV: totp.generate_key()})
        env.start()
        self.addCleanup(env.stop)
        self.db = DB()
        self.addCleanup(self.db.close)
        self.box = auth.Outbox()
        self.app = api.App(self.db, self.box, auth.RateLimiter(clock=lambda: 1000.0), clock=lambda: T0)

    def call(self, method, path, body=None, token=None, **kw):
        return self.app.handle(method, path, body, token, kw.pop("ip", "1.1.1.1"), kw.pop("query", None))

    def badan(self, emel, **lain):
        return dict({"email": emel, "password": PW, "display_name": "Faz", "terms_consent": True, "privacy_consent": True, "saving_consent": True}, **lain)

    def pautan(self):
        return self.box.messages[-1]["body"].split("t=")[1].split()[0]

    def masuk(self, emel="a@contoh.my"):
        self.assertEqual(self.call("POST", "/api/register", self.badan(emel), ip="ip-" + emel)[0], 202)
        self.assertEqual(self.call("POST", "/api/verify", {"token": self.pautan()})[0], 200)
        status, _, token = self.call("POST", "/api/login", {"email": emel, "password": PW}, ip="ip-" + emel)
        self.assertEqual(status, 200)
        return token

    def ruangan(self, token, **body):
        status, data, _ = self.call("POST", "/api/rooms", body, token)
        self.assertEqual(status, 201, data)
        return data["room_id"]


class TestAkaun(Asas):
    def test_daftar_perlu_persetujuan_dan_direkodkan(self):
        for hilang in ("terms_consent", "privacy_consent", "saving_consent"):
            status, data, _ = self.call("POST", "/api/register", self.badan("a@contoh.my", **{hilang: False}))
            self.assertEqual((status, data["error"]), (400, api.MSG_CONSENT))
        self.assertEqual(self.db.one("SELECT COUNT(*) n FROM users")["n"], 0)
        self.masuk()
        self.assertEqual([r["kind"] for r in self.db.all("SELECT kind FROM consents ORDER BY kind")], ["privasi", "simpan_perbualan", "terma"])

    def test_emel_sedia_ada_jawapan_sama_dan_log_masuk_gagal_sebelum_sah(self):
        a = self.call("POST", "/api/register", self.badan("a@contoh.my"))
        self.assertEqual(self.call("POST", "/api/login", {"email": "a@contoh.my", "password": PW})[0], 401)
        self.assertEqual(self.call("POST", "/api/register", self.badan("a@contoh.my"))[:2], a[:2])

    def test_log_keluar_dan_set_semula_kata_laluan(self):
        token = self.masuk()
        self.assertEqual(self.call("POST", "/api/logout", {}, token), (204, None, ""))
        self.assertEqual(self.call("GET", "/api/rooms", token=token)[0], 401)
        self.assertEqual(self.call("POST", "/api/password/forgot", {"email": "a@contoh.my"})[0], 202)
        baharu = PW + " baharu"
        self.assertEqual(self.call("POST", "/api/password/reset", {"token": self.pautan(), "password": baharu})[0], 200)
        self.assertEqual(self.call("POST", "/api/login", {"email": "a@contoh.my", "password": baharu})[0], 200)

    def test_dua_faktor(self):
        token = self.masuk()
        self.assertEqual(self.call("POST", "/api/2fa/setup", {}, token)[0], 400)  # sesi sahaja tidak cukup
        _, data, _ = self.call("POST", "/api/2fa/setup", {"password": PW}, token)
        kod = totp.code_at(data["secret"], T0)
        status, r, _ = self.call("POST", "/api/2fa/enable", {"code": kod}, token)
        self.assertEqual((status, len(r["recovery_codes"])), (200, 10))
        status, r2, _ = self.call("POST", "/api/login", {"email": "a@contoh.my", "password": PW})
        self.assertEqual((status, r2["needs_code"]), (401, True))
        pulih = r["recovery_codes"]
        self.assertEqual(self.call("POST", "/api/login", {"email": "a@contoh.my", "password": PW, "code": pulih[0]})[0], 200)
        self.assertEqual(self.call("DELETE", "/api/account", {"password": PW}, token)[0], 400)  # 2FA aktif: kod wajib
        self.assertEqual(self.call("POST", "/api/2fa/disable", {"password": PW, "code": pulih[1]}, token)[0], 204)

    def test_padam_akaun_membuang_semua_data_milik_pengguna_sahaja(self):
        a, b = self.masuk("a@contoh.my"), self.masuk("b@contoh.my")
        ra, rb = self.ruangan(a), self.ruangan(b)
        self.call("DELETE", "/api/rooms/" + self.ruangan(a), {}, a)
        self.assertEqual(self.call("DELETE", "/api/account", {"password": "salah sekali kata laluan"}, a)[0], 400)
        self.assertEqual(self.call("DELETE", "/api/account", {"password": PW}, a), (204, None, ""))
        self.assertEqual(self.call("GET", "/api/rooms", token=a)[0], 401)
        self.assertIsNone(self.db.one("SELECT 1 FROM users WHERE email='a@contoh.my'"))
        self.assertIsNone(self.db.one("SELECT 1 FROM login_tokens WHERE email='a@contoh.my'"))
        for t in ("sessions", "rooms", "consents", "deleted_rooms"):
            self.assertIsNone(self.db.one("SELECT 1 FROM %s WHERE user_id NOT IN (SELECT id FROM users)" % t), t)
        self.assertEqual(self.call("GET", "/api/rooms/" + rb, token=b)[0], 200)
        self.assertIsNone(self.db.one("SELECT 1 FROM rooms WHERE id=?", (ra,)))


class TestMemori(Asas):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {sulit.KEY_ENV: sulit.generate_key()})
        env.start()
        self.addCleanup(env.stop)
        self.model = FakeHaiku(["Industri kedai kopi."] * 3)
        self.app.ringkas = lambda db, uid, rid, now: ingatan.tutup_ruangan(db, uid, rid, now, self.model, HARGA)

    def tutup(self, t):
        rid = self.call("POST", "/api/rooms", {"title": "x"}, t)[1]["room_id"]
        uid = access.require_session(self.db, t, T0)
        messages.save_message(self.db, uid, rid, "user", "Modal kedai kopi", T0)
        messages.save_message(self.db, uid, rid, "assistant", "Jawapan.", T0, model="haiku", input_tokens=1, output_tokens=1)
        self.assertEqual(self.call("POST", "/api/rooms/%s/close" % rid, {}, t)[0], 204)
        return self.db.one("SELECT COUNT(*) AS n FROM room_summaries")["n"]

    def test_tutup_ruangan_mengikut_suis_memori_dan_matikan_memadam(self):
        t = self.masuk()
        self.assertEqual(self.tutup(t), 0)
        self.assertEqual(self.model.calls, [])
        self.call("POST", "/api/account/memory", {"on": True}, t)
        self.assertEqual(self.tutup(t), 1)
        self.call("POST", "/api/account/memory", {"on": False}, t)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM room_summaries")["n"], 0)

    def test_log_masuk_membuang_token_dan_sesi_tamat(self):
        self.masuk()
        self.db.execute("UPDATE login_tokens SET expires_at='2020-01-01T00:00:00'")
        self.call("POST", "/api/login", {"email": "a@contoh.my", "password": "salah"})
        self.assertIsNone(self.db.one("SELECT 1 FROM login_tokens"))


class TestSkrin(Asas):
    """Laluan yang ditambah untuk skrin pengguna (2026-12-24): butiran akaun, memori agent dan fail web."""

    def test_butiran_akaun_tanpa_emel(self):
        token = self.masuk()
        _, data, _ = self.call("GET", "/api/account", token=token)
        self.assertEqual(sorted(data), ["display_name", "fresh", "key", "learning", "memory", "power", "power_allowed", "totp_enabled"])
        self.assertRegex(data["key"], r"^[0-9a-f]{16}$")
        self.assertEqual((data["display_name"], data["memory"], data["totp_enabled"]), ("Faz", False, False))
        self.assertEqual(self.call("GET", "/api/account")[0], 401)

    def test_id_sokongan_perlu_kata_laluan(self):
        a, b = self.masuk(), self.masuk("b@contoh.my")
        self.assertEqual(self.call("POST", "/api/account/support", {"password": PW})[0], 401)
        self.assertEqual(self.call("POST", "/api/account/support", {}, a)[0], 400)
        self.assertEqual(self.call("POST", "/api/account/support", {"password": "salah sekali kata laluan"}, a)[0], 400)
        status, data, _ = self.call("POST", "/api/account/support", {"password": PW}, a)
        self.assertEqual(status, 200)
        self.assertRegex(data["support_id"], r"^.{4}-.{4}$")
        self.assertNotEqual(data, self.call("POST", "/api/account/support", {"password": PW}, b)[1])
        kod = [self.call("POST", "/api/account/support", {"password": "salah sekali kata laluan"}, a)[0] for _ in range(20)]
        self.assertEqual(kod[-1], 429)  # tekaan berulang disekat

    def test_memori_pilihan_dan_boleh_ditarik_balik(self):
        a = self.masuk()
        b = self.masuk("b@contoh.my")
        for on in (True, False, True):
            self.assertEqual(self.call("POST", "/api/account/memory", {"on": on}, a)[:2], (200, {"memory": on}))
            self.assertEqual(self.call("GET", "/api/account", token=a)[1]["memory"], on)
        self.assertFalse(self.call("GET", "/api/account", token=b)[1]["memory"])
        self.assertEqual(self.call("POST", "/api/account/memory", {"on": "ya"}, a)[0], 400)
        self.call("POST", "/api/register", self.badan("c@contoh.my", memory_consent=True), ip="lain")
        self.assertEqual(self.db.one("SELECT COUNT(*) n FROM consents WHERE kind='memori'")["n"], 2)

    def test_ruangan_kosong_dipakai_semula(self):
        a, b = self.masuk(), self.masuk("b@contoh.my")
        lain = self.ruangan(b, reuse_empty=True)
        satu = self.ruangan(a, title="Satu", reuse_empty=True)
        dua = self.ruangan(a, title="Dua", reuse_empty=True)
        self.assertEqual(satu, dua)
        self.assertNotEqual(satu, lain)  # ruangan pengguna lain tidak pernah dipakai
        self.assertEqual(self.call("GET", "/api/rooms/" + dua, token=a)[1]["title"], "Dua")
        self.assertEqual(self.call("GET", "/api/quota", token=a)[1]["rooms_remaining"], limits.REGISTERED_ROOMS_PER_MONTH - 1)
        self.call("POST", "/api/rooms/%s/close" % dua, {}, a)
        self.assertNotEqual(self.ruangan(a, reuse_empty=True), dua)
        self.assertNotEqual(self.ruangan(a), self.ruangan(a))  # tanpa pilihan ini, setiap ruangan baharu

    def test_fail_web_dihidang_dengan_pengepala_keselamatan(self):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "assets"))
            for nama, isi in (("index.html", "<p>skrin</p>"), ("assets/a.js", "1"), ("rahsia.env", "x")):
                with open(os.path.join(d, nama), "w") as f:
                    f.write(isi)
            web = muat_web(d)
        pages = {"public": lambda: "lama", "internal": lambda: "dalaman"}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Store(":memory:"), "t", pages, None, self.app, False, web))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def ambil(laluan):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d%s" % (srv.server_port, laluan)) as r:
                    return r.status, r.read().decode(), r.headers
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.read().decode(), e.headers
        for laluan in ("/", "/log-masuk", "/ruangan/" + "a" * 32, "/sahkan?t=x"):
            status, isi, h = ambil(laluan)
            self.assertEqual((status, isi), (200, "<p>skrin</p>"))
            self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
            self.assertNotIn("unsafe-inline", h["Content-Security-Policy"])
            self.assertEqual((h["Referrer-Policy"], h["Cache-Control"]), ("no-referrer", "no-store"))
        self.assertIn("immutable", ambil("/assets/a.js")[2]["Cache-Control"])
        for laluan in ("/rahsia.env", "/assets/tiada.js", "/../app/api.py", "/api/tiada"):
            self.assertEqual(ambil(laluan)[0], 404, laluan)
        self.assertEqual(ambil("/internal")[0], 403)


class TestRuangan(Asas):
    def test_cipta_cari_tukar_tajuk_tutup_padam(self):
        t = self.masuk()
        rid = self.ruangan(t, title="Kedai kopi")
        self.ruangan(t)
        self.assertEqual(len(self.call("GET", "/api/rooms", token=t)[1]["rooms"]), 2)
        self.assertEqual([r["title"] for r in self.call("GET", "/api/rooms", token=t, query={"q": "kopi"})[1]["rooms"]], ["Kedai kopi"])
        self.assertEqual(self.call("PATCH", "/api/rooms/" + rid, {"title": "Kedai teh"}, t)[0], 204)
        self.assertNotIn("Kedai teh", self.db.one("SELECT title FROM rooms WHERE id=?", (rid,))["title"])  # disulitkan
        self.assertEqual(self.call("GET", "/api/rooms/" + rid, token=t)[1]["title"], "Kedai teh")
        self.assertEqual(self.call("POST", "/api/rooms/%s/close" % rid, {}, t)[0], 204)
        self.assertEqual(self.call("POST", "/api/rooms/%s/messages" % rid, {"text": "modal"}, t)[0], 409)
        self.assertEqual(self.call("DELETE", "/api/rooms/" + rid, {}, t)[0], 204)
        self.assertEqual(self.call("GET", "/api/rooms/" + rid, token=t)[0], 403)

    def test_kos_kekal_jika_ruangan_dipadam_semasa_model_menjawab(self):
        t = self.masuk()
        rid = self.ruangan(t)
        uid = self.db.one("SELECT id FROM users")["id"]
        self.call("DELETE", "/api/rooms/" + rid, {}, t)
        with self.assertRaises(access.Forbidden):
            gate.settle(self.db, uid, rid, T0, [("haiku", 100, 50)], HARGA)
        self.assertEqual(cost.month_cost_micro(self.db, T0), 150)

    def test_padam_ruangan_tidak_memulangkan_kuota(self):
        t = self.masuk()
        ids = [self.ruangan(t) for _ in range(limits.REGISTERED_ROOMS_PER_MONTH)]
        self.call("DELETE", "/api/rooms/" + ids[0], {}, t)
        self.assertEqual(self.call("GET", "/api/quota", token=t)[1]["rooms_remaining"], 0)
        self.assertEqual(self.call("POST", "/api/rooms", {}, t)[0], 429)

    def test_pengguna_lain_ditolak_pada_setiap_laluan_ruangan(self):
        a, b = self.masuk("a@contoh.my"), self.masuk("b@contoh.my")
        rid = self.ruangan(a, title="Rahsia A")
        for method, path, body in (("GET", "", None), ("PATCH", "", {"title": "x"}), ("DELETE", "", {}), ("POST", "/close", {}),
                                   ("POST", "/messages", {"text": "hai"})):
            self.assertEqual(self.call(method, "/api/rooms/" + rid + path, body, b)[0], 403, (method, path))
        self.assertEqual(self.call("GET", "/api/rooms", token=b)[1]["rooms"], [])
        self.assertEqual(self.call("GET", "/api/rooms/" + rid, token=a)[1]["title"], "Rahsia A")

    def test_tanpa_model_503_dan_kuota_tidak_dikira(self):
        t = self.masuk()
        rid = self.ruangan(t)
        status, data, _ = self.call("POST", "/api/rooms/%s/messages" % rid, {"text": "modal kedai makan?"}, t)
        self.assertEqual((status, data["error"]), (503, api.MSG_NO_MODEL))
        self.assertEqual(self.db.one("SELECT message_count n FROM rooms")["n"], 0)

    def test_mesej_dengan_model_palsu_disimpan_dan_henti_kecemasan_menyekat(self):
        haiku = FakeHaiku([good_reply()])
        self.app.jawab = lambda db, uid, rid, q, now: channel.answer(db, uid, rid, q, now, RECORDS, haiku, HARGA)
        t = self.masuk()
        rid = self.ruangan(t)
        path = "/api/rooms/%s/messages" % rid
        status, data, _ = self.call("POST", path, {"text": "Berapa modal buka kedai makan?"}, t)
        self.assertEqual((status, data["ok"]), (200, True))
        self.assertEqual([m["role"] for m in self.call("GET", "/api/rooms/" + rid, token=t)[1]["messages"]], ["user", "assistant"])
        tetapan.set_flag(self.db, tetapan.STOP_AI, True)
        status, data, _ = self.call("POST", path, {"text": "Berapa modal buka kedai makan?"}, t)
        self.assertEqual((status, data["code"], len(haiku.calls)), (503, "busy", 1))


class TestPanel(Asas):
    def test_kod_suis_dan_ringkasan(self):
        status, r = self.app.admin("POST", "/api/admin/codes", {"count": limits.INVITE_BATCH_MAX // 2, "label": "beta-1"})
        self.assertEqual((status, len(r["codes"])), (201, 50))
        self.assertEqual(self.app.admin("POST", "/api/admin/codes/revoke", {"code": r["codes"][0]}), (200, {"revoked": 1}))
        self.assertEqual(self.app.admin("POST", "/api/admin/switches", {"name": "invite_code_required", "on": True})[0], 200)
        self.assertEqual(self.call("GET", "/api/config")[1], {"invite_code_required": True})
        self.assertEqual(self.call("POST", "/api/register", self.badan("a@contoh.my"))[0], 400)
        self.assertEqual(self.call("POST", "/api/register", self.badan("a@contoh.my", invite_code=r["codes"][1]))[0], 202)
        panel = self.app.admin("GET", "/api/admin/panel")[1]
        self.assertEqual(panel["users"], {"total": 1, "verified": 0, "cap": limits.BETA_USER_CAP})
        self.assertEqual(panel["cost"]["month_usd"], "0.00")
        self.assertNotIn("a@contoh.my", json.dumps(panel))
        self.assertEqual(self.app.admin("POST", "/api/admin/codes/revoke", {"label": "beta-1"}), (200, {"revoked": 48}))

    def test_input_buruk(self):
        for body in ({"count": 0, "label": "x"}, {"count": "5", "label": "x"}, {"count": 1}):
            self.assertEqual(self.app.admin("POST", "/api/admin/codes", body)[0], 400)
        for body in ({"name": "lain", "on": True}, {"name": "stop_ai", "on": "ya"}):
            self.assertEqual(self.app.admin("POST", "/api/admin/switches", body)[0], 400)


class TestHttp(Asas):
    def setUp(self):
        super().setUp()
        store = Store(":memory:", industries=["fnb"])
        pages = {"public": lambda: "", "internal": lambda: ""}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store, "rahsia-ujian", pages, api=self.app))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.base = "http://127.0.0.1:%d" % srv.server_address[1]

    def http(self, method, path, body=None, headers=None):
        h = dict({"Content-Type": "application/json"}, **(headers or {}))
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(), headers=h, method=method)
        try:
            r = urllib.request.urlopen(req)
            return r.status, r.read().decode(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), e.headers

    def test_kuki_sesi_dan_tolak_bukan_json(self):
        self.masuk()
        status, _, h = self.http("POST", "/api/login", {"email": "a@contoh.my", "password": PW})
        kuki = h["Set-Cookie"]
        self.assertEqual(status, 200)
        for bahagian in ("HttpOnly", "Secure", "SameSite=Strict"):
            self.assertIn(bahagian, kuki)
        sesi = {"Cookie": kuki.split(";")[0]}
        status, body, _ = self.http("POST", "/api/rooms", {}, sesi)
        rid = json.loads(body)["room_id"]
        self.assertEqual(status, 201)
        self.assertEqual(self.http("PATCH", "/api/rooms/" + rid, {"title": "Baru"}, sesi)[0], 204)
        self.assertEqual(self.http("POST", "/api/rooms", {}, dict(sesi, **{"Content-Type": "text/plain"}))[0], 415)
        self.assertEqual(self.http("GET", "/api/rooms")[0], 401)
        self.assertEqual(self.http("DELETE", "/api/rooms/" + rid, {}, sesi)[0], 204)

    def test_admin_perlu_token_dalam_pengepala(self):
        self.assertEqual(self.http("GET", "/api/admin/panel")[0], 403)
        self.assertEqual(self.http("GET", "/api/admin/panel?token=rahsia-ujian")[0], 403)
        self.assertEqual(self.http("POST", "/api/admin/switches", {"name": "stop_ai", "on": True})[0], 403)
        self.assertEqual(self.http("GET", "/api/admin/panel", headers={"X-Admin-Token": "rahsia-ujian"})[0], 200)
        self.assertFalse(tetapan.get_flag(self.db, tetapan.STOP_AI))


if __name__ == "__main__":
    unittest.main()
