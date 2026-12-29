"""Penyambung Claude (Faz setuju 2026-12-26). Rangkaian sentiasa palsu: tiada ujian di sini menghubungi Anthropic."""
import http.client, io, json, os, re, tempfile, unittest, urllib.error
from app import access, api, auth, bank_soalan, carian, claude, cost, kuasa, persetujuan, safety, sambungan, sulit, tetapan, uji_dalaman
from app.db import DB
from app.error_handler import BadModelOutput, ModelTimeout, ModelUnavailable
from app.kb import load
from app.tests.fakes import good_reply
from app.tests.test_bilik_kerja import SEKARANG

AKAR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KUNCI = "kunci-claude-palsu"


def balas(teks="Baik.", masuk=100, keluar=50, henti="end_turn", fikir=True, **lebih):
    isi = ([{"type": "thinking", "thinking": "RAHSIA FIKIR", "signature": "x"}] if fikir else []) + ([{"type": "text", "text": teks}] if teks else [])
    return dict({"type": "message", "content": isi, "stop_reason": henti, "usage": {"input_tokens": masuk, "output_tokens": keluar}}, **lebih)


def ralat(kod, **kepala):
    return urllib.error.HTTPError(claude.URL, kod, "x", {k.replace("_", "-"): v for k, v in kepala.items()}, io.BytesIO(b'{"error":{"message":"SULIT soalan pengguna"}}'))


class Pembuka:
    def __init__(self, *jawapan):
        self.baki, self.rekod, self.masa = list(jawapan), [], []

    def __call__(self, req, timeout):
        self.rekod.append(req)
        self.masa.append(timeout)
        j = self.baki.pop(0)
        if isinstance(j, Exception):
            raise j
        return io.BytesIO(j if isinstance(j, bytes) else json.dumps(j).encode())


def sambung(*jawapan):
    p, jeda = Pembuka(*jawapan), []
    return claude.Claude(KUNCI, p, jeda.append, safety.tutup_nama), p, jeda


class TestNamaDitutup(unittest.TestCase):
    """Faz 2026-12-27: nama orang tidak sampai kepada Claude, dan selebihnya ayat kekal penuh."""
    def test_nama_diperkenalkan_ditutup(self):
        for asal, jadi in (("Nama saya Ali, nak jual kek di Klang, modal RM500", "Nama saya [nama anda], nak jual kek di Klang, modal RM500"),
                           ("nama saya ali nak jual kek", "nama saya [nama anda] nak jual kek"),
                           ("nama saya siti aminah binti ahmad umur 30", "nama saya [nama anda] umur 30"),
                           ("Nama saya Muhammad Ali bin Abu Bakar dari Klang", "Nama saya [nama anda] dari Klang"),
                           ("Hai saya Ali dari Klang", "Hai saya [nama anda] dari Klang"),
                           ("My name is John Tan and I sell cakes", "My name is [nama anda] and I sell cakes"),
                           ("pelanggan saya namanya Kumar a/l Raju marah", "pelanggan saya namanya [nama orang] marah")):
            self.assertEqual(safety.tutup_nama(asal), jadi)

    def test_ayat_lain_tidak_berubah(self):
        for q in ("Saya nak buka Nasi Lemak Ali", "nama kedai saya Nasi Lemak Ali", "Saya nak guna nama saya Ali untuk jenama", "cadangkan nama saya boleh guna",
                  "Hai saya nak jual kek", "Hai, saya Melayu", "nama saya untuk kedai belum ada", "Saya Ali Baba punya peminat?", kuasa.PROMPT):
            self.assertEqual(safety.tutup_nama(q), q)
        for s in bank_soalan.semua():
            q = s["q"] if isinstance(s, dict) else s[0] if isinstance(s, (tuple, list)) else s
            self.assertEqual(safety.tutup_nama(q), q)

    def test_semua_laluan_ke_claude(self):
        c, p, _ = sambung(*[balas() for _ in range(5)])
        q = "Nama saya Zulkarnain, nak jual kek"
        c.haiku("s", q, 100, 9)
        c.sonnet("s", q, 100, 9)
        c.pengelas("s", q)
        gambar = {"type": "image", "source": {"type": "base64", "data": "x"}}
        badan = {"max_tokens": 9, "messages": [{"role": "user", "content": q}, {"role": "assistant", "content": "Baik."}, {"role": "user", "content": [gambar, {"type": "text", "text": q}]}]}
        c.web(badan, 9)
        c.kuasa("haiku", badan, 9)
        for r in p.rekod:
            self.assertNotIn("Zulkarnain", r.data.decode())
            self.assertIn("nak jual kek", r.data.decode())
        self.assertEqual(json.loads(p.rekod[-1].data)["messages"][2]["content"][0], gambar)
        self.assertIn("Zulkarnain", badan["messages"][0]["content"])  # salinan asal tidak diubah

    def test_pelayan_sebenar_memakai_penutup(self):
        s = open(os.path.join(AKAR, "app", "mula.py"), encoding="utf-8").read()
        self.assertEqual(s.count("claude.Claude("), s.count("tutup=safety.tutup_nama"))
        self.assertEqual(s.count("claude.Claude("), 1)

    def test_jawapan_tidak_menyapa_dengan_ruang_kosong(self):
        self.assertEqual(safety.check_output("Hai [nama anda]! Baik, [nama anda], kita mula.").text, "Hai! Baik, kita mula.")


