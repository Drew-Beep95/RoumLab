"""Peraturan tetap Marketing Tools dijadikan ujian supaya pelanggaran gagal sebelum commit.
Sumber peraturan: CLAUDE.md dan dokumen 4 (bahagian "Peraturan tetap"). Ujian ini TIDAK boleh dilemahkan untuk meluluskan kod; ubah kod."""
import ast, csv, datetime, glob, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE = [p for f in (("app",), ("kb-loader", "kb_loader")) for p in glob.glob(os.path.join(ROOT, *f, "**", "*.py"), recursive=True) if os.sep + "tests" + os.sep not in p]
# Peraturan 1: tiada pengikisan (scraping) dan tiada panggilan rangkaian ke laman orang lain daripada kod kita.
FORBIDDEN_MODULES = {"requests", "bs4", "scrapy", "selenium", "playwright", "mechanicalsoup", "httpx", "aiohttp", "lxml", "urllib3", "pyppeteer", "pycurl", "websockets", "importlib",
                     "socket", "ssl", "asyncio", "smtplib", "ftplib", "imaplib", "poplib", "xmlrpc", "logging", "subprocess", "builtins", "ctypes", "multiprocessing", "socketserver"}
FORBIDDEN_SUBMODULES = {"urllib", "urllib.request", "urllib.error", "urllib.robotparser", "http", "http.client"}  # urllib.parse dan http.server (pelayan sendiri) dibenarkan
# Dua pengecualian sahaja, setiap satu ke satu alamat API rasmi: penghantar emel (Faz setuju 2026-12-25) dan Claude (Faz setuju 2026-12-26). Fail atau alamat lain memerlukan keputusan Faz yang baharu.
PINJAM, PINJAM_ATRIBUT = {"urllib", "http", "request", "client", "socket", "system", "popen"}, {"urllib", "http", "urlopen", "urlretrieve", "build_opener"}
EMEL, EMEL_MODUL, EMEL_ALAMAT = os.path.join("app", "emel.py"), {"urllib.request", "urllib.error", "http.client"}, "https://api.resend.com/emails"
CLAUDE, CLAUDE_ALAMAT = os.path.join("app", "claude.py"), "https://api.anthropic.com/v1/messages"
PLATFORM_DOMAINS = re.compile(r"(shopee|lazada|tiktok|instagram|linkedin)\.", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
IC = re.compile(r"\b\d{6}-\d{2}-\d{4}\b")
DISCLAIMER = "Maklumat penyelidikan sahaja, bukan nasihat kewangan, pelaburan, undang-undang atau cukai."


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class TestPeraturanTetap(unittest.TestCase):
    @staticmethod
    def langgar(nama, pokok):
        """Cara biasa ke internet dalam satu fail. Ia menangkap kesilapan dan jalan pintas biasa, bukan setiap helah Python; semakan bebas kekal perlu."""
        bad, emel, tatasusunan = [], nama in (EMEL, CLAUDE), nama == os.path.join("app", "health_check.py")
        for n in ast.walk(pokok):
            modul, dari = [], []
            if isinstance(n, ast.Import):
                modul = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                dari = [a.name for a in n.names]
                if not n.level:
                    modul = ["%s.%s" % (n.module, a) for a in dari] if n.module in ("urllib", "http") else [n.module]
            for m in modul:
                if (m.split(".")[0] in FORBIDDEN_MODULES or m in FORBIDDEN_SUBMODULES) and not (emel and m in EMEL_MODUL) and not (tatasusunan and m == "subprocess"):
                    bad.append("%s mengimport %s" % (nama, m))
            if not emel:  # modul rangkaian dalam emel.py dan claude.py tidak boleh dipinjam oleh fail lain
                bad += ["%s meminjam %s" % (nama, d) for d in dari if d in PINJAM]
                if isinstance(n, ast.Attribute) and (n.attr in PINJAM_ATRIBUT or n.attr == "URL" and isinstance(n.ctx, ast.Store)):
                    bad.append("%s memakai .%s" % (nama, n.attr))
            if isinstance(n, ast.Name) and n.id in ("__import__", "eval", "exec", "__builtins__") or isinstance(n, ast.Attribute) and n.attr in ("system", "popen", "__import__"):
                bad.append("%s memakai %s" % (nama, getattr(n, "id", getattr(n, "attr", ""))))
        return bad

    def test_tiada_alat_pengikisan_atau_rangkaian_luar_dalam_kod(self):
        self.assertGreater(len(CODE), 40)
        bad = [b for p in CODE for b in self.langgar(os.path.relpath(p, ROOT), ast.parse(open(p, encoding="utf-8").read()))]
        self.assertEqual(bad, [], "Peraturan 1: tiada pengikisan. Jangan lemahkan ujian ini.")

    def test_semakan_menangkap_jalan_pintas(self):
        for s in ("import urllib.request", "from urllib import request", "import urllib", "from http import client", "import http.client as h", "import socket", "from requests import get", "__import__('x')",
                  "from .emel import urllib", "from app.emel import urllib", "from .emel import http", "from .claude import urllib", "from .claude import http", "claude.URL = 'x'", "claude.urllib.request.urlopen('x')", "emel.urllib.request.urlopen('x')", "emel.URL = 'x'", "import logging.handlers", "import subprocess",
                  "os.system('curl x')", "from os import system", "import builtins", "eval('x')"):
            self.assertTrue(self.langgar("app/contoh.py", ast.parse(s)), s)
        for s in ("from urllib.parse import urlparse", "from http.server import ThreadingHTTPServer", "from . import claude, emel, server", "from .claude import HARGA"):
            self.assertEqual(self.langgar("app/contoh.py", ast.parse(s)), [], s)

    def semak_penghubung(self, pokok, alamat, import_dalaman=()):
        nod = list(ast.walk(pokok))
        teks = [n.value for n in nod if isinstance(n, ast.Constant) and isinstance(n.value, str) and "//" in n.value]
        self.assertEqual(teks, alamat)
        self.assertEqual(len([n for n in nod if isinstance(n, ast.Name) and n.id == "URL" and isinstance(n.ctx, ast.Store)]), 1)
        atribut = [n.attr for n in nod if isinstance(n, ast.Attribute)]
        self.assertEqual([atribut.count(a) for a in ("Request", "build_opener", "open")], [1, 1, 1])
        self.assertEqual([(n.level, n.module) for n in nod if isinstance(n, ast.ImportFrom)], [(1, m) for m in import_dalaman])  # tiada nama lain bagi Request atau pembuka
        self.assertEqual(set(atribut) & {"full_url", "host", "set_proxy", "urlopen", "urlretrieve", "URLopener", "HTTPSConnection", "HTTPConnection", "OpenerDirector", "install_opener"}, set())
        buka = [n for n in nod if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "buka"]
        self.assertEqual(len(buka), 1)
        minta = buka[0].args[0]
        self.assertEqual((minta.func.attr, minta.args[0].id), ("Request", "URL"))

    def semak_satu_alamat(self, fail, modul, alamat, *had):
        kod = read(*fail.split(os.sep))
        self.semak_penghubung(ast.parse(kod), *had)
        for tambah in ("x.buka(lain)", "from urllib.request import Request", "urllib.request.build_opener().open(lain)", "r.full_url = lain", "L = 'https://shopee.com.my'", "URL = L", "URL, Z = L, 1"):
            with self.assertRaises(AssertionError, msg=tambah):
                self.semak_penghubung(ast.parse(kod + "\n" + tambah), *had)
        self.assertEqual(modul.URL, alamat)
        self.assertIsNone(modul._TiadaAlihan().redirect_request(None, None, 302, "", {}, "https://lain.my"))  # alihan tidak diikut

    def test_penghantar_emel_hanya_ke_satu_alamat(self):
        from app import emel
        self.semak_satu_alamat(EMEL, emel, EMEL_ALAMAT, [EMEL_ALAMAT, r"https://[A-Za-z0-9.-]+(:\d+)?", "alamat app mesti bermula dengan https:// dan tanpa laluan"])

    def test_claude_hanya_ke_satu_alamat(self):
        from app import claude
        self.semak_satu_alamat(CLAUDE, claude, CLAUDE_ALAMAT, [CLAUDE_ALAMAT], ("cost", "error_handler", "limits"))

    def test_pelayar_ujian_hanya_membuka_localhost(self):
        """Pelayar automatik dibenarkan hanya untuk menguji skrin sendiri (`web/uji/skrin.py`, Faz 2026-12-24), dan setiap alamat luar mesti disekat."""
        fail = [p for p in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True) if "node_modules" not in p and re.search(r"^\s*(?:from|import)\s+(?:playwright|selenium|pyppeteer)\b", open(p, encoding="utf-8").read(), re.M)]
        self.assertEqual([os.path.relpath(p, ROOT) for p in fail], [os.path.join("web", "uji", "skrin.py")])
        s = read("web", "uji", "skrin.py")
        self.assertIn('k.route("**/*", self._tapis)', s)
        self.assertIn('startswith(("http://localhost:", "data:", "blob:"))', s)
        self.assertEqual(s.count("new_context("), 1)  # tiada pelayar kedua tanpa sekatan
        self.assertNotRegex(s, r"https?://(?!localhost)")

    def test_carian_web_hanya_melalui_alat_rasmi_dan_menyekat_platform(self):
        """Pengecualian Faz 2026-12-25: Anthropic yang mencari. `carian.py` tidak ke internet sendiri (diuji di atas) dan menyekat setiap platform dalam peraturan 1."""
        from app import carian
        for nama in ("shopee", "lazada", "tiktok", "instagram", "linkedin"):
            self.assertTrue(any(PLATFORM_DOMAINS.match(d) and d.startswith(nama) for d in carian.DISEKAT), nama)
        for laman in ("https://www.lemon8-app.com/a", "https://www.foodpanda.my/a"):  # Faz 2026-12-27, sehingga peguam menjawab
            self.assertFalse(carian.hos(laman), laman)
        self.assertEqual([t["blocked_domains"] for t in carian.badan("x", __import__("datetime").datetime(2026, 1, 1))["tools"]], [list(carian.DISEKAT)])

    def test_enjin_hanya_hantar_ke_pelayan_sendiri(self):
        for f in ("app/engine.js", "app/page_template.html", "internal/command-room.html"):
            s = read(*f.split("/"))
            self.assertNotRegex(s, r"fetch\(\s*[\"'`]https?://", f)
            self.assertNotIn("XMLHttpRequest", s, f)

    def test_kb_data_tiada_sumber_platform_terlarang_kecuali_notis_rasmi(self):
        for p in glob.glob(os.path.join(ROOT, "kb-data", "**", "*.csv"), recursive=True):
            with open(p, encoding="utf-8", newline="") as f:
                for i, r in enumerate(csv.DictReader(f), 2):
                    if PLATFORM_DOMAINS.search(r["sumber_url"]):
                        self.assertEqual(r["jenis_sumber"], "Notis platform", "%s baris %d: kandungan platform hanya sebagai notis rasmi" % (p, i))

    def test_kb_data_dan_dokumen_tiada_data_peribadi(self):
        for p in glob.glob(os.path.join(ROOT, "kb-data", "**", "*.csv"), recursive=True):
            s = open(p, encoding="utf-8").read()
            self.assertIsNone(EMAIL.search(s), p)
            self.assertIsNone(IC.search(s), p)

    def test_halaman_awam_ada_disclaimer(self):
        self.assertIn(DISCLAIMER, read("app", "page_template.html"))

    def test_fail_peraturan_wujud_dan_menyebut_peraturan_utama(self):
        claude = read("CLAUDE.md")
        self.assertIn("Peraturan tetap", claude)
        for kata in ("scraping", "nasihat", "vyla", "padam"):
            self.assertIn(kata, claude.lower(), "CLAUDE.md mesti menyebut: " + kata)
        self.assertIn("## Peraturan tetap", read("docs", "04-undang-undang-dan-privasi.md"))

    def test_metrik_tidak_menyimpan_emel_atau_ip(self):
        src = read("app", "metrics.py") + read("app", "server.py")
        self.assertNotRegex(src, r"INSERT INTO [a-z_]+ .*client_address", "IP tidak disimpan")
        self.assertNotIn("email", read("app", "metrics.py").lower())


if __name__ == "__main__":
    unittest.main()
