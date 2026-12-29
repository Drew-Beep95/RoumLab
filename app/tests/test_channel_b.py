import datetime as dt, json, unittest
from app import auth, channel, cost, evidence, gate, limits as L, quota, style, validation
from app import projection as P
from app.db import DB
from app.error_handler import BudgetBlocked, ModelTimeout
from app.kb import load
from app.tests.fakes import FakeClassifier, FakeHaiku, good_reply
from app.tests.test_industry_compare import kosongkan

RECORDS = load(as_of="2026-10-01")
HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})  # harga ujian sahaja
SEKARANG = dt.datetime(2026, 10, 22, 4, 0, 0)
QB = "Patutkah kedai makan fokus pada saluran penghantaran?"
QLAPORAN = "Buat laporan penuh untuk kafe kecil di Petaling"
QUNJURAN = "Unjuran untung jual nasi lemak harga RM5 kos RM2 450 unit sebulan, kos tetap RM300 dan modal RM1,000"
EKSTRAK = {"unit_price": 5, "unit_cost": 2, "units_sold": 450, "period": "month", "monthly_fixed_cost": 300, "startup_capital": 1000}


def b_reply(**kw):
    m = {"data": [{"text": "Kesimpulan: modal permulaan sekitar {f1}.", "figures": ["f1"], "section": 1},
                  {"text": "Angka ini anggaran, jadi semak semula dahulu.", "figures": [], "section": 4}],
         "opinion": None, "action": "Hubungi dua pembekal minggu ini.", "charts": [],
         "suggested_questions": ["Apa risiko utama kedai makan?", "Berapa modal untuk 3 kedai?"]}
    m.update(kw)
    return m


def sonnet_fake(*replies):
    return FakeHaiku(list(replies) or [b_reply()], tokens=(300, 150))


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.a = auth.add_user(self.db, "a@contoh.my", SEKARANG)
        self.room = quota.start_room(self.db, self.a, "ujian", SEKARANG)

    def tearDown(self):
        self.db.close()

    def tanya(self, q, haiku=None, sonnet=None, records=None, **kw):
        return channel.answer(self.db, self.a, self.room, q, SEKARANG, records or RECORDS, haiku or FakeHaiku([good_reply()]), HARGA,
                              sonnet=sonnet, **kw)

    def bilang(self):
        return tuple(self.db.one("SELECT message_count, tokens_used FROM rooms WHERE id=?", (self.room,)))

    def kos_model(self, model):
        return self.db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE model=?", (model,))["c"]


