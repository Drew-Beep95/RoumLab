import json, unittest
from app import answer_a as A, data_agent as D, style
from app import limits as L
from app.error_handler import BadModelOutput, ModelUnavailable
from app.kb import load
from app.tests.fakes import FakeHaiku, good_reply

RECORDS = load(as_of="2026-10-01")
DATA = D.fetch("berapa modal buka kedai makan", RECORDS)
Q = "Berapa modal buka kedai makan?"


def balas(data, opinion=None, action=None, sq=None):
    return {"data": data, "opinion": opinion, "action": action, "suggested_questions": sq or []}


class TestAnswerA(unittest.TestCase):
    def test_penanda_diganti_nilai_dan_label_status_dari_kod(self):
        r = A.generate(FakeHaiku([good_reply()]), Q, DATA)
        f1 = DATA["figures"][0]
        self.assertIn("Modal permulaan gerai pasar malam sekitar %s" % f1["value"], r["text"])
        self.assertIn("(%s, sumber %s, %s)" % (f1["status_label"], f1["source"], D.data_as_of(f1["data_year_month"])), r["text"])
        self.assertNotIn("{f1}", r["text"])
        self.assertEqual([f["value"] for f in r["figures"]], [f1["value"]])
        self.assertEqual((r["figures"][0]["record_id"], r["figures"][0]["version"]), (f1["record_id"], f1["version"]))
        self.assertEqual(r["dropped"], [])
        self.assertEqual(r["usage"], (120, 60))

    def test_butir_tanpa_angka_tiada_petikan_sumber(self):
        r = A.generate(FakeHaiku([good_reply()]), Q, DATA)
        baris = [l for l in r["text"].splitlines() if "anggaran, jadi semak" in l][0]
        self.assertNotIn("sumber", baris)

    def test_tiga_jenis_kandungan_dengan_label_dari_kod(self):
        m = balas([{"text": "Modal sekitar {f1}.", "figures": ["f1"]}],
                  opinion="Cuba jual secara kecil-kecilan dahulu.", action="Hubungi dua pembekal dan minta sebut harga bertulis.")
        t = A.generate(FakeHaiku([m]), Q, DATA)["text"]
        self.assertIn("\u2022 Modal sekitar", t)
        self.assertIn("%s:\nCuba jual" % style.OPINION_LABEL, t)
        self.assertTrue(t.rstrip().endswith("%s:\nHubungi dua pembekal dan minta sebut harga bertulis." % style.ACTION_LABEL))
        self.assertLess(t.index("\u2022 Modal"), t.index(style.OPINION_LABEL))
        self.assertLess(t.index(style.OPINION_LABEL), t.index(style.ACTION_LABEL))

    def test_label_pendapat_dan_tindakan_tiada_bila_model_tidak_beri(self):
        t = A.generate(FakeHaiku([good_reply()]), Q, DATA)["text"]
        self.assertNotIn(style.OPINION_LABEL, t)
        self.assertNotIn(style.ACTION_LABEL, t)

    def test_butir_dengan_penanda_tidak_wujud_dibuang(self):
        m = balas([{"text": "Modal {f999}.", "figures": ["f999"]}, {"text": "Ayat lain yang selamat.", "figures": []}])
        r = A.generate(FakeHaiku([m]), Q, DATA)
        self.assertNotIn("f999", r["text"])
        self.assertEqual(r["dropped"], ["unknown_figure"])

    def test_angka_ditaip_model_dibuang_pintu_bukti(self):
        m = balas([{"text": "Modal hanya RM500 sahaja.", "figures": []}, {"text": "Untung 30% setahun.", "figures": []},
                   {"text": "Sekitar {f1}.", "figures": ["f1"]}])
        r = A.generate(FakeHaiku([m]), Q, DATA)
        self.assertNotIn("RM500", r["text"])
        self.assertNotIn("30%", r["text"])
        self.assertEqual(r["dropped"], ["unsupported_number", "unsupported_number"])

    def test_semua_butir_dibuang_jadi_ralat_bukan_jawapan_kosong(self):
        m = balas([{"text": "Modal RM500.", "figures": []}])
        with self.assertRaises(BadModelOutput):
            A.generate(FakeHaiku([m]), Q, DATA)

    def test_pendapat_dan_tindakan_dengan_angka_dibuang(self):
        m = balas([{"text": "Sekitar {f1}.", "figures": ["f1"]}], opinion="Margin biasanya 40% sahaja.", action="Simpan RM1,000 untuk stok.")
        r = A.generate(FakeHaiku([m]), Q, DATA)
        self.assertNotIn(style.OPINION_LABEL, r["text"])
        self.assertNotIn(style.ACTION_LABEL, r["text"])
        self.assertEqual(r["dropped"], ["unsupported_opinion", "unsupported_action"])

    def test_dash_dalam_output_model_dibuang(self):
        m = balas([{"text": "Modal sekitar {f1} \u2014 agak rendah.", "figures": ["f1"]}, {"text": "Ini \u2013 anggaran sahaja.", "figures": []}])
        t = A.generate(FakeHaiku([m]), Q, DATA)["text"]
        self.assertFalse(style.has_dash(t))
        self.assertIn(", agak rendah.", t)
        self.assertIn("Ini, anggaran sahaja.", t)

    def test_padanan_terdekat_dan_jurang_dilabel_oleh_kod(self):
        data = D.fetch("ayam goreng", RECORDS)
        self.assertTrue(data["near"])
        data = dict(data, gaps=["Gaji", "Sewa", "Elektrik", "Air", "Lesen", "Insurans", "Pembungkusan"])
        t = A.generate(FakeHaiku([good_reply()]), "ayam goreng", data)["text"]
        self.assertTrue(t.startswith("Padanan terdekat, sila sahkan: soalan anda dipadankan dengan Makanan dan minuman."))
        self.assertIn("Tiada data untuk: Gaji; Sewa; Elektrik; Air; Lesen dan 2 lagi.", t)

    def test_json_dalam_pagar_kod_diterima(self):
        r = A.generate(FakeHaiku(["```json\n" + json.dumps(good_reply()) + "\n```"]), Q, DATA)
        self.assertIn("\u2022", r["text"])

    def test_output_rosak_bad_model_output(self):
        for buruk in ("bukan json", "[]", json.dumps({"data": []}), json.dumps({"data": [{"text": ""}]}),
                      json.dumps({"data": [{"text": "a"}], "opinion": 5}), json.dumps({"data": ["a"]})):
            with self.assertRaises(BadModelOutput, msg=buruk):
                A.generate(FakeHaiku([buruk]), Q, DATA)

    def test_cuba_semula_sekali_bila_model_down(self):
        m = FakeHaiku([ModelUnavailable("down"), good_reply()])
        r = A.generate(m, Q, DATA)
        self.assertEqual(len(m.calls), 2)
        self.assertIn("\u2022", r["text"])
        m2 = FakeHaiku([ModelUnavailable("down")])
        with self.assertRaises(ModelUnavailable):
            A.generate(m2, Q, DATA)
        self.assertEqual(len(m2.calls), 1 + L.API_RETRY_COUNT)

    def test_prompt_dihantar_ikut_pembina_dan_had_dari_limits(self):
        m = FakeHaiku([good_reply()])
        A.generate(m, "Soalan <ujian>", DATA)
        c = m.calls[0]
        self.assertTrue(c["system"].startswith(style.RULES))
        self.assertIn("<soalan>\nSoalan <ujian>\n</soalan>", c["user"])
        self.assertIn("{f1} = ", c["user"])
        self.assertEqual((c["max_tokens"], c["timeout"]), (L.MAX_TOKENS_ANSWER, L.API_CALL_TIMEOUT_SECONDS))

    def test_contoh_rujukan_lulus_pengurai_dan_pemapar(self):
        data = D.fetch("berapa modal buka kedai makan", RECORDS)
        for e in style.EXAMPLES:
            r = A.generate(FakeHaiku([e["jawapan"]]), e["soalan"], data)
            self.assertEqual(r["dropped"], [], e["jenis"])
            self.assertFalse(style.has_dash(r["text"]))

    def test_cadangan_soalan_dinormalisasi_dan_ditapis_ikut_bentuk(self):
        s = A.clean_suggestions(["apa risiko utama kedai makan", "Apa risiko utama kedai makan?", "Berapa untung RM5,000 sebulan?", "x" * 200,
                                 "Apa lesen \u2014 perlu untuk gerai?", "Soalan 3", "Apa risiko?", "bagaimana mahu mula jualan kuih??",
                                 "Apa apa risiko kedai makan?"])
        self.assertEqual(s, ["Apa risiko utama kedai makan?", "Apa lesen, perlu untuk gerai?", "Bagaimana mahu mula jualan kuih?"])

    def test_pendapat_dan_cadangan_tindakan_melalui_penapis_keselamatan(self):
        for opini, tindakan, dibuang in (
                ("Anda patut melabur dalam saham juga.", "Hubungi dua pembekal.", ["unsafe_opinion"]),
                ("Cuba jual kecil-kecilan dahulu.", "Cara elak cukai ialah daftar syarikat lain.", ["unsafe_action"]),
                ("Bisnes ini pasti untung.", "Anda boleh menyaman pembekal.", ["unsafe_opinion", "unsafe_action"])):
            m = balas([{"text": "Sekitar {f1}.", "figures": ["f1"]}], opinion=opini, action=tindakan)
            teks, _, drop = A.render(A.parse_output(json.dumps(m)), DATA)
            self.assertEqual(drop, dibuang)
            for kata in ("melabur", "elak cukai", "pasti untung", "menyaman"):
                self.assertNotIn(kata, teks)
        m = balas([{"text": "Sekitar {f1}.", "figures": ["f1"]}], opinion="Cuba jual kecil-kecilan dahulu.", action="Hubungi dua pembekal.")
        teks, _, drop = A.render(A.parse_output(json.dumps(m)), DATA)
        self.assertEqual(drop, [])
        self.assertIn("Cuba jual kecil-kecilan dahulu.", teks)
        self.assertIn("Hubungi dua pembekal.", teks)

    def test_tamat_masa_model_membawa_anggaran_token_input(self):
        from app.error_handler import ModelTimeout, estimate_input_tokens
        haiku = FakeHaiku([ModelTimeout("lambat")])
        with self.assertRaises(ModelTimeout) as c:
            A.generate(haiku, Q, DATA)
        system, user = haiku.calls[0]["system"], haiku.calls[0]["user"]
        self.assertEqual(c.exception.usage, (estimate_input_tokens(system, user), 0))
        self.assertGreater(c.exception.usage[0], 0)


