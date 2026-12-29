"""Pelayan kecil (pustaka standard Python + SQLite): hidang halaman awam dan bilik kerja, terima kiraan, beri ringkasan dashboard.
Jalankan: python3 -m app.server   (lalai 127.0.0.1:8765, simpanan data/metrics.db; token admin dalam pemboleh ubah ADMIN_TOKEN).
Tiada kunci API; token admin hanya dalam persekitaran, tidak pernah dalam kod, fail atau alamat web: halaman log masuk menukarnya kepada kuki (Faz setuju 2026-12-24)."""
import argparse, base64, datetime as dt, hashlib, hmac, ipaddress, json, os, re, secrets, signal, sqlite3, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from .metrics import Store
from .kb import INDUSTRY_NAMES, load
from . import build_page, build_command_room, pilih_tempat, kapasiti, api as api_akaun, auth, pantau, sambungan, sandaran, sulit, uji_dalaman
from .claude import HARGA
from .db import DB

MAX_BODY = 2048
MAX_BODY_GPS = 256
MAX_BODY_GAMBAR = 3000000  # satu gambar base64 (`gambar.MAKS_TEKS`) dengan soalan; hanya jika `api.boleh_gambar`
MAX_BODY_API = 16384  # soalan paling panjang 2,000 aksara, dengan ruang untuk UTF-8 dan JSON
KUKI = "sesi"
KUKI_ADMIN, ADMIN_JAM = "bilik", 12  # sesi bilik kerja tamat selepas 12 jam (ANDAIAN), dan bila pelayan dimulakan semula
ADMIN_CUBAAN_IP, ADMIN_TETINGKAP, ADMIN_TOKEN_MIN = 5, 900, 20  # cubaan salah dalam 15 minit bagi satu IP, dan panjang token minimum bila pelayan terbuka ke luar (ANDAIAN)
LOG_MASUK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "internal", "log-masuk.html")
FON = (("Oxanium", "oxanium-latin-", "200 800"), ("Pixelify Sans", "pixelify-sans-latin-", "400 700"), ("Nunito", "nunito-latin-", "200 1000"))  # sama dengan skrin pengguna (Faz 2026-12-27)


def _fon(web):
    """CSS fon bagi bilik kerja daripada aset web; tanpa --web, fon sistem dipakai."""
    ada = [(nama, berat, next((k for k in web or () if k.startswith("/assets/" + awal) and k.endswith(".woff2")), "")) for nama, awal, berat in FON]
    return "".join("@font-face{font-family:'%s';font-weight:%s;font-display:swap;src:url(%s) format('woff2')}" % (nama, berat, k) for nama, berat, k in ada if k)


CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "manifest-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
JENIS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}
RATE = {}  # ip -> (tetingkap_mula, bilangan); 60 peristiwa seminit


def muat_web(folder):
    """Baca hasil `npm run build` (web/dist) ke ingatan: {laluan: (jenis, bait)}. Hanya fail dalam senarai ini boleh dihidang, jadi laluan
    seperti ../ tidak pernah menyentuh cakera."""
    fail = {}
    for akar, _, nama in os.walk(folder):
        for n in nama:
            p = os.path.join(akar, n)
            jenis = JENIS.get(os.path.splitext(n)[1])
            if jenis:
                with open(p, "rb") as f:
                    fail["/" + os.path.relpath(p, folder).replace(os.sep, "/")] = (jenis, f.read())
    if "/index.html" not in fail:
        raise SystemExit("Skrin pengguna belum dibina: jalankan npm ci dan npm run build dalam folder web.")
    return fail