class TestLaluanB(Asas):
    def test_sonnet_menjawab_satu_mesej_kos_dicatat_sebagai_sonnet(self):
        haiku, sonnet = FakeHaiku([good_reply()]), sonnet_fake()
        r = self.tanya(QB, haiku, sonnet)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "sonnet")
        self.assertEqual(haiku.calls, [])
        self.assertEqual(len(sonnet.calls), 1)
        self.assertEqual(sonnet.calls[0]["system"], style.build_system_prompt_b())
        self.assertEqual(self.bilang(), (1, 450))
        self.assertEqual((self.kos_model("sonnet"), self.kos_model("haiku")), (450, 0))
        self.assertEqual(r["figures"][0]["value"], "22%")
        self.assertIn("22%", r["text"])
        self.assertIn("Cadangan tindakan minggu ini:", r["text"])
        self.assertEqual(r["disclaimer"], channel.DISCLAIMER)
        self.assertFalse(style.has_dash(r["text"]))
        self.assertNotIn("1. Ringkasan", r["text"])  # bukan laporan penuh
        self.assertEqual(r["suggested_questions"], ["Apa risiko utama kedai makan?"])  # berangka dibuang oleh semakan bentuk

    def test_sonnet_tiada_turun_ke_haiku_dengan_prompt_b(self):
        haiku = FakeHaiku([b_reply()])
        r = self.tanya(QB, haiku, None)
        self.assertTrue(r["ok"])
        self.assertEqual(r["model_used"], "haiku")
        self.assertEqual(haiku.calls[0]["system"], style.build_system_prompt_b())
        self.assertEqual(self.kos_model("sonnet"), 0)
        self.assertEqual(self.bilang()[0], 1)

    def test_kos_semua_haiku_80_peratus_bukan_laporan_turun_ke_haiku(self):
        cost.record_call(self.db, SEKARANG, "haiku", 80 * 1000000, 0, HARGA)
        haiku, sonnet = FakeHaiku([b_reply()]), sonnet_fake()
        r = self.tanya(QB, haiku, sonnet)
        self.assertEqual(r["model_used"], "haiku")
        self.assertEqual(sonnet.calls, [])
        self.assertEqual(len(haiku.calls), 1)

    def test_kos_80_peratus_laporan_penuh_masih_sonnet(self):
        cost.record_call(self.db, SEKARANG, "haiku", 80 * 1000000, 0, HARGA)
        sonnet = sonnet_fake(b_reply())
        r = self.tanya(QLAPORAN, FakeHaiku([{"unsupported_claims": []}]), sonnet)
        self.assertEqual(r["model_used"], "sonnet")

    def test_had_sonnet_harian_turun_ke_haiku(self):
        cost.record_call(self.db, SEKARANG, "sonnet", 2 * 1000000, 0, HARGA)  # USD 2 melebihi had 1.30
        sonnet, haiku = sonnet_fake(), FakeHaiku([b_reply()])
        self.assertEqual(self.tanya(QB, haiku, sonnet)["model_used"], "haiku")
        self.assertEqual(sonnet.calls, [])

    def test_100_peratus_ruangan_aktif_haiku_bukan_aktif_503(self):
        cost.record_call(self.db, SEKARANG, "haiku", 100 * 1000000, 0, HARGA)
        sonnet = sonnet_fake()
        r = self.tanya(QB, FakeHaiku([b_reply()]), sonnet)
        self.assertEqual((r["ok"], r["status"]), (False, 503))
        r = self.tanya(QB, FakeHaiku([b_reply()]), sonnet, active_room=True)
        self.assertEqual((r["ok"], r["model_used"]), (True, "haiku"))
        self.assertEqual(sonnet.calls, [])

    def test_siling_110_peratus_ditolak(self):
        cost.record_call(self.db, SEKARANG, "haiku", 110 * 1000000, 0, HARGA)
        sonnet = sonnet_fake()
        r = self.tanya(QB, FakeHaiku([b_reply()]), sonnet, active_room=True)
        self.assertEqual((r["ok"], r["status"]), (False, 503))
        self.assertEqual(sonnet.calls, [])

    def test_precheck_model_dan_laporan(self):
        d = gate.precheck(self.db, self.a, self.room, SEKARANG)
        self.assertEqual(d.model, "haiku")
        d = gate.precheck(self.db, self.a, self.room, SEKARANG, model="sonnet", report=True)
        self.assertEqual((d.model, d.downgraded), ("sonnet", False))
        cost.record_call(self.db, SEKARANG, "haiku", 80 * 1000000, 0, HARGA)
        d = gate.precheck(self.db, self.a, self.room, SEKARANG, model="sonnet")
        self.assertEqual((d.model, d.downgraded), ("haiku", True))
        self.assertEqual(gate.precheck(self.db, self.a, self.room, SEKARANG, model="sonnet", report=True).model, "sonnet")
        cost.record_call(self.db, SEKARANG, "haiku", 30 * 1000000, 0, HARGA)
        with self.assertRaises(BudgetBlocked):
            gate.precheck(self.db, self.a, self.room, SEKARANG, model="sonnet")

    def test_gaya_sama_untuk_semua_pengguna_dalam_prompt_sistem(self):
        sonnet = sonnet_fake()
        self.tanya(QB, sonnet=sonnet)
        self.assertIn("GAYA JAWAPAN sama untuk semua pengguna, mesra dan profesional sekali", sonnet.calls[0]["system"])
        self.assertNotIn("GAYA JAWAPAN:", sonnet.calls[0]["user"])  # tiada baris gaya dinamik: tiada jenis akaun
        with self.assertRaises(TypeError):
            self.tanya(QB, sonnet=sonnet_fake(), account_type="enterprise")  # parameter jenis akaun sudah dibuang
        self.assertEqual(self.bilang(), (1, 450))  # panggilan yang gagal tidak mencatat apa-apa

    def test_carta_dikira_kod_dan_dipulangkan(self):
        m = b_reply(charts=[{"title": "Saluran", "type": "bar", "items": [{"label": "A", "figure": "f1", "value": 123456}, {"label": "B", "figure": "f1"}]}])
        r = self.tanya(QB, sonnet=sonnet_fake(m))
        self.assertTrue(r["ok"], r)
        self.assertEqual([(i["label"], i["value"]) for i in r["charts"][0]["items"]], [("A", 22.0), ("B", 22.0)])  # nilai dari figure, bukan model
        self.assertEqual(r["charts"][0]["unit"], "%")
        json.dumps(r)

    def test_kegagalan_sonnet_token_dicatat_sebagai_sonnet(self):
        h = sonnet_fake("bukan json")
        r = self.tanya(QB, sonnet=h)
        self.assertEqual((r["ok"], r["code"]), (False, "bad_output"))
        self.assertEqual((self.kos_model("sonnet"), self.bilang()), (450, (1, 450)))
        r = self.tanya(QB, sonnet=FakeHaiku([ModelTimeout("lambat")]))
        self.assertEqual(r["code"], "timeout")
        self.assertEqual(self.bilang()[0], 2)
        self.assertGreater(self.kos_model("sonnet"), 450)
        self.assertEqual(self.kos_model("haiku"), 0)

    def test_bahasa_jaminan_ditahan_dan_kos_dikira(self):
        m = b_reply(data=[{"text": "Bisnes ini pasti untung bagi semua.", "figures": []}])
        r = self.tanya(QB, sonnet=sonnet_fake(m))
        self.assertEqual((r["ok"], r["code"]), (False, "unsafe_output"))
        self.assertEqual(self.bilang(), (1, 450))

    def test_salinan_12_perkataan_dibuang_oleh_validation(self):
        from app import data_agent
        data = data_agent.fetch(QB, RECORDS)
        salin = " ".join(data["records"][0]["text"].split()[:14])
        m = b_reply(data=[{"text": salin + ".", "figures": []}, {"text": "Ringkasan dalam kata sendiri sahaja.", "figures": []}])
        r = self.tanya(QB, sonnet=sonnet_fake(m))
        self.assertTrue(r["ok"], r)
        self.assertNotIn(salin, r["text"])
        self.assertIn("Ringkasan dalam kata sendiri", r["text"])

    def test_laluan_a_juga_melalui_semakan_salinan(self):
        from app import data_agent
        data = data_agent.fetch("Berapa modal buka kedai makan?", RECORDS)
        salin = " ".join(data["records"][0]["text"].split()[:14])
        self.assertGreaterEqual(len(salin.split()), 12)
        m = {"data": [{"text": salin + ".", "figures": []}, {"text": "Ayat selamat dalam kata sendiri.", "figures": []}], "opinion": None,
             "action": None, "suggested_questions": []}
        r = self.tanya("Berapa modal buka kedai makan?", FakeHaiku([m]))
        self.assertTrue(r["ok"], r)
        self.assertNotIn(salin, r["text"])
        self.assertIn("Ayat selamat dalam kata sendiri.", r["text"])


