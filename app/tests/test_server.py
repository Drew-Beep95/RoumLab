import json, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app.metrics import Store
from app.server import make_handler


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = Store(":memory:", industries=["fnb"])
        pages = {"public": lambda: "<p>awam</p>", "internal": lambda: "<p>dalam</p>"}
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.store, "rahsia-ujian", pages))
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, path, body=None, token=None):
        req = urllib.request.Request(self.base + path, data=body, headers={"Content-Type": "application/json"})
        if token:
            req.add_header("X-Admin-Token", token)
        try:
            r = urllib.request.urlopen(req)
            return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_halaman_awam_tanpa_token_dan_bilik_kerja_perlu_token(self):
        self.assertEqual(self.call("/")[0], 200)
        self.assertEqual(self.call("/internal")[0], 403)
        self.assertEqual(self.call("/internal", token="salah")[0], 403)
        self.assertEqual(self.call("/internal", token="rahsia-ujian")[0], 200)

    def test_peristiwa_dan_ringkasan(self):
        ev = json.dumps({"kind": "query", "source": "public", "client_id": "x1", "industries": ["fnb"], "topic": "modal"}).encode()
        self.assertEqual(self.call("/api/event", ev)[0], 200)
        self.assertEqual(self.call("/api/admin/metrics")[0], 403)
        code, body = self.call("/api/admin/metrics?days=3", token="rahsia-ujian")
        self.assertEqual(code, 200)
        self.assertEqual(sum(json.loads(body)["sources"]["public"]["queries"]), 1)

    def test_kapasiti_perlu_token_dan_tanpa_pangkalan_akaun_belum_ada(self):
        self.assertEqual(self.call("/api/admin/kapasiti")[0], 403)
        code, body = self.call("/api/admin/kapasiti", token="rahsia-ujian")
        self.assertEqual((code, json.loads(body)), (200, {"ada": False, "data": None}))

    def test_kapasiti_dengan_pangkalan_akaun_pulang_bilangan_sahaja(self):
        pages = {"public": lambda: "", "internal": lambda: ""}
        data = {"harian": [["2026-12-22", 2]], "puncak": 2, "mingguan_unik": 2, "akaun": 3}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.store, "t", pages, lambda: data))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/api/admin/kapasiti" % srv.server_address[1], headers={"X-Admin-Token": "t"})
            self.assertEqual(json.loads(urllib.request.urlopen(req).read()), {"ada": True, "data": data})
        finally:
            srv.shutdown()

    def test_input_buruk_ditolak(self):
        self.assertEqual(self.call("/api/event", b"{rosak")[0], 400)
        self.assertEqual(self.call("/api/event", b"x" * 3000)[0], 413)
        self.assertEqual(self.call("/api/event", json.dumps({"kind": "query", "source": "x", "client_id": "a"}).encode())[0], 400)
        self.assertEqual(self.call("/tiada")[0], 404)

    def test_gps_perlu_token_dan_persetujuan_dan_tidak_memulangkan_koordinat(self):
        badan = json.dumps({"lat": 6.12, "lon": 100.37, "setuju": True}).encode()
        self.assertEqual(self.call("/api/lokasi/gps", badan)[0], 403)
        code, body = self.call("/api/lokasi/gps", badan, token="rahsia-ujian")
        r = json.loads(body)
        self.assertEqual((code, r["ok"], r["negeri"], r["daerah"]), (200, True, "Kedah", "Kota Setar"))
        self.assertNotIn("100.37", body)
        tanpa = json.dumps({"lat": 6.12, "lon": 100.37}).encode()
        self.assertEqual(json.loads(self.call("/api/lokasi/gps", tanpa, token="rahsia-ujian")[1])["reason"], "persetujuan")

    def test_gps_input_buruk_ditolak(self):
        t = "rahsia-ujian"
        self.assertEqual(self.call("/api/lokasi/gps", b"{rosak", token=t)[0], 400)
        self.assertEqual(self.call("/api/lokasi/gps", b"[1]", token=t)[0], 400)
        self.assertEqual(self.call("/api/lokasi/gps", b"x" * 300, token=t)[0], 413)
        luar = json.dumps({"lat": 51.5, "lon": -0.12, "setuju": True}).encode()
        self.assertFalse(json.loads(self.call("/api/lokasi/gps", luar, token=t)[1])["ok"])
