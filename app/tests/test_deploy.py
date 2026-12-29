"""Deploy ujian (Faz setuju 2026-12-25): penghantar emel, tetapan mula dan fail Docker."""
import http.client, io, json, os, signal, socket, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request
from app import auth, emel, mula, sulit
from app.db import DB
from app.tests.test_bilik_kerja import SEKARANG

AKAR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K1, K2 = sulit.generate_key(), sulit.generate_key()
ENV = {"ADMIN_TOKEN": "a" * 40, "MESSAGES_KEY": K1, "TOTP_KEY": K2, "RESEND_API_KEY": "re_palsu", "EMEL_UJIAN": "faz@contoh.my", "RAILWAY_VOLUME_MOUNT_PATH": "/data", "RAILWAY_PUBLIC_DOMAIN": "contoh.up.railway.app", "PORT": "9000"}


def ralat(kod):
    return urllib.error.HTTPError(emel.URL, kod, "x", {}, io.BytesIO(b"{}"))


class TestEmel(unittest.TestCase):
    def hantar(self, *jawapan, isi="Klik ini\n\n/sahkan?t=abc"):
        rekod, jeda, baki = [], [], list(jawapan)

        def buka(req, timeout):
            rekod.append(req)
            j = baki.pop(0)
            if isinstance(j, Exception):
                raise j
            return io.BytesIO(b'{"id":"1"}')
        e = emel.Resend("re_palsu", "RoumLab <onboarding@resend.dev>", "https://contoh.my", buka, jeda.append)
        e.send("faz@contoh.my", "Sahkan", isi)
        e.baris.join()
        return e, rekod, jeda

    def test_dihantar_dengan_pautan_penuh(self):
        e, r, _ = self.hantar("ok")
        isi = json.loads(r[0].data)
        self.assertEqual((isi["to"], isi["text"]), (["faz@contoh.my"], "Klik ini\n\nhttps://contoh.my/sahkan?t=abc"))
        self.assertTrue(r[0].get_header("User-agent"))
        self.assertEqual(e.status(), {"dihantar": 1, "gagal": 0, "menunggu": 0, "ralat": ""})

    def test_cuba_semula_hanya_bila_berbaloi(self):
        e, r, jeda = self.hantar(ralat(429), http.client.BadStatusLine("faz@contoh.my"), "ok")
        self.assertEqual((e.dihantar, len(r), jeda), (1, 3, [2, 8]))
        self.assertEqual(len({x.get_header("Idempotency-key") for x in r}), 1)  # tiada emel berganda
        e, r, _ = self.hantar(ralat(403))
        self.assertEqual((e.gagal, len(r)), (1, 1))
        e, r, _ = self.hantar(OSError("faz@contoh.my"), ralat(500), OSError("faz@contoh.my"))
        self.assertEqual((e.gagal, len(r)), (1, 3))
        self.assertNotIn("faz", e.ralat)

    def test_alamat_mesti_https(self):
        for x in ("http://contoh.my", "https://contoh.my/laluan", "", "https://a b"):
            with self.assertRaises(ValueError):
                emel.Resend("k", "d", x)

    def test_semua_pautan_akaun_menjadi_penuh(self):
        e, r, _ = self.hantar("ok", isi=auth._dua("BM", "EN", "/set-semula?t=x-_1"))
        self.assertTrue(json.loads(r[0].data)["text"].endswith("\nhttps://contoh.my/set-semula?t=x-_1"))