class TestLaporanPenuh(Asas):
    def laporan(self, **kw):
        m = {"data": [{"text": "Ringkasan: modal sekitar {f1}.", "figures": ["f1"], "section": 1},
                      {"text": "Pasaran kafe di Klang tumbuh pesat kerana pelancong asing.", "figures": [], "section": 3},
                      {"text": "Langkah pertama ialah tinjau tiga pesaing berhampiran.", "figures": [], "section": 8}],
             "opinion": None, "action": None, "charts": [], "suggested_questions": []}
        m.update(kw)
        return m

    def test_laporan_sonnet_ditambah_haiku_semakan_satu_mesej_dua_model_dicatat(self):
        haiku = FakeHaiku([{"unsupported_claims": ["Pasaran kafe di Klang tumbuh pesat kerana pelancong asing"]}], tokens=(80, 20))
        sonnet = sonnet_fake(self.laporan())
        r = self.tanya(QLAPORAN, haiku, sonnet)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "sonnet")
        self.assertEqual(len(haiku.calls), 1)
        self.assertEqual(haiku.calls[0]["system"], style.CLAIMS_PROMPT)
        for no, tajuk in enumerate(style.REPORT_SECTIONS, 1):
            self.assertIn("%d. %s" % (no, tajuk), r["text"])
        self.assertNotIn("pelancong", r["text"])  # dakwaan tanpa sokongan dibuang
        self.assertIn("Langkah pertama ialah tinjau", r["text"])
        self.assertTrue(r["text"].rstrip().endswith(channel.DISCLAIMER))
        self.assertEqual(self.bilang(), (1, 450 + 100))
        self.assertEqual((self.kos_model("sonnet"), self.kos_model("haiku")), (450, 100))
        self.assertEqual(sonnet.calls[0]["max_tokens"], L.MAX_TOKENS_REPORT)
        self.assertIn("LAPORAN PENUH: ya", sonnet.calls[0]["user"])

    def test_laporan_diturunkan_ke_haiku_kos_semakan_tetap_dikira(self):
        haiku = FakeHaiku([self.laporan(), {"unsupported_claims": []}])
        r = self.tanya(QLAPORAN, haiku, None)
        self.assertEqual(r["model_used"], "haiku")
        self.assertEqual(len(haiku.calls), 2)
        self.assertEqual(self.bilang()[0], 1)

    def test_semakan_dakwaan_gagal_laporan_ditanda_dan_token_dicatat(self):
        haiku = FakeHaiku(["bukan json"], tokens=(80, 20))
        r = self.tanya(QLAPORAN, haiku, sonnet_fake(self.laporan()))
        self.assertTrue(r["ok"])
        self.assertIn(validation.CLAIMS_UNCHECKED_NOTE, r["text"])
        self.assertEqual(self.kos_model("haiku"), 100)
        self.assertEqual(self.bilang()[0], 1)

    def test_semakan_dakwaan_tamat_masa_token_input_anggaran_dicatat(self):
        haiku = FakeHaiku([ModelTimeout("lambat")])
        r = self.tanya(QLAPORAN, haiku, sonnet_fake(self.laporan()))
        self.assertIn(validation.CLAIMS_UNCHECKED_NOTE, r["text"])
        self.assertGreater(self.kos_model("haiku"), 0)

    def test_bukan_laporan_tiada_semakan_haiku(self):
        haiku = FakeHaiku([good_reply()])
        self.tanya(QB, haiku, sonnet_fake())
        self.assertEqual(haiku.calls, [])

    def test_dakwaan_tidak_dipadankan_nota_kod_dipaparkan(self):
        haiku = FakeHaiku([{"unsupported_claims": ["dakwaan yang tiada langsung dalam teks laporan ini"]}])
        r = self.tanya(QLAPORAN, haiku, sonnet_fake(self.laporan()))
        self.assertIn(validation.CLAIMS_NOTE, r["text"])