class TestPermintaan(unittest.TestCase):
    def test_usaha_ikut_cara_dan_tidak_bocor_sebagai_medan(self):
        c, p, _ = sambung(balas(), balas())
        badan = {"max_tokens": 100, "messages": []}
        c.kuasa("haiku", dict(badan, usaha="high"), 60)
        c.kuasa("haiku", badan, 60)
        isi = [json.loads(r.data) for r in p.rekod]
        self.assertEqual([i["output_config"]["effort"] for i in isi], ["high", claude.USAHA_KUASA])
        self.assertFalse(any("usaha" in i for i in isi))

    def test_bentuk_permintaan_dan_respons(self):
        c, p, _ = sambung(balas(), balas())
        self.assertEqual(c.haiku("SISTEM", "SOALAN", 300, 60), ("Baik.", 100, 50))  # blok berfikir dibuang, tokennya dikira
        c.sonnet("S", "Q", 5000, 60)
        r, isi = p.rekod[0], json.loads(p.rekod[0].data)
        self.assertEqual((r.full_url, r.get_method(), r.get_header("X-api-key"), r.get_header("Anthropic-version")), (claude.URL, "POST", KUNCI, claude.VERSI))
        self.assertEqual((isi["model"], isi["system"], isi["messages"]), ("claude-haiku-5-5", "SISTEM", [{"role": "user", "content": "SOALAN"}]))
        self.assertEqual(isi["max_tokens"], 300 + claude.FIKIR["haiku"])  # ruang berfikir tidak memakan had jawapan
        for terlarang in ("temperature", "top_p", "top_k", "thinking"):  # ditolak oleh versi API atau oleh Sonnet 5.6
            self.assertNotIn(terlarang, isi)
        self.assertEqual(json.loads(p.rekod[1].data)["model"], "claude-sonnet-5-6")
        self.assertNotIn(KUNCI, r.data.decode())

    def test_jawapan_tidak_lengkap_ditolak_tetapi_kos_dicatat(self):
        for j in (balas(henti="max_tokens"), balas(henti="refusal"), balas(teks=""), balas(henti="model_context_window_exceeded")):
            c, _, _ = sambung(j)
            with self.assertRaises(BadModelOutput) as e:
                c.haiku("S", "Q", 300, 60)
            self.assertEqual(e.exception.usage, (100, 50))

    def test_ralat_ditukar_tanpa_membocorkan_teks(self):
        for j, jenis in ((ralat(401), ModelUnavailable), (ralat(400), ModelUnavailable), (ralat(529), ModelUnavailable), (urllib.error.URLError("SULIT"), ModelUnavailable),
                         (http.client.IncompleteRead(b"SULIT"), ModelUnavailable), (TimeoutError("SULIT"), ModelTimeout), (b"<html>SULIT", ModelUnavailable), (b"[]", ModelUnavailable), (b"\xff", ModelUnavailable)):
            c, _, _ = sambung(j)
            with self.assertRaises(jenis) as e:
                c.haiku("S", "Q", 300, 60)
            self.assertEqual((c.gagal, c.berjaya), (1, 0))
            for v in ("SULIT", KUNCI):
                self.assertNotIn(v, str(e.exception) + json.dumps(c.status()))
        self.assertNotIn(KUNCI, repr(c))

    def test_permintaan_ditolak_menyebut_medan_tanpa_isi(self):
        e = urllib.error.HTTPError(claude.URL, 400, "x", {}, io.BytesIO(b'{"error":{"message":"messages.1.content.0: SULIT teks pengguna"}}'))
        c, _, _ = sambung(e)
        with self.assertRaises(ModelUnavailable):
            c.haiku("S", "Q", 300, 60)
        self.assertEqual(c.status()["ralat"], "Permintaan ditolak (messages.1.content.0)")

    def test_jeda_hanya_bila_berbaloi_dan_ada_had(self):
        for j, jangka in ((ralat(429, retry_after="3"), [3]), (ralat(429, retry_after="600"), [claude.JEDA_MAKS]), (ralat(529), [1]), (ralat(500), [1]), (ralat(401), []), (ralat(400), [])):
            c, _, jeda = sambung(j)
            with self.assertRaises(ModelUnavailable):
                c.haiku("S", "Q", 300, 60)
            self.assertEqual(jeda, jangka)

    def test_carian_menghantar_badan_penuh(self):
        c, p, _ = sambung(balas(henti="pause_turn"), ralat(529))
        d = c.web(carian.badan("Cuaca esok?", SEKARANG), 90)
        isi = json.loads(p.rekod[0].data)
        self.assertEqual((isi["model"], isi["tools"][0]["blocked_domains"], p.masa), ("claude-haiku-5-5", list(carian.DISEKAT), [90]))
        self.assertEqual((d["stop_reason"], len(p.rekod)), ("max_tokens", 1))
        with self.assertRaises(ModelUnavailable):
            c.web(carian.badan("Cuaca esok?", SEKARANG), 90)
        self.assertEqual(c.tidur.__self__, [])  # tiada jeda


