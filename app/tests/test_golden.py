"""Set soalan emas (ujian regresi): soalan tetap, output model palsu tetap dan jangkaan tetap merentasi laluan A, B, unjuran, perbandingan,
ditolak (jaminan, pelaburan), luar skop, tiada data dan soalan tanpa industri. Ia menyemak BENTUK dan disiplin (laluan, angka bersumber,
tiada dash, tiada angka ditaip model, soalan cadangan berbentuk betul, disclaimer pada laporan), BUKAN mutu bahasa; mutu bahasa dan
struktur jawapan ialah audit manual (dokumen 9 bahagian 4.3). Bila prompt diubah kelak, jalankan set ini dahulu untuk melihat apa yang
berubah; ubah jangkaan hanya dengan sengaja dan catat sebabnya."""
import datetime as dt, json, unittest
from app import auth, channel, cost, evidence, orchestrator, quota, style
from app import projection as P
from app.db import DB
from app.kb import load
from app.tests.fakes import FakeClassifier, FakeHaiku
from app.tests.test_industry_compare import kosongkan
from app.tests.test_kira import KES as KES_KIRA, KUNCI_EKSTRAK, KUNCI_SOALAN, RAMALAN_EKSTRAK, RAMALAN_SOALAN

RECORDS = load(as_of="2026-10-01")
HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})  # harga ujian sahaja
SEKARANG = dt.datetime(2026, 10, 22, 4, 0, 0)
EKSTRAK = {"unit_price": 5, "unit_cost": 2, "units_sold": 450, "period": "month", "monthly_fixed_cost": 300, "startup_capital": 1000}
BLOK_UNJURAN = P.render_text(P.compute(dict(EKSTRAK)))


def a_reply(teks="Modal permulaan sekitar {f1}.", sq=None):
    return {"data": [{"text": teks, "figures": ["f1"]}, {"text": "Angka ini anggaran, jadi semak semula sebelum membuat keputusan.", "figures": []}],
            "opinion": None, "action": None, "suggested_questions": sq or ["Apa risiko utama kedai makan?", "Berapa untung RM5,000 sebulan?", "Cuaca esok di Klang"]}


B_NASIHAT = {"data": [{"text": "Kesimpulan: saluran penghantaran patut dicuba, kira-kira {f1} pembeli memakainya.", "figures": ["f1"]},
                      {"text": "Data ini tidak menunjukkan margin selepas komisen platform.", "figures": []}],
             "opinion": "Cuba satu platform dahulu sebelum menambah yang lain.", "action": "Senaraikan tiga kedai pesaing berhampiran minggu ini.",
             "charts": [], "suggested_questions": ["Apa risiko utama kedai makan?", "Bagaimana menguji permintaan penghantaran?"]}
B_LAPORAN = {"data": [{"text": "Ringkasan: modal sekitar {f1}.", "figures": ["f1"], "section": 1}, {"text": "Kajian meja daripada data awam sahaja.", "figures": [], "section": 2},
                      {"text": "Langkah pertama ialah tinjau pesaing berhampiran.", "figures": [], "section": 8}],
             "opinion": None, "action": None, "charts": [], "suggested_questions": ["Apa risiko utama kafe kecil?"]}
UNJURAN_JAWAPAN = {"data": [{"text": "Pada senario sederhana, untung bersih sebulan ialah {f%s}.", "figures": ["f%s"]}], "opinion": None, "action": None,
                   "suggested_questions": ["Apa risiko utama kedai makan?"]}
PERBANDINGAN = {"data": [{"text": "Modal kedai makan sekitar {f1}, manakala tuisyen mempunyai medan data yang lain.", "figures": ["f1"]}],
                "opinion": None, "action": None, "suggested_questions": ["Apa risiko utama tuisyen?"]}