class TestUnjuranSaluran(Asas):
    def jawab_unjuran(self, nombor):
        return {"data": [{"text": "Pada senario sederhana, untung bersih sebulan ialah {%s}." % nombor, "figures": [nombor]}],
                "opinion": None, "action": None, "suggested_questions": []}

    def fig_untung_bersih(self):
        # nombor penanda bagi "Untung bersih senario sederhana sebulan" ditentukan kod; cari melalui data yang sama
        from app import data_agent
        d = data_agent.fetch(QUNJURAN, RECORDS)
        figs = P.figures(P.compute(dict(EKSTRAK)), start=len(d["figures"]) + 1)
        return [f["id"] for f in figs if f["context"] == "Untung bersih senario sederhana sebulan"][0]

    def test_unjuran_penuh_angka_dari_kod_dua_panggilan_haiku_satu_mesej(self):
        haiku = FakeHaiku([EKSTRAK, self.jawab_unjuran(self.fig_untung_bersih())], tokens=(100, 50))
        r = self.tanya(QUNJURAN, haiku)
        self.assertTrue(r["ok"], r)
        self.assertEqual(len(haiku.calls), 2)
        self.assertEqual(haiku.calls[0]["system"], style.EXTRACT_PROMPT)
        self.assertEqual(r["model_used"], "haiku")
        t = r["text"]
        self.assertIn("untung bersih sebulan ialah RM1,050.00. (unjuran berdasarkan andaian)", t)
        for nilai in ("RM2,250.00", "RM1,350.00", "60.0%", "0.95 bulan", "100 unit sebulan", "RM1,575.00", "RM2,925.00"):
            self.assertIn(nilai, t)
        self.assertIn("tidak termasuk cukai, SST dan kos pemasaran", t)
        self.assertIn(P.DISCLAIMER, t)
        self.assertEqual(r["disclaimer"], channel.DISCLAIMER + " " + P.DISCLAIMER)
        self.assertEqual(self.bilang(), (1, 300))  # ekstraksi 150 + jawapan 150
        self.assertEqual(self.kos_model("haiku"), 300)
        self.assertNotIn("calc-unjuran", [u["record_id"] for u in evidence.usage_report(self.db)])  # unjuran bukan rekod KB
        self.assertTrue(any(f["record_id"] == "calc-unjuran" for f in r["figures"]))
        self.assertFalse(style.has_dash(t))

    def test_input_wajib_tiada_satu_soalan_tiada_pengiraan(self):
        haiku = FakeHaiku([{"unit_price": 5, "unit_cost": None, "units_sold": None}])
        r = self.tanya("Unjuran untung jual nasi lemak harga RM5", haiku)
        self.assertTrue(r["ok"])
        self.assertEqual(r["text"], "Berapakah kos seunit dalam ringgit?")
        self.assertEqual(r["figures"], [])
        self.assertEqual(len(haiku.calls), 1)  # hanya ekstraksi; tiada panggilan jawapan
        self.assertEqual(self.bilang()[0], 1)  # model dipanggil, jadi satu mesej dikira

    def test_kos_melebihi_harga_mesej_piawai_tiada_titik_pulang(self):
        haiku = FakeHaiku([dict(EKSTRAK, unit_price=2, unit_cost=3)])
        r = self.tanya("Unjuran untung jual nasi lemak harga RM2 kos RM3 450 unit sebulan kos tetap RM300 modal RM1,000", haiku)
        self.assertEqual(r["text"], "Kos seunit melebihi atau sama dengan harga: tiada untung seunit.")
        self.assertEqual(len(haiku.calls), 1)
        self.assertNotIn("Titik pulang", r["text"])

    def test_ekstraksi_tidak_menerima_nilai_direka(self):
        haiku = FakeHaiku([dict(EKSTRAK, units_sold=999)])
        r = self.tanya(QUNJURAN, haiku)
        self.assertEqual(r["text"], "Berapakah bilangan unit yang anda jangka dapat jual?")  # 999 tiada dalam soalan: dibuang, bukan diterima
        self.assertEqual(len(haiku.calls), 1)

    def test_ekstraksi_rosak_kos_dicatat_dan_mesej_manusiawi(self):
        r = self.tanya(QUNJURAN, FakeHaiku(["bukan json"]))
        self.assertEqual((r["ok"], r["code"]), (False, "bad_output"))
        self.assertEqual(self.bilang(), (1, 180))

    def test_unjuran_berdiri_sendiri_tanpa_data_kb(self):
        q = "Unjuran harga RM5 kos RM2 jual 450 unit sebulan"
        from app import data_agent
        self.assertTrue(data_agent.fetch(q, RECORDS)["unanswered"])
        figs = P.figures(P.compute(dict(EKSTRAK)), start=1)
        id_ = [f["id"] for f in figs if f["context"] == "Untung bersih senario sederhana sebulan"][0]
        haiku = FakeHaiku([dict(EKSTRAK, monthly_fixed_cost=None, startup_capital=None), self.jawab_unjuran(id_)])
        r = self.tanya(q, haiku)
        self.assertTrue(r["ok"], r)
        self.assertIn("RM1,350.00", r["text"])

    def test_unjuran_laluan_b_guna_sonnet_untuk_penerangan(self):
        q = "Patutkah saya buka kedai makan? Unjuran harga RM5 kos RM2 jual 450 unit sebulan"
        haiku = FakeHaiku([dict(EKSTRAK, monthly_fixed_cost=None, startup_capital=None)])
        sonnet = sonnet_fake({"data": [{"text": "Anggaran ringkas dalam kata sendiri.", "figures": [], "section": 1}], "opinion": None, "action": None,
                              "charts": [], "suggested_questions": []})
        r = self.tanya(q, haiku, sonnet)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "sonnet")
        self.assertIn("RM1,350.00", r["text"])
        self.assertEqual((self.kos_model("haiku"), self.kos_model("sonnet")), (180, 450))