class TestMula(unittest.TestCase):
    def tolak(self, mesej, **ubah):
        with self.assertRaises(SystemExit) as c:
            mula.tetapan({k: v for k, v in dict(ENV, **ubah).items() if v is not None})
        self.assertIn(mesej, str(c.exception))
        for v in (K1, K2, "re_palsu", "a" * 40):
            self.assertNotIn(v, str(c.exception))  # nilai kunci tidak pernah dicetak

    def test_tetapan(self):
        arg, alamat, dari, data = mula.tetapan(ENV)
        self.assertEqual((alamat, dari, data), ("https://contoh.up.railway.app", mula.DARI, "/data"))
        self.assertEqual(arg[arg.index("--akaun-db") + 1], "/data/akaun.db")
        self.assertIn("X-Real-IP", arg)

    def test_ditolak_dengan_sebab(self):
        for k in mula.WAJIB:
            self.tolak(k, **{k: None})
        self.tolak("ADMIN_TOKEN", ADMIN_TOKEN="pendek")
        self.tolak("MESSAGES_KEY", MESSAGES_KEY="bukan-kunci")
        self.tolak("satu alamat emel", EMEL_UJIAN="a@b.my, c@d.my")
        self.tolak("berlainan", TOTP_KEY=K1)
        self.tolak("baris baharu", TOTP_KEY=K2 + "\n")
        self.tolak("storan kekal", RAILWAY_VOLUME_MOUNT_PATH=None)
        self.tolak("alamat app", RAILWAY_PUBLIC_DOMAIN=None)

    def test_kunci_claude_pilihan(self):
        mula.tetapan(ENV)  # tanpa kunci Claude, app tetap boleh mula
        mula.tetapan(dict(ENV, ANTHROPIC_API_KEY="kunci-claude-palsu"))
        self.tolak("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY="kunci-claude-palsu\n")
        self.tolak("berlainan", ANTHROPIC_API_KEY="re_palsu")

    def test_docker_menyalin_semua_folder_yang_dibaca(self):
        d = open(os.path.join(AKAR, "Dockerfile"), encoding="utf-8").read()
        for f in ("app", "internal", "docs", "kb-data", "kb-loader", "geo-data"):
            self.assertIn("COPY %s/ %s/" % (f, f), d)
        self.assertNotRegex(d, r"(?i)(?:ENV|ARG)\s+\w*(?:KEY|TOKEN)")
        abai = open(os.path.join(AKAR, ".dockerignore"), encoding="utf-8").read().split()
        for f in (".git", ".env", "data", "nota"):
            self.assertIn(f, abai)


@unittest.skipUnless(os.path.exists(os.path.join(AKAR, "web", "dist", "index.html")), "skrin pengguna belum dibina")
class TestProses(unittest.TestCase):
    def test_mula_berhenti_dan_data_kekal(self):
        data = tempfile.mkdtemp()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = dict(os.environ, **dict(ENV, RAILWAY_VOLUME_MOUNT_PATH=data, PORT=str(port), ANTHROPIC_API_KEY="kunci-claude-palsu"))

        def jalan():
            p = subprocess.Popen([sys.executable, "-W", "ignore", "-c", "from app import mula; mula.turun = lambda d: None; mula.main()"], cwd=AKAR, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for _ in range(100):
                try:
                    urllib.request.urlopen("http://127.0.0.1:%d/api/config" % port).read()
                    return p
                except OSError:
                    time.sleep(.1)
            p.kill()
            self.fail(p.communicate()[0].decode())
        p = jalan()

        def daftar(e):
            b = json.dumps({"email": e, "password": "kata laluan panjang", "display_name": "x", "terms_consent": True, "privacy_consent": True, "saving_consent": True}).encode()
            try:
                return urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/api/register" % port, b, {"Content-Type": "application/json"})).status
            except urllib.error.HTTPError as x:
                return x.code
        self.assertEqual(daftar("orang@lain.my"), 202)  # jawapan sama, tetapi tiada akaun dibuat (disemak di bawah dan dalam test_sandaran)
        self.assertEqual(DB(os.path.join(data, "akaun.db")).one("SELECT COUNT(*) AS n FROM users")["n"], 0)
        p.send_signal(signal.SIGTERM)
        keluaran = p.communicate(timeout=15)[0].decode()
        self.assertEqual(p.returncode, 0, keluaran)
        self.assertIn("Claude: kunci diisi", keluaran)
        for v in (K1, K2, "re_palsu", "a" * 40, "kunci-claude-palsu"):
            self.assertNotIn(v, keluaran)
        d = DB(os.path.join(data, "akaun.db"))
        auth.add_user(d, "faz@contoh.my", SEKARANG)
        d.close()
        p = jalan()
        p.terminate()
        p.communicate(timeout=15)
        self.assertEqual(DB(os.path.join(data, "akaun.db")).one("SELECT COUNT(*) AS n FROM users")["n"], 1)


if __name__ == "__main__":
    unittest.main()