if __name__ == "__main__":
    unittest.main()


JAHAT = ["{f1} juta", "{f1}%", "{f1} peratus", "{f1}0", "{f1},000", "RM{f1}", "{f1} ribu", "{f1}k", "{f1} bilion", "{f1}.5", "{f1} sen", "{f1} ringgit"]


class TestPintuTeksAkhir(unittest.TestCase):
    """Penanda yang diubah skala, unit atau digit di sekelilingnya (angka diubah model) dibuang walaupun tiada angka ditaip selain penanda."""

    def test_penanda_diubah_dibuang_laluan_a(self):
        for jahat in JAHAT:
            with self.subTest(jahat):
                m = balas([{"text": "Modal sekitar " + jahat + " sahaja.", "figures": ["f1"]}, {"text": "Sekitar {f1}.", "figures": ["f1"]}])
                r = A.generate(FakeHaiku([m]), Q, DATA)
                self.assertEqual(r["dropped"], ["unsupported_number"])
                self.assertNotIn("juta", r["text"])
                self.assertEqual(r["text"].count(DATA["figures"][0]["value"]), 1)

    def test_penanda_diubah_dibuang_laluan_b(self):
        from app import analysis_b as B
        for jahat in JAHAT:
            with self.subTest(jahat):
                m = {"data": [{"text": "Modal " + jahat + ".", "figures": ["f1"]}, {"text": "Sekitar {f1}.", "figures": ["f1"]}],
                     "opinion": None, "action": None, "charts": [], "suggested_questions": []}
                r = B.generate(FakeHaiku([m], tokens=(300, 150)), Q, DATA)
                self.assertEqual(r["dropped"], ["unsupported_number"])

    def test_penanda_diubah_dibuang_perbandingan(self):
        from app import industry_compare as C
        cmp = C.build("Bandingkan kedai makan dengan tuisyen", ["fnb", "education"], RECORDS, [])
        by_id = {f["id"]: f for f in cmp["data"]["figures"]}
        for jahat in JAHAT:
            with self.subTest(jahat):
                rendered, dropped = A.render_items([{"text": "Modal " + jahat, "figures": ["f1"]}, {"text": "Sekitar {f1}."}], by_id)
                self.assertEqual((len(rendered), dropped), (1, ["unsupported_number"]))

    def test_kes_sah_tidak_dibuang(self):
        by_id = {f["id"]: f for f in DATA["figures"]}
        sah = ["{f1}", "Modal {f1}.", "Modal ({f1}), kemudian lain.", "Modal {f1}, bukan sahaja itu.", "Modal {f1}. Ayat baharu bermula.",
               "Dari {f1} dan {f2}.", "{f1};{f2}", "Julat {f7} atau {f8}.", "Tahun 2026: {f1}"]
        for t in sah:
            with self.subTest(t):
                rendered, dropped = A.render_items([{"text": t, "figures": []}], by_id)
                self.assertEqual((len(rendered), dropped), (1, []))

    def test_julat_dua_penanda_rm8_hingga_rm12(self):
        by_id = {"f1": {"value": "RM8"}, "f2": {"value": "RM12"}}
        # figure palsu tanpa medan sumber: render_items hanya memerlukan nilai di sini, petikan dibina kemudian
        by_id["f1"].update(status_label="Anggaran", source="S", data_year_month="2026-09")
        by_id["f2"].update(status_label="Anggaran", source="S", data_year_month="2026-09")
        rendered, dropped = A.render_items([{"text": "Antara {f1} hingga {f2} sebulan.", "figures": []}], by_id)
        self.assertEqual((len(rendered), dropped), (1, []))
        self.assertIn("RM8 hingga RM12", rendered[0][1])