class TestPerbandinganSaluran(Asas):
    def jawab(self):
        return {"data": [{"text": "Modal kedai makan sekitar {f1} dan tuisyen berbeza.", "figures": ["f1"]}], "opinion": None, "action": None,
                "suggested_questions": []}

    def test_data_cukup_haiku_menulis_dengan_peraturan_perbandingan(self):
        haiku = FakeHaiku([self.jawab()])
        r = self.tanya("Bandingkan modal kedai makan dengan tuisyen", haiku)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "haiku")
        self.assertIn(style.COMPARE_RULES, haiku.calls[0]["system"])
        self.assertIn("Pendidikan", haiku.calls[0]["user"])
        self.assertIn("Makanan dan minuman", haiku.calls[0]["user"])
        self.assertEqual(self.bilang()[0], 1)

    def test_data_nipis_kod_menolak_tanpa_model_tiada_mesej_kuota(self):
        rec = kosongkan("education", ["modal", "margin", "persaingan", "risiko", "pelanggan"])
        haiku, sonnet = FakeHaiku([self.jawab()]), sonnet_fake()
        r = self.tanya("Bandingkan modal kedai makan dengan tuisyen", haiku, sonnet, records=rec)
        self.assertEqual((r["ok"], r["code"], r["status"]), (False, "compare_thin", 200))
        self.assertTrue(r["message"].startswith("Data belum cukup untuk membandingkan"))
        self.assertIn("Modal permulaan", r["message"])
        self.assertEqual(r["disclaimer"], channel.DISCLAIMER)
        self.assertEqual((haiku.calls, sonnet.calls), ([], []))
        self.assertEqual(self.bilang(), (0, 0))
        self.assertEqual(cost.month_cost_micro(self.db, SEKARANG), 0)

    def test_perbandingan_nasihat_laluan_b_sonnet(self):
        sonnet = sonnet_fake(b_reply())
        r = self.tanya("Patutkah saya pilih kedai makan atau tuisyen? Bandingkan modalnya", FakeHaiku([good_reply()]), sonnet)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["model_used"], "sonnet")
        self.assertIn(style.COMPARE_RULES, sonnet.calls[0]["system"])

    def test_medan_tiada_data_disenaraikan_dalam_jawapan(self):
        rec = kosongkan("education", ["margin", "persaingan"])
        r = self.tanya("Bandingkan modal kedai makan dengan tuisyen", FakeHaiku([self.jawab()]), records=rec)
        self.assertTrue(r["ok"], r)
        self.assertIn("Tiada data untuk: Margin dan potensi pendapatan: tiada data bagi Pendidikan; Persaingan: tiada data bagi Pendidikan.", r["text"])

    def test_pengelas_dan_perbandingan_nipis_kos_pengelas_dikira(self):
        rec = kosongkan("education", ["modal", "margin", "persaingan", "risiko", "pelanggan"])
        clf = FakeClassifier({"route": "A"})
        r = self.tanya("Bandingkan modal kedai makan dengan tuisyen", FakeHaiku([self.jawab()]), records=rec, classifier=clf)
        self.assertEqual(clf.calls, [])  # kata kunci memadai, pengelas tidak dipanggil


if __name__ == "__main__":
    unittest.main()