def csp_dalaman(html):
    """CSP bilik kerja: hanya skrip yang ada dalam halaman itu sendiri (dikenal melalui cincangnya); tiada permintaan ke luar."""
    skrip = " ".join("'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() for s in re.findall(r"<script>(.*?)</script>", html, re.S))
    return "default-src 'none'; script-src %s; style-src 'unsafe-inline'; img-src data:; font-src 'self'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'" % (skrip or "'none'")


class SesiAdmin:
    """Sesi bilik kerja dalam ingatan sahaja; yang disimpan ialah cincang, bukan nilai kuki."""

    def __init__(self, token, clock=time.time):
        self.token, self.clock, self.sesi, self.had = token, clock, {}, auth.RateLimiter(ADMIN_TETINGKAP, clock)

    def disekat(self, ip):
        return self.had.count("admin", ip) >= ADMIN_CUBAAN_IP

    def padan(self, teks, ip):
        """Benar jika token betul dan IP itu belum disekat. Cubaan salah dikira."""
        if self.disekat(ip):
            return False
        ok = hmac.compare_digest(str(teks).encode("utf-8", "replace"), self.token.encode("utf-8"))
        if not ok:
            self.had.allow("admin", ip, ADMIN_CUBAAN_IP)
        return ok

    def buka(self):
        kini = self.clock()
        for k in [k for k, tamat in list(self.sesi.items()) if tamat <= kini]:
            self.sesi.pop(k, None)
        kuki = secrets.token_urlsafe(32)
        self.sesi[auth.hash_token(kuki)] = kini + ADMIN_JAM * 3600
        return kuki

    def sah(self, kuki):
        return bool(kuki) and self.sesi.get(auth.hash_token(kuki), 0) > self.clock()

    def tutup(self, kuki):
        self.sesi.pop(auth.hash_token(kuki or ""), None)


class Pelayan(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):  # lalai Python mencetak IP pelanggan; di sini jenis ralat sahaja (tiada IP disimpan)
        print("Ralat sambungan: %s" % getattr(sys.exc_info()[0], "__name__", "tidak diketahui"), file=sys.stderr)


def make_handler(store, admin_token, pages, kapasiti=None, api=None, percaya_proksi=False, web=None, kepala_ip="", folder=""):
    sesi_admin = SesiAdmin(admin_token) if admin_token else None

    class H(BaseHTTPRequestHandler):
        server_version = "MarketingToolsInternal"

        def log_message(self, *a):  # tiada log akses (tiada IP disimpan)
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8", extra=()):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            if not any(k == "Cache-Control" for k, _ in extra):
                self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _admin_ok(self):
            if not admin_token:  # tanpa token: hanya localhost langsung (bukan melalui proksi songsang)
                if self.headers.get("X-Forwarded-For") or self.headers.get("Forwarded"):
                    return False
                return self.client_address[0] in ("127.0.0.1", "::1")
            if sesi_admin.sah(self._kuki(KUKI_ADMIN)):
                return True
            return self._token_ok(self.headers.get("X-Admin-Token"))

        def _token_ok(self, teks):
            if not teks or sesi_admin.disekat(self._ip()):
                return False
            ok = sesi_admin.padan(teks, self._ip())
            if not ok and api:
                api.isyarat(pantau.ADMIN_GAGAL)
            return ok

        def _html_dalaman(self, status, html):
            self._send(status, html, "text/html; charset=utf-8", [("Content-Security-Policy", csp_dalaman(html)), ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY")])

        def _pintu_admin(self, path):
            """Log masuk dan log keluar bilik kerja. Token dihantar sekali dalam badan permintaan dan tidak disimpan oleh pelayar."""
            body, err = self._json_body()
            if err:
                return self._send(err[0], json.dumps({"error": err[1]}, ensure_ascii=False))
            kuki = "%s=%%s; Path=/; Max-Age=%%d; HttpOnly; Secure; SameSite=Strict" % KUKI_ADMIN
            if path == "/api/admin/keluar":
                if sesi_admin:
                    sesi_admin.tutup(self._kuki(KUKI_ADMIN))
                return self._send(200, '{"ok":true}', extra=[("Set-Cookie", kuki % ("", 0))])
            if not sesi_admin:
                return self._send(200, '{"ok":true}') if self._admin_ok() else self._send(403, '{"error":"Token admin belum ditetapkan pada pelayan."}')
            if sesi_admin.disekat(self._ip()):
                return self._send(429, '{"error":"Terlalu banyak cubaan. Cuba lagi selepas 15 minit."}')
            if not self._token_ok(body.get("token")):
                return self._send(403, '{"error":"Token tidak betul."}')
            return self._send(200, '{"ok":true}', extra=[("Set-Cookie", kuki % (sesi_admin.buka(), ADMIN_JAM * 3600))])

        def _ip(self):
            """IP pelanggan untuk had cubaan (tidak disimpan). Di belakang Railway, X-Real-IP; proksi lain, entri terakhir X-Forwarded-For."""
            if percaya_proksi and kepala_ip:  # Railway: X-Real-IP ditulis semula oleh proksinya; bilangan entri X-Forwarded-For tidak dijamin
                try:
                    a = ipaddress.ip_address((self.headers.get(kepala_ip) or "").strip())
                    return str(ipaddress.ip_network((a, 64), strict=False).network_address if a.version == 6 else a)  # satu pelanggan IPv6 memegang seluruh /64
                except ValueError:
                    return self.client_address[0]
            if percaya_proksi:
                last = (self.headers.get("X-Forwarded-For") or "").split(",")[-1].strip()
                if last:
                    return last
            return self.client_address[0]

        def _kuki(self, nama):
            for part in (self.headers.get("Cookie") or "").split(";"):
                name, _, value = part.strip().partition("=")
                if name == nama:
                    return value
            return None

        def _json_body(self, had=MAX_BODY_API):
            """(badan, None) atau (None, (status, mesej)). Permintaan yang mengubah data mesti application/json (menahan borang dari laman lain)."""
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return None, (415, "Content-Type mesti application/json")
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > had:
                    return None, (413, "saiz tidak sah")
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
                if not isinstance(body, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return None, (400, "JSON tidak sah")
            return body, None

        def _api(self, method):
            """Laluan akaun dan panel admin. Pulang False jika laluan bukan milik API ini (biar pengendali sedia ada urus)."""
            u = urlparse(self.path)
            admin = u.path.startswith("/api/admin/")
            if api is None or not u.path.startswith("/api/") or u.path in ("/api/event", "/api/lokasi/gps", "/api/admin/metrics", "/api/admin/kapasiti"):
                return False
            if admin and not self._admin_ok():
                self._send(403, '{"error":"Sesi bilik kerja tiada atau sudah tamat. Muat semula halaman untuk masuk."}')
                return True
            if u.path in ("/api/admin/sandaran", "/api/admin/sandaran/pulih"):
                self._sandaran(method, u.path)
                return True
            body = None
            if method != "GET":
                besar = not admin and int(self.headers.get("Content-Length") or 0 if (self.headers.get("Content-Length") or "").isdigit() else 0) > MAX_BODY_API
                body, err = self._json_body(MAX_BODY_GAMBAR if besar and api.boleh_gambar(u.path, self._kuki(KUKI)) else MAX_BODY_API)
                if err:
                    self._send(err[0], json.dumps({"error": err[1]}, ensure_ascii=False))
                    return True
            query = {k: v[0] for k, v in parse_qs(u.query).items()}
            if admin:
                status, data = api.admin(method, u.path, body, query)
                cookie = None
            else:
                status, data, cookie = api.handle(method, u.path, body, self._kuki(KUKI), self._ip(), query)
            extra = []
            if cookie is not None:
                age = auth.LOGIN_SESSION_EXPIRY_DAYS * 86400 if cookie else 0
                extra.append(("Set-Cookie", "%s=%s; Path=/; Max-Age=%d; HttpOnly; Secure; SameSite=Strict" % (KUKI, cookie, age)))
            self._send(status, b"" if data is None else json.dumps(data, ensure_ascii=False), extra=extra)
            return True

        def _sandaran(self, method, path):
            """Muat turun atau pulihkan fail sandaran (binari). Sesi admin sudah disemak oleh `_api`."""
            ralat = lambda kod, teks: self._send(kod, json.dumps({"error": teks}, ensure_ascii=False))
            if api.uji is None or not folder:
                return ralat(400, uji_dalaman.BELUM_SAMBUNG)
            try:
                if (method, path) == ("GET", "/api/admin/sandaran"):
                    lama = parse_qs(urlparse(self.path).query).get("salinan", [""])[0]
                    if lama == "senarai":
                        return self._send(200, json.dumps({"salinan": api.sebelum_pulih(folder)}))
                    if lama:
                        return self._send(200, api.sebelum_pulih(folder, lama), "application/octet-stream", [("Content-Disposition", 'attachment; filename="%s"' % lama)])
                    nama = "roumlab-sandaran-%s.roumlab" % (api.clock() + dt.timedelta(hours=8)).strftime("%Y-%m-%d-%H%M")
                    return self._send(200, api.sandaran(), "application/octet-stream", [("Content-Disposition", 'attachment; filename="%s"' % nama)])
                if (method, path) != ("POST", "/api/admin/sandaran/pulih"):
                    return ralat(404, "tiada")
                if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/octet-stream":
                    return ralat(415, "Content-Type mesti application/octet-stream")
                panjang = self.headers.get("Content-Length", "")
                if not panjang.isdigit() or not 0 < int(panjang) <= sandaran.MAKS:
                    self.close_connection = True
                    return ralat(413, "Fail sandaran terlalu besar.")
                return self._send(200, json.dumps({"dibuat": api.pulih(self.rfile.read(int(panjang)), folder)}))
            except sandaran.SandaranError as e:
                return ralat(400, str(e))
            except sulit.SulitError:
                return ralat(503, api_akaun.MSG_NO_KEY)
            except (OSError, sqlite3.Error):
                return ralat(500, "Pelayan tidak dapat menulis atau membaca pangkalan. Semak ruang storan.")

        def do_PUT(self):
            if not self._api("PUT"):
                self._send(404, '{"error":"tiada"}')

        def do_PATCH(self):
            if not self._api("PATCH"):
                self._send(404, '{"error":"tiada"}')

        def do_DELETE(self):
            if not self._api("DELETE"):
                self._send(404, '{"error":"tiada"}')

        def do_GET(self):
            u = urlparse(self.path)
            qs = parse_qs(u.query)
            if self._api("GET"):
                return
            if web and u.path != "/internal" and not u.path.startswith("/api/"):
                return self._web(u.path)
            if u.path == "/":
                return self._send(200, pages["public"](), "text/html; charset=utf-8")
            if u.path == "/internal":
                if not self._admin_ok():
                    with open(LOG_MASUK, encoding="utf-8") as f:
                        return self._html_dalaman(403, f.read().replace("/*FON*/", _fon(web)))
                return self._html_dalaman(200, pages["internal"]().replace("/*FON*/", _fon(web)))
            if u.path == "/api/admin/metrics":
                if not self._admin_ok():
                    return self._send(403, '{"error":"Sesi bilik kerja tiada atau sudah tamat. Muat semula halaman untuk masuk."}')
                try:
                    days = max(1, min(30, int((qs.get("days") or ["7"])[0] or 7)))
                except ValueError:
                    days = 7
                return self._send(200, json.dumps(store.summary(days), ensure_ascii=False))
            if u.path == "/api/admin/kapasiti":
                if not self._admin_ok():
                    return self._send(403, '{"error":"Sesi bilik kerja tiada atau sudah tamat. Muat semula halaman untuk masuk."}')
                data = kapasiti() if kapasiti else None  # bilangan sahaja; tiada pangkalan akaun bermaksud belum ada data
                return self._send(200, json.dumps({"ada": data is not None, "data": data}, ensure_ascii=False))
            self._send(404, '{"error":"tiada"}')

        def _web(self, path):
            """Skrin pengguna (React). Laluan tanpa fail, contoh /log-masuk, mendapat index.html; aset yang tiada mendapat 404."""
            if path not in web and "." in path.rsplit("/", 1)[-1]:
                return self._send(404, '{"error":"tiada"}')
            jenis, data = web.get(path) or web["/index.html"]
            extra = [("Content-Security-Policy", CSP), ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY")]
            if path in web and path.startswith("/assets/"):  # nama fail mengandungi cincang, jadi selamat disimpan lama
                extra.append(("Cache-Control", "public, max-age=31536000, immutable"))
            self._send(200, data, jenis, extra)

        def _gps(self):
            """Padan koordinat dengan daerah untuk bilik kerja (Faz 2026-12-22). Hanya admin; koordinat tidak disimpan atau dilog (log akses dimatikan di atas)."""
            if not self._admin_ok():
                return self._send(403, '{"error":"Sesi bilik kerja tiada atau sudah tamat. Muat semula halaman untuk masuk."}')
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_BODY_GPS:
                    return self._send(413, '{"error":"saiz tidak sah"}')
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return self._send(400, '{"error":"JSON tidak sah"}')
            r = pilih_tempat.gps(body.get("lat"), body.get("lon"), body.get("setuju"))
            self._send(200, json.dumps(r, ensure_ascii=False))

        def do_POST(self):
            path = urlparse(self.path).path
            if path in ("/api/admin/masuk", "/api/admin/keluar"):
                return self._pintu_admin(path)
            if self._api("POST"):
                return
            if path == "/api/lokasi/gps":
                return self._gps()
            if path != "/api/event":
                return self._send(404, '{"error":"tiada"}')
            ip, now = self._ip(), time.time()
            start, n = RATE.get(ip, (now, 0))
            if now - start > 60:
                start, n = now, 0
            RATE[ip] = (start, n + 1)
            if len(RATE) > 1000:
                for k in [k for k, (m, _) in list(RATE.items()) if now - m > 60]:
                    RATE.pop(k, None)
            if n >= 60:
                return self._send(429, '{"error":"terlalu banyak"}')
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_BODY:
                    return self._send(413, '{"error":"saiz tidak sah"}')
                ev = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self._send(400, '{"error":"JSON tidak sah"}')
            ok, why = store.record(ev)
            self._send(200 if ok else 400, json.dumps({"ok": ok, "msg": why}))
    return H


def build_pages():
    return {"public": lambda: build_page.render(build_page.TEMPLATE, build_page.build()),
            "internal": lambda: build_command_room.html_string()}


def _penjaga(app, folder, henti, jeda=300, kemas_setiap=12):
    """Setiap `jeda` saat: denyut jabatan (kecemasan, semakan sejam, ujian malam, laporan pagi). Setiap `kemas_setiap` pusingan: kemas simpanan."""
    pusingan = 0
    while True:
        if pusingan % kemas_setiap == 0:
            try:
                app.kemas(folder)
                app.jabatan.sandaran_gagal = ""
            except Exception as e:  # satu pusingan gagal tidak menghentikan pusingan berikutnya
                print("Kemas berkala gagal: %s" % type(e).__name__)
                app.jabatan.sandaran_gagal = type(e).__name__
        pusingan += 1
        try:
            app.denyut()
        except Exception as e:
            print("Denyut jabatan gagal: %s" % type(e).__name__)
        if henti.wait(jeda):
            return


def main(argv=None, penghantar=None, emel_sahaja=None, claude=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--db", default=os.path.join("data", "metrics.db"))
    ap.add_argument("--akaun-db", default="", help="pangkalan akaun (pilihan) untuk kiraan kapasiti; kosong bermaksud belum ada")
    ap.add_argument("--uji-db", default="", help="pangkalan berasingan untuk sembang ujian bilik kerja; memerlukan --akaun-db")
    ap.add_argument("--outbox", default="", help="fail untuk emel ujian (pembangunan sahaja: mengandungi pautan pengesahan); penghantar sebenar dipasang oleh app.mula")
    ap.add_argument("--percaya-proksi", action="store_true", help="ambil IP pelanggan daripada X-Forwarded-For (hanya di belakang proksi yang dipercayai)")
    ap.add_argument("--kepala-ip", default="", help="pengepala IP pelanggan yang ditulis semula oleh proksi (Railway: X-Real-IP); perlu --percaya-proksi")
    ap.add_argument("--tanpa-proksi", action="store_true", help="sahkan pelayan terbuka terus ke luar tanpa proksi")
    ap.add_argument("--web", default="", help="folder skrin pengguna yang sudah dibina (web/dist); memerlukan --akaun-db")
    a = ap.parse_args(argv)
    if a.kepala_ip and not a.percaya_proksi:
        raise SystemExit("--kepala-ip memerlukan --percaya-proksi.")
    if a.web and not a.akaun_db:
        raise SystemExit("--web memerlukan --akaun-db.")
    if a.uji_db and (not a.akaun_db or os.path.realpath(a.uji_db) == os.path.realpath(a.akaun_db)):
        raise SystemExit("--uji-db memerlukan --akaun-db dan mesti fail yang berlainan.")
    os.makedirs(os.path.dirname(a.db) or ".", exist_ok=True)
    store = Store(a.db, industries=INDUSTRY_NAMES)
    token = os.environ.get("ADMIN_TOKEN", "")
    if a.host not in ("127.0.0.1", "localhost", "::1") and not token:
        raise SystemExit("Hos bukan localhost memerlukan ADMIN_TOKEN dalam persekitaran.")
    if a.host not in ("127.0.0.1", "localhost", "::1") and len(token) < ADMIN_TOKEN_MIN:
        raise SystemExit("ADMIN_TOKEN mesti sekurang-kurangnya %d aksara." % ADMIN_TOKEN_MIN)
    if a.host not in ("127.0.0.1", "localhost", "::1") and a.percaya_proksi == a.tanpa_proksi:  # tanpa IP sebenar, orang luar boleh mengunci log masuk
        raise SystemExit("Pilih satu: --percaya-proksi (contoh Railway) atau --tanpa-proksi.")
    kap = app = None
    if a.akaun_db:
        akaun = DB(a.akaun_db)
        kap = lambda: kapasiti.ringkasan(akaun, dt.date.today())
        rekod = load()
        jawab, ringkas = sambungan.pasang(claude, HARGA, rekod) if claude else (None, None)  # tanpa kunci Claude: sembang menunjukkan laluan dan data sahaja
        uji = uji_dalaman.Bilik(DB(a.uji_db), akaun, rekod, jawab=jawab) if a.uji_db else None
        app = api_akaun.App(akaun, penghantar or auth.Outbox(a.outbox or None), jawab=jawab, ringkas=ringkas, uji=uji, emel_sahaja=emel_sahaja, claude=claude)
    srv = Pelayan((a.host, a.port), make_handler(store, token, build_pages(), kap, app, a.percaya_proksi,
                                                              muat_web(a.web) if a.web else None, a.kepala_ip, os.path.dirname(os.path.abspath(a.akaun_db)) if a.akaun_db else ""))
    print("Pelayan di http://%s:%d  (halaman awam: /, bilik kerja: /internal)" % (a.host, a.port))
    if threading.current_thread() is threading.main_thread():  # hos menghantar SIGTERM sebelum menukar versi: habiskan emel dan tutup pangkalan
        signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=srv.shutdown).start())
    henti = threading.Event()
    if app:
        threading.Thread(target=_penjaga, args=(app, os.path.dirname(os.path.abspath(a.akaun_db)), henti), daemon=True).start()
    srv.serve_forever()
    henti.set()
    if penghantar:
        penghantar.tunggu(10)
    if app:
        app.tutup()


if __name__ == "__main__":
    main()
