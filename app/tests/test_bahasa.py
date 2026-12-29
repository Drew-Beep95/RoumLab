"""Dua bahasa (Faz 2026-12-24): setiap ayat Bahasa Melayu dalam skrin dan setiap ralat pelayan ada terjemahan dalam `web/src/en.json`, tanpa kunci yang tertinggal."""
import ast, glob, json, os, re, unittest
from app import api, carian, catatan, cipta, eksport, error_handler, kerja, kuasa
from app.kb import INDUSTRY_NAMES
from app.tests.test_rules import ROOT, read

EN = json.loads(read("web", "src", "en.json"))
SKRIN = [p for p in glob.glob(os.path.join(ROOT, "web", "src", "**", "*.js*"), recursive=True) if p.endswith((".js", ".jsx"))]
RALAT = {"ApiError", "ButiranError", "AuthError", "RegistrationFull", "QuotaExceeded", "InviteInvalid"}
MODUL = ("api", "auth", "catatan", "ingatan", "jemputan", "jualan", "laporan", "profil", "projek", "quota")
DALAMAN = {"tiada", "kaedah tidak dibenarkan"}  # 404 dan 405: skrin tidak memanggil laluan ini


def corak(teks):
    """"%s sudah penuh (%d catatan)" kepada "{0} sudah penuh ({1} catatan)"."""
    n = iter(range(10))
    return re.sub(r"%[sd]", lambda m: "{%d}" % next(n), teks)


def ayat_pelayan():
    """Teks literal dalam ralat, pemalar MSG_ dan medan `message` atau `error` yang dipulangkan kepada skrin."""
    for m in MODUL:
        for n in ast.walk(ast.parse(read("app", m + ".py"))):
            sumber = []
            if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in RALAT:
                sumber = n.args
            elif isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "").startswith(("MSG_", "MESSAGE")):
                sumber = [n.value]
            elif isinstance(n, ast.Dict):
                sumber = [v for k, v in zip(n.keys, n.values) if getattr(k, "value", None) in ("message", "error")]
            for s in sumber:
                s = s.left if isinstance(s, ast.BinOp) else s
                if isinstance(s, ast.Constant) and isinstance(s.value, str) and s.value not in DALAMAN and not re.fullmatch("[a-z_]+", s.value):
                    yield m, corak(s.value[:1].upper() + s.value[1:])


class TestBahasa(unittest.TestCase):
    def test_setiap_ayat_skrin_ada_terjemahan(self):
        guna = set()
        for p in SKRIN:
            t = open(p, encoding="utf-8").read()
            guna |= {json.loads(s) for s in re.findall(r"\bT\((\"(?:[^\"\\]|\\.)*\")", t)}
            for blok in re.findall(r"^(?:export )?const (?:NAMA|NAMA_FOLDER|ISI_FOLDER|TAB|PENAFIAN) = (.*?);\n", t, re.S | re.M):  # pemalar yang dihantar ke T
                guna |= {s.replace('\\"', '"') for a in re.findall(r"\"([A-Z][^\"\n]+)\"|'([A-Z][^'\n]+)'", blok) for s in a if s}
        self.assertEqual(sorted(guna - set(EN)), [])
        for k in guna:
            self.assertEqual(sorted(re.findall(r"\{\d\}", k)), sorted(re.findall(r"\{\d\}", EN[k])), k)

    def test_tiada_teks_melayu_terus_dalam_skrin(self):
        for p in SKRIN:
            if p.endswith(".jsx"):
                for s in re.findall(r">([^<>{}\n]*[a-z]{3}[^<>{}\n]*)</", open(p, encoding="utf-8").read()):
                    self.assertIn(s.strip(), ("RoumLab",), os.path.basename(p))

    def test_setiap_ralat_pelayan_ada_terjemahan(self):
        self.assertEqual(sorted({"%s: %s" % x for x in ayat_pelayan() if x[1] not in EN}), [])
        self.assertEqual(sorted(({m for _, m in error_handler.MESSAGES.values()} | {error_handler.MSG_LOGIN}) - set(EN)), [])

    def test_label_pelayan_ada_terjemahan(self):
        label = set(INDUSTRY_NAMES.values()) | set(catatan.LABEL.values()) | {n for _, n in api.FOLDER} | {"Kawasan terakhir", "Ringkasan ruangan", "Apa yang dijual atau diminati", "Status", "Jenis entiti", "Saluran jualan", "Industri", "Nama bisnes", "Matlamat", "Bersumber", "Anggaran", "Lapuk", "Tiada data"}
        label |= set(kerja.AYAT) | set(cipta.AYAT) | set(carian.AYAT) | set(kuasa.AYAT) | {"seluruh Malaysia"} | set(eksport.TAJUK) | set(eksport.LAIN) | set(eksport.LABEL_BUTIRAN.values()) | set(eksport.SETUJU.values()) | {v for d in eksport.PILIHAN.values() for v in d.values()}
        self.assertEqual(sorted(label - set(EN)), [])

    def test_kamus_bersih(self):
        for k, v in EN.items():
            self.assertTrue(v.strip(), k)
            self.assertNotRegex(k + v, "[\u2013\u2014]")