class TestHarga(unittest.TestCase):
    def test_sama_dengan_dokumen_8(self):
        d = open([os.path.join(AKAR, "docs", f) for f in os.listdir(os.path.join(AKAR, "docs")) if f.startswith("08-")][0], encoding="utf-8").read()
        def baris(nama):
            return re.search(r"\| %s \| USD ([\d.]+) \| USD ([\d.]+) \|" % re.escape(nama), d).groups()
        h = claude.HARGA
        self.assertEqual(tuple(map(str, h.prices["haiku"])), baris("Haiku 5.5 (prompt sehingga 100,000 token)"))
        self.assertEqual(tuple(map(str, h.panjang["haiku"][1:])), baris("Haiku 5.5 (prompt melebihi 100,000 token)"))
        self.assertEqual(tuple(map(str, h.prices["sonnet"])), baris("Sonnet 5.6"))
        self.assertIn("USD %s per 1,000 carian" % h.web, d)

    def test_prompt_panjang_lebih_mahal(self):
        h = claude.HARGA
        self.assertEqual((h.cost_micro("haiku", 100000, 1000), h.cost_micro("haiku", 100001, 1000)), (10500, 52501))
        self.assertEqual(h.cost_micro("sonnet", 200000, 0), 400000)
        self.assertEqual(set(claude.MODEL), set(cost.MODELS))