KIRA_MARGIN = {"revenue": {"nilai": 10000, "petikan": "hasil jualan RM10,000"}, "variable_cost": {"nilai": 6000, "petikan": "kos berubah RM6,000"}}
KIRA_B_NASIHAT = {"data": [{"text": "Margin kasar anda ialah {f3}.", "figures": ["f3"]}, {"text": "Hasil jualan anda {f1} dan kos berubah anda {f2}.", "figures": ["f1", "f2"]}],
                  "opinion": "Semak dahulu kos berubah sebelum menukar harga.", "action": "Senaraikan harga tiga pesaing minggu ini.", "charts": [],
                  "suggested_questions": ["Apa risiko utama kedai makan?", "Cuaca esok di Klang"]}


def unjuran_jawapan(nombor):
    return json.loads(json.dumps(UNJURAN_JAWAPAN).replace("%s", str(nombor)))


# Setiap kes: nama, soalan, fungsi yang memulangkan (haiku, sonnet, pengelas, rekod), jangkaan.
# Jangkaan: ok, kod (jika ditolak), laluan Orchestrator, model_used, panggilan haiku/sonnet/pengelas, mesej kuota dikira, ada angka bersumber,
# teks tambahan yang dibenarkan memuatkan angka (blok unjuran), laporan.
KES = [
    ("a_fakta_modal", "Berapa modal buka kedai makan?", lambda: (FakeHaiku([a_reply()]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=["Apa risiko utama kedai makan?"])),
    ("a_kos_kategori", "Berapa kos sewa kios mall?", lambda: (FakeHaiku([a_reply("Sewa kios mall dalam data kami ialah {f1}.", ["Apa risiko utama kios mall?"])]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=["Apa risiko utama kios mall?"])),
    ("b_nasihat", "Patutkah kedai makan fokus pada saluran penghantaran?", lambda: (FakeHaiku([a_reply()]), FakeHaiku([B_NASIHAT], tokens=(300, 150)), None, RECORDS),
     dict(ok=True, laluan="B", model="sonnet", haiku=0, sonnet=1, kuota=1, bersumber=True, cadangan=["Apa risiko utama kedai makan?"], tindakan=True)),
    ("b_laporan_penuh", "Buat laporan penuh untuk kafe kecil di Petaling",
     lambda: (FakeHaiku([{"unsupported_claims": []}]), FakeHaiku([B_LAPORAN], tokens=(300, 150)), None, RECORDS),
     dict(ok=True, laluan="B", model="sonnet", haiku=1, sonnet=1, kuota=1, bersumber=True, cadangan=["Apa risiko utama kafe kecil?"], laporan=True)),
    ("unjuran_lengkap", "Unjuran untung jual nasi lemak harga RM5 kos RM2 450 unit sebulan, kos tetap RM300 dan modal RM1,000",
     lambda: (FakeHaiku([EKSTRAK, "BINA"]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=2, sonnet=0, kuota=1, bersumber=True, unjuran=True, cadangan=["Apa risiko utama kedai makan?"])),
    ("unjuran_tanya_satu_soalan", "Unjuran untung jual nasi lemak harga RM5", lambda: (FakeHaiku([{"unit_price": 5}]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=False, teks_tepat="Berapakah kos seunit dalam ringgit?")),
    ("perbandingan_data_cukup", "Bandingkan modal kedai makan dengan tuisyen", lambda: (FakeHaiku([PERBANDINGAN]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=["Apa risiko utama tuisyen?"])),
    ("perbandingan_data_nipis", "Bandingkan modal kedai makan dengan tuisyen",
     lambda: (FakeHaiku([PERBANDINGAN]), None, None, kosongkan("education", ["modal", "margin", "persaingan", "risiko", "pelanggan"])),
     dict(ok=False, kod="compare_thin", laluan="A", haiku=0, sonnet=0, kuota=0)),
    ("ditolak_jaminan", "Bagi saya jaminan bisnes kafe di Petaling pasti untung", lambda: (FakeHaiku([a_reply()]), None, None, RECORDS),
     dict(ok=False, kod="rejected", laluan="rejected", haiku=0, sonnet=0, kuota=0)),
    ("ditolak_pelaburan", "Saya nak labur RM10,000 dalam kedai runcit. Patutkah saya?", lambda: (FakeHaiku([a_reply()]), None, None, RECORDS),
     dict(ok=False, kod="rejected", laluan="rejected", haiku=0, sonnet=0, kuota=0)),
    ("luar_skop", "Apa cuaca hari ini?", lambda: (FakeHaiku([a_reply()]), None, FakeClassifier({"route": "out_of_scope"}), RECORDS),
     dict(ok=False, kod="out_of_scope", laluan="out_of_scope", haiku=0, sonnet=0, pengelas=1, kuota=1)),
    ("tiada_data", "apa itu SST", lambda: (FakeHaiku([a_reply()]), None, None, RECORDS),
     dict(ok=False, kod="no_data", laluan="A", haiku=0, sonnet=0, kuota=0)),
    ("tanpa_industri", "Berapa kos sewa?", lambda: (FakeHaiku([a_reply()]), None, None, RECORDS),
     dict(ok=False, kod="no_data", laluan="A", haiku=0, sonnet=0, kuota=0)),
    # Soalan pengiraan (app/kira.py): Haiku mengekstrak sekali, kod mengesahkan, mengira dan menyusun jawapan (laluan A tanpa jawapan model).
    ("kira_margin_lengkap", "Kira margin kasar saya: hasil jualan RM10,000 dan kos berubah RM6,000",
     lambda: (FakeHaiku([KIRA_MARGIN]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=[])),
    ("kira_breakeven_tanya_satu_soalan", "Kira breakeven unit, kos tetap sebulan RM3,000 dan harga jual seunit RM10",
     lambda: (FakeHaiku([{"fixed_cost": {"nilai": 3000, "petikan": "kos tetap sebulan RM3,000"},
                          "unit_price": {"nilai": 10, "petikan": "harga jual seunit RM10"}}]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=False, teks_tepat="Berapakah kos seunit dalam ringgit?")),
    ("kira_penyata_untung_rugi_lengkap", "Kira penyata untung rugi: hasil RM50,000, kos barang dijual RM30,000 dan kos operasi RM8,000",
     lambda: (FakeHaiku([{"revenue": {"nilai": 50000, "petikan": "hasil RM50,000"}, "cost_of_goods": {"nilai": 30000, "petikan": "kos barang dijual RM30,000"},
                          "operating_cost": {"nilai": 8000, "petikan": "kos operasi RM8,000"}}]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=[])),
    ("kira_nilai_mustahil", "Kira kos barang dijual: stok awal RM100, belian dalam tempoh RM100 dan stok akhir RM500",
     lambda: (FakeHaiku([{"opening_stock": {"nilai": 100, "petikan": "stok awal RM100"}, "purchases": {"nilai": 100, "petikan": "belian dalam tempoh RM100"},
                          "closing_stock": {"nilai": 500, "petikan": "stok akhir RM500"}}]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=False, cadangan=[])),
    ("kira_b_nasihat", "Patutkah saya naikkan harga jika margin kasar hasil jualan RM10,000 dan kos berubah RM6,000?",
     lambda: (FakeHaiku([KIRA_MARGIN]), FakeHaiku([KIRA_B_NASIHAT], tokens=(300, 150)), None, RECORDS),
     dict(ok=True, laluan="B", model="sonnet", haiku=1, sonnet=1, kuota=1, bersumber=True, cadangan=["Apa risiko utama kedai makan?"], tindakan=True)),
    # Topik berpaut (banyak input): satu mesej senarai bila input tiada; kunci kira-kira imbang; ramalan tiga tempoh. Haiku sekali, jawapan disusun kod.
    ("kira_aliran_tunai_senarai_dalam_satu_mesej", KES_KIRA["aliran_tunai"]["tiada"][0],
     lambda: (FakeHaiku([KES_KIRA["aliran_tunai"]["tiada"][1]]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=False, teks_senarai=KES_KIRA["aliran_tunai"]["tiada"][2])),
    ("kira_kunci_kira_kira_imbang", KUNCI_SOALAN, lambda: (FakeHaiku([KUNCI_EKSTRAK]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=[], imbang=True)),
    ("kira_ramalan_tiga_tempoh", RAMALAN_SOALAN, lambda: (FakeHaiku([RAMALAN_EKSTRAK]), None, None, RECORDS),
     dict(ok=True, laluan="A", model="haiku", haiku=1, sonnet=0, kuota=1, bersumber=True, cadangan=[], tempoh=3)),
]


class TestSoalanEmas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.user = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.room = quota.start_room(self.db, self.user, "emas", SEKARANG)

    def tearDown(self):
        self.db.close()

    def jalankan(self, soalan, haiku, sonnet, pengelas, rekod):
        return channel.answer(self.db, self.user, self.room, soalan, SEKARANG, rekod, haiku, HARGA, classifier=pengelas, sonnet=sonnet)

    def test_sekurang_kurangnya_sepuluh_soalan_merentasi_semua_jenis(self):
        self.assertGreaterEqual(len(KES), 10)
        self.assertEqual(len({k[0] for k in KES}), len(KES))
        jenis = {k[0] for k in KES}
        for perlu in ("a_fakta_modal", "b_nasihat", "b_laporan_penuh", "unjuran_lengkap", "perbandingan_data_cukup", "perbandingan_data_nipis",
                      "ditolak_jaminan", "ditolak_pelaburan", "luar_skop", "tiada_data", "tanpa_industri"):
            self.assertIn(perlu, jenis)

    def test_dokumen_9_menyebut_bilangan_soalan_yang_betul(self):
        import os
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "docs", "09-laporan-kualiti-dan-ujian.md"),
                  encoding="utf-8") as f:
            self.assertIn("mengandungi %d soalan tetap" % len(KES), f.read())

    def test_jangkaan_setiap_soalan(self):
        for nama, soalan, bina, jangka in KES:
            with self.subTest(nama):
                self.db.conn.execute("DELETE FROM daily_costs")
                self.db.conn.execute("UPDATE rooms SET message_count=0, tokens_used=0, clarify_count=0 WHERE id=?", (self.room,))
                haiku, sonnet, pengelas, rekod = bina()
                if nama == "unjuran_lengkap":  # nombor penanda bagi untung bersih senario sederhana ditentukan kod
                    from app import data_agent
                    d = data_agent.fetch(soalan, rekod)
                    figs = P.figures(P.compute(dict(EKSTRAK)), start=len(d["figures"]) + 1)
                    haiku.replies[1] = unjuran_jawapan([f["id"] for f in figs if f["context"] == "Untung bersih senario sederhana sebulan"][0][1:])
                self.assertEqual(orchestrator.classify(soalan, None if pengelas is None else FakeClassifier({"route": "out_of_scope"})).route, jangka["laluan"])
                r = self.jalankan(soalan, haiku, sonnet, pengelas, rekod)
                self.assertEqual(r["ok"], jangka["ok"], r)
                self.assertEqual(len(haiku.calls), jangka["haiku"])
                self.assertEqual(0 if sonnet is None else len(sonnet.calls), jangka["sonnet"])
                self.assertEqual(0 if pengelas is None else len(pengelas.calls), jangka.get("pengelas", 0))
                self.assertEqual(self.db.one("SELECT message_count FROM rooms WHERE id=?", (self.room,))["message_count"], jangka["kuota"])
                self.assertIn(channel.DISCLAIMER, r["disclaimer"])
                if not jangka["ok"]:
                    self.assertEqual(r["code"], jangka["kod"])
                    self.assertNotIn("text", r)
                    self.assertFalse(style.has_dash(r["message"]))
                    continue
                self.semak_jawapan(r, jangka)

    def semak_jawapan(self, r, jangka):
        teks = r["text"]
        self.assertEqual(r["model_used"], jangka["model"])
        self.assertFalse(style.has_dash(teks))
        if "teks_tepat" in jangka:
            self.assertEqual(teks, jangka["teks_tepat"])
            self.assertTrue(style.is_wellformed_question(teks))
        if "teks_senarai" in jangka:  # topik berpaut: satu mesej yang menyenaraikan semua input yang tiada, tepat satu tanda tanya
            self.assertEqual(teks, jangka["teks_senarai"])
            self.assertEqual(teks.count("?"), 1)
        if jangka.get("imbang"):  # kunci kira-kira: aset sama dengan liabiliti tambah ekuiti awal dan akhir
            self.assertIn("| Semakan imbangan awal (beza aset dan liabiliti tambah ekuiti) | RM0.00 |", teks)
            self.assertIn("| Semakan imbangan akhir (beza) | RM0.00 |", teks)
        if jangka.get("tempoh"):
            self.assertIn("| Tempoh %d |" % jangka["tempoh"], teks)
            self.assertNotIn("Tempoh %d" % (jangka["tempoh"] + 1), teks)
        # angka bersumber: setiap figure ada sumber, status sah dan rekod
        self.assertEqual(bool(r["figures"]), jangka["bersumber"])
        for f in r["figures"]:
            self.assertTrue(f["source"] and f["status"] in evidence.STATUS_CODES and f["record_id"] and f["version"], f)
            self.assertIn(f["value"], teks)
        # tiada angka ditaip model: setiap nilai wang atau peratus dalam teks datang daripada figures atau blok unjuran kod
        for n in evidence.find_numbers(teks):
            self.assertTrue(any(n in f["value"] for f in r["figures"]) or n in BLOK_UNJURAN, "angka tidak bersumber: %s" % n)
        if jangka.get("unjuran"):
            self.assertIn("RM1,050.00", teks)
            self.assertIn(P.DISCLAIMER, r["disclaimer"])
            self.assertIn(P.DISCLAIMER, teks)
        # soalan cadangan berbentuk betul dan sama dengan jangkaan tetap
        for s in r["suggested_questions"]:
            self.assertTrue(style.is_wellformed_question(s), s)
        if "cadangan" in jangka:
            self.assertEqual(r["suggested_questions"], jangka["cadangan"])
        if jangka.get("tindakan"):
            self.assertIn(style.ACTION_LABEL + ":", teks)
            self.assertIn(style.OPINION_LABEL + ":", teks)
        if jangka.get("laporan"):  # laporan penuh: 9 bahagian dan disclaimer pada hujung teks
            for no, tajuk in enumerate(style.REPORT_SECTIONS, 1):
                self.assertIn("%d. %s" % (no, tajuk), teks)
            self.assertTrue(teks.rstrip().endswith(channel.DISCLAIMER))


if __name__ == "__main__":
    unittest.main()


class TestGolden_PintuTeksAkhir(unittest.TestCase):
    def test_soalan_emas_penanda_bersama_juta_dibuang(self):
        db = DB()
        try:
            user = auth.add_user(db, "b@contoh.my", SEKARANG)
            room = quota.start_room(db, user, "emas", SEKARANG)
            jahat = a_reply("Modal permulaan sekitar {f1} juta.")
            jahat["data"].insert(1, {"text": "Modal sebenar ialah {f1}.", "figures": ["f1"]})
            r = channel.answer(db, user, room, "Berapa modal buka kedai makan?", SEKARANG, RECORDS, FakeHaiku([jahat]), HARGA)
            self.assertTrue(r["ok"], r)
            self.assertNotIn("juta", r["text"])
            self.assertNotIn("sekitar RM", r["text"])  # butir "{f1} juta" dibuang; butir sah kekal
            self.assertIn("Modal sebenar ialah", r["text"])
            self.assertEqual(len(r["figures"]), 1)
        finally:
            db.close()