class TestSambungan(unittest.TestCase):
    """Dari soalan pengguna hingga jawapan, melalui penyambung sebenar dengan rangkaian palsu."""
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("MESSAGES_KEY", "TOTP_KEY")}
        os.environ["MESSAGES_KEY"], os.environ["TOTP_KEY"] = sulit.generate_key(), sulit.generate_key()
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v is not None else os.environ.pop(k, None) for k, v in self.env.items()])
        self.db = DB(":memory:")
        self.uid = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.rid = access.create_room(self.db, self.uid, "R", SEKARANG)
        self.rekod = load(as_of="2026-12-01")

    def bina(self, *jawapan):
        c, p, _ = sambung(*jawapan)
        jawab, ringkas = sambungan.pasang(c, claude.HARGA, self.rekod)
        return c, p, jawab, ringkas

    def kos(self, db=None):
        return (db or self.db).one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c, COALESCE(SUM(input_tokens),0) AS i FROM daily_costs")

    def test_soalan_dijawab_dan_kos_sebenar_dicatat(self):
        _, p, jawab, _ = self.bina(balas("Jom singgah malam ini. Burger panas menunggu anda.", 1000, 400))
        r = jawab(self.db, self.uid, self.rid, "Buat caption untuk burger bakar saya", SEKARANG)
        self.assertTrue(r["ok"], r)
        self.assertIn("Burger panas", r["text"])
        self.assertNotIn("RAHSIA FIKIR", json.dumps(r))
        self.assertEqual((self.kos()["c"], self.kos()["i"], len(p.rekod)), (300, 1000, 1))  # 1000 x 0.10 + 400 x 0.50 mikro-USD
        self.assertNotIn("a@contoh.my", p.rekod[0].data.decode())

    def test_soalan_data_dijawab_dengan_angka_bersumber(self):
        _, p, jawab, _ = self.bina(balas(json.dumps(good_reply()), 2000, 600))
        r = jawab(self.db, self.uid, self.rid, "Berapa modal gerai pasar malam?", SEKARANG)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["figures"])
        self.assertEqual((self.kos()["c"], len(p.rekod)), (500, 1))

    def test_claude_gagal_mesej_manusiawi_dan_tiada_kos(self):
        _, p, jawab, _ = self.bina(ralat(529), ralat(529))
        r = jawab(self.db, self.uid, self.rid, "Buat caption untuk burger bakar saya", SEKARANG)
        self.assertEqual((r["code"], len(p.rekod), self.kos()["c"]), ("model_down", 2, 0))  # dicuba semula sekali sahaja

    def test_terpotong_kos_tetap_dicatat(self):
        _, p, jawab, _ = self.bina(balas("Separuh", henti="max_tokens"))
        r = jawab(self.db, self.uid, self.rid, "Buat caption untuk burger bakar saya", SEKARANG)
        self.assertEqual((r["code"], len(p.rekod), self.kos()["i"]), ("bad_output", 1, 100))

    def test_henti_kecemasan_tiada_panggilan(self):
        _, p, jawab, _ = self.bina(balas())
        tetapan.set_flag(self.db, tetapan.STOP_AI, True)
        self.assertEqual((jawab(self.db, self.uid, self.rid, "Buat caption burger", SEKARANG)["code"], p.rekod), ("busy", []))

    def test_ruangan_tetap_ditutup_bila_ringkasan_terpotong(self):
        _, p, jawab, ringkas = self.bina(balas("Jom singgah malam ini."), balas("Separuh", 70, 30, "max_tokens"))
        jawab(self.db, self.uid, self.rid, "Buat caption untuk burger bakar saya", SEKARANG)
        persetujuan.beri(self.db, self.uid, persetujuan.MEMORI, SEKARANG)
        self.assertIsNone(ringkas(self.db, self.uid, self.rid, SEKARANG))
        self.assertEqual((access.get_room(self.db, self.uid, self.rid)["status"], self.kos()["i"], len(p.rekod)), ("closed", 170, 2))

    def test_panel_admin_menunjukkan_status_tanpa_kunci(self):
        c, _, jawab, _ = self.bina(ralat(401), ralat(401))
        with tempfile.TemporaryDirectory() as f:
            uji = uji_dalaman.Bilik(DB(os.path.join(f, "u.db")), self.db, self.rekod, jawab=jawab)
            a = api.App(self.db, auth.Outbox(None), jawab=jawab, uji=uji, claude=c)
            uji.tanya(None, "Buat caption untuk burger bakar saya", SEKARANG)
            p = a.admin("GET", "/api/admin/panel")[1]
            self.assertEqual(p["claude"], {"berjaya": 0, "gagal": 2, "ralat": "Kunci ditolak"})
            self.assertNotIn(KUNCI, json.dumps(p))
            self.assertTrue(a.admin("GET", "/api/admin/papan")[1]["model"])
        self.assertIsNone(api.App(self.db, auth.Outbox(None)).admin("GET", "/api/admin/panel")[1]["claude"])


if __name__ == "__main__":
    unittest.main()
