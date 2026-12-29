import json, unittest
from app import analysis_b as B, answer_a, data_agent as D, evidence, style
from app import limits as L
from app.error_handler import BadModelOutput, ModelTimeout, ModelUnavailable, estimate_input_tokens
from app.kb import load
from app.tests.fakes import FakeHaiku

RECORDS = load(as_of="2026-10-01")
DATA = D.fetch("berapa modal buka kedai makan", RECORDS)
Q = "Patutkah saya buka kedai makan kecil?"


def balas(data, opinion=None, action=None, charts=None, sq=None):
    return {"data": data, "opinion": opinion, "action": action, "charts": charts or [], "suggested_questions": sq or []}


def fig_id(data, nilai):
    return [f["id"] for f in data["figures"] if f["value"] == nilai][0]


class TestAnalysisB(unittest.TestCase):
    def test_penanda_diganti_kod_dan_lima_langkah_prompt(self):
        m = balas([{"text": "Kesimpulan: modal sekitar {f1}.", "figures": ["f1"]}, {"text": "Data ini anggaran sahaja.", "figures": []}],
                  opinion="Cuba jual secara kecil dahulu.", action="Hubungi dua pembekal minggu ini.")
        h = FakeHaiku([m], tokens=(300, 150))
        r = B.generate(h, Q, DATA)
        f1 = DATA["figures"][0]
        self.assertIn("Kesimpulan: modal sekitar %s" % f1["value"], r["text"])
        self.assertIn("(%s, sumber %s, %s)" % (f1["status_label"], f1["source"], D.data_as_of(f1["data_year_month"])), r["text"])
        self.assertNotIn("{f1}", r["text"])
        self.assertIn("%s:\nCuba jual secara kecil dahulu." % style.OPINION_LABEL, r["text"])
        self.assertTrue(r["text"].rstrip().endswith("%s:\nHubungi dua pembekal minggu ini." % style.ACTION_LABEL))
        self.assertEqual((r["usage"], r["dropped"], r["charts"]), ((300, 150), [], []))
        c = h.calls[0]
        self.assertEqual(c["system"], style.build_system_prompt_b())
        self.assertTrue(c["system"].startswith(style.RULES))
        self.assertNotIn("GAYA JAWAPAN:", c["user"])  # gaya sama untuk semua, ada dalam prompt sistem
        self.assertIn("LAPORAN PENUH: tidak", c["user"])
        self.assertIn("{f1} = ", c["user"])
        self.assertEqual((c["max_tokens"], c["timeout"]), (L.MAX_TOKENS_ANSWER, L.API_CALL_TIMEOUT_SECONDS))

    def test_laporan_penuh_guna_had_token_laporan(self):
        h = FakeHaiku([balas([{"text": "Ringkasan {f1}.", "figures": ["f1"], "section": 1}])])
        B.generate(h, "laporan", DATA, report=True)
        self.assertEqual(h.calls[0]["max_tokens"], L.MAX_TOKENS_REPORT)
        self.assertIn("LAPORAN PENUH: ya", h.calls[0]["user"])

    def test_pintu_bukti_sama_seperti_laluan_a(self):
        m = balas([{"text": "Modal {f999}.", "figures": ["f999"]}, {"text": "Modal hanya RM500 sahaja.", "figures": []},
                   {"text": "Untung 30% setahun.", "figures": []}, {"text": "Sekitar {f1}.", "figures": ["f1"]}])
        r = B.generate(FakeHaiku([m]), Q, DATA)
        self.assertEqual(r["dropped"], ["unknown_figure", "unsupported_number", "unsupported_number"])
        self.assertNotIn("RM500", r["text"])
        self.assertNotIn("30%", r["text"])

    def test_semua_butir_dibuang_bad_model_output_dengan_usage(self):
        with self.assertRaises(BadModelOutput) as c:
            B.generate(FakeHaiku([balas([{"text": "Modal RM500.", "figures": []}])], tokens=(11, 7)), Q, DATA)
        self.assertEqual(c.exception.usage, (11, 7))

    def test_output_rosak_membawa_usage(self):
        for buruk in ("bukan json", "[]", json.dumps({"data": []}), json.dumps({"data": ["a"]}), json.dumps({"data": [{"text": "a"}], "opinion": 3})):
            with self.assertRaises(BadModelOutput, msg=buruk) as c:
                B.generate(FakeHaiku([buruk], tokens=(5, 2)), Q, DATA)
            self.assertEqual(c.exception.usage, (5, 2))

    def test_dash_dibuang_pendapat_selamat_dan_angka_dalam_pendapat_dibuang(self):
        m = balas([{"text": "Modal {f1} \u2014 agak rendah.", "figures": ["f1"]}], opinion="Anda patut melabur dalam saham.", action="Simpan RM1,000.")
        r = B.generate(FakeHaiku([m]), Q, DATA)
        self.assertFalse(style.has_dash(r["text"]))
        self.assertEqual(r["dropped"], ["unsafe_opinion", "unsupported_action"])
        self.assertNotIn(style.OPINION_LABEL, r["text"])

    def test_tamat_masa_dan_model_down(self):
        h = FakeHaiku([ModelTimeout("lambat")])
        with self.assertRaises(ModelTimeout) as c:
            B.generate(h, Q, DATA)
        self.assertEqual(c.exception.usage, (estimate_input_tokens(h.calls[0]["system"], h.calls[0]["user"]), 0))
        self.assertEqual(len(h.calls), 1 + L.API_RETRY_COUNT)
        with self.assertRaises(ModelUnavailable):
            B.generate(FakeHaiku([ModelUnavailable("x")]), Q, DATA)

    def test_cadangan_soalan_dinormalisasi_dan_ditapis(self):
        m = balas([{"text": "Sekitar {f1}.", "figures": ["f1"]}], sq=["apa risiko utama kedai makan", "Cuaca esok di Klang", "Berapa untung RM5,000?", "Apa risiko?"])
        self.assertEqual(B.generate(FakeHaiku([m]), Q, DATA)["suggested_questions"], ["Apa risiko utama kedai makan?"])

    def test_json_dalam_pagar_kod_diterima(self):
        m = balas([{"text": "Sekitar {f1}.", "figures": ["f1"]}])
        self.assertIn("\u2022", B.generate(FakeHaiku(["```json\n" + json.dumps(m) + "\n```"]), Q, DATA)["text"])


class TestLaporan(unittest.TestCase):
    def test_sembilan_bahagian_tajuk_dari_kod_dan_bahagian_kosong_tiada_data(self):
        m = balas([{"text": "Ringkasan modal {f1}.", "figures": ["f1"], "section": 1},
                   {"text": "Kajian meja sahaja.", "figures": [], "section": 2},
                   {"text": "Langkah pertama ialah tinjau pesaing.", "figures": [], "section": 8}])
        t = B.generate(FakeHaiku([m]), "laporan", DATA, report=True)["text"]
        for no, tajuk in enumerate(style.REPORT_SECTIONS, 1):
            self.assertIn("\n%d. %s" % (no, tajuk), "\n" + t)
        posisi = [t.index("%d. %s" % (no, tajuk)) for no, tajuk in enumerate(style.REPORT_SECTIONS, 1)]
        self.assertEqual(posisi, sorted(posisi))
        self.assertEqual(t.count(B.NO_SECTION_DATA), 6)  # bahagian 3, 4, 5, 6, 7 dan 9 tiada butir
        self.assertLess(t.index("Ringkasan modal"), t.index("2. Metodologi"))

    def test_butir_tanpa_nombor_bahagian_dibuang_dalam_laporan(self):
        m = balas([{"text": "Ada bahagian.", "figures": [], "section": 1}, {"text": "Tiada bahagian.", "figures": []},
                   {"text": "Bahagian salah.", "figures": [], "section": 12}, {"text": "Bahagian benar bukan nombor.", "figures": [], "section": "1"}])
        r = B.generate(FakeHaiku([m]), "laporan", DATA, report=True)
        self.assertEqual(r["dropped"], ["no_section"] * 3)
        self.assertNotIn("Tiada bahagian", r["text"])

    def test_blok_unjuran_dalam_bahagian_6_laporan_dan_selepas_butir_bukan_laporan(self):
        blok = "Hasil ialah unjuran berdasarkan andaian (tiga senario):\n\u2022 Senario Sederhana"
        m = balas([{"text": "Ringkasan sahaja.", "figures": [], "section": 1}])
        lap = B.generate(FakeHaiku([m]), "laporan", DATA, report=True, projection_text=blok)["text"]
        self.assertLess(lap.index("6. Kos harga dan unjuran pendapatan"), lap.index(blok))
        self.assertLess(lap.index(blok), lap.index("7. Risiko dan modal"))
        biasa = B.generate(FakeHaiku([m]), Q, DATA, projection_text=blok)["text"]
        self.assertGreater(biasa.index(blok), biasa.index("Ringkasan sahaja"))
        self.assertNotIn("1. Ringkasan", biasa)  # bukan laporan: tiada tajuk bahagian


class TestCarta(unittest.TestCase):
    def setUp(self):
        self.figs = {
            "f1": {"id": "f1", "value": "RM8,210", "source": "DOSM", "data_year_month": "2024-12"},
            "f2": {"id": "f2", "value": "RM6,000", "source": "DOSM", "data_year_month": "2024-12"},
            "f3": {"id": "f3", "value": "60.0%", "source": "KB", "data_year_month": None},
            "f4": {"id": "f4", "value": "RM2,000 hingga 5,000", "source": "KB", "data_year_month": None},
            "f5": {"id": "f5", "value": "1.5 juta", "source": "DOSM", "data_year_month": "2024"},
            "f6": {"id": "f6", "value": "RM5.00", "source": "KB", "data_year_month": None},
        }

    def test_nilai_dari_kod_bukan_model(self):
        ch, drop = B.resolve_charts([{"title": "Pendapatan vs perbelanjaan", "type": "bar", "items": [
            {"label": "Pendapatan", "figure": "f1"}, {"label": "Perbelanjaan", "figure": "f2", "value": 999999}]}], self.figs)
        self.assertEqual(drop, [])
        self.assertEqual([(i["label"], i["value"], i["figure_id"]) for i in ch[0]["items"]], [("Pendapatan", 8210.0, "f1"), ("Perbelanjaan", 6000.0, "f2")])
        self.assertEqual((ch[0]["unit"], ch[0]["type"], ch[0]["title"]), ("RM", "bar", "Pendapatan vs perbelanjaan"))
        self.assertEqual((ch[0]["sources"], ch[0]["data_as_of"]), (["DOSM"], ["data setakat Disember 2024"]))

    def test_item_tidak_boleh_dihuraikan_dibuang_dan_kurang_dua_item_carta_dibuang(self):
        ch, drop = B.resolve_charts([{"title": "T", "items": [{"label": "A", "figure": "f1"}, {"label": "Julat", "figure": "f4"},
                                                              {"label": "Tiada", "figure": "f99"}, {"label": "B", "figure": "f2"}]}], self.figs)
        self.assertEqual([i["figure_id"] for i in ch[0]["items"]], ["f1", "f2"])
        self.assertEqual(drop, ["chart_item", "chart_item"])
        ch, drop = B.resolve_charts([{"title": "T", "items": [{"label": "A", "figure": "f1"}, {"label": "Julat", "figure": "f4"}]}], self.figs)
        self.assertEqual(ch, [])
        self.assertEqual(drop, ["chart_item", "chart"])

    def test_unit_bercampur_item_kemudian_dibuang(self):
        ch, drop = B.resolve_charts([{"title": "T", "items": [{"label": "A", "figure": "f1"}, {"label": "Peratus", "figure": "f3"}, {"label": "B", "figure": "f2"}]}], self.figs)
        self.assertEqual([i["figure_id"] for i in ch[0]["items"]], ["f1", "f2"])
        self.assertEqual(drop, ["chart_item"])

    def test_bentuk_rosak_dan_label_berangka_dibuang(self):
        ch, drop = B.resolve_charts(["bukan carta", {"title": "T"}, {"title": "T", "items": "x"},
                                     {"title": "T", "items": [{"label": "Untung RM500", "figure": "f1"}, {"label": "{f1}", "figure": "f2"}]}], self.figs)
        self.assertEqual(ch, [])
        self.assertEqual(drop.count("chart"), 4)

    def test_tajuk_berangka_dikosongkan_jenis_tidak_sah_jadi_bar_dan_had_empat_carta(self):
        satu = {"title": "Untung 30%", "type": "radar", "items": [{"label": "A", "figure": "f1"}, {"label": "B", "figure": "f2"}]}
        ch, drop = B.resolve_charts([satu] * 6, self.figs)
        self.assertEqual((len(ch), drop, ch[0]["title"], ch[0]["type"]), (4, ["chart", "chart"], "", "bar"))

    def test_skala_juta_dan_dash_label(self):
        self.assertEqual(B.parse_figure_value("1.5 juta"), (1500000.0, ""))
        self.assertEqual(B.parse_figure_value("60.0%"), (60.0, "%"))
        self.assertEqual(B.parse_figure_value("450 unit sebulan"), (450.0, ""))
        self.assertIsNone(B.parse_figure_value("RM2,000 hingga 5,000"))
        self.assertIsNone(B.parse_figure_value("tiada data"))
        ch, _ = B.resolve_charts([{"title": "T", "items": [{"label": "A \u2014 satu", "figure": "f1"}, {"label": "B", "figure": "f2"}]}], self.figs)
        self.assertFalse(style.has_dash(ch[0]["items"][0]["label"]))

    def test_carta_melalui_generate_dengan_data_sebenar(self):
        d = D.fetch("berapa modal buka kedai makan", RECORDS)
        d = dict(d, figures=d["figures"] + [{"id": "f90", "value": "RM8,000", "source": "S", "source_url": None, "data_year_month": "2025-01",
                                             "status": "sourced", "status_label": "Bersumber", "record_id": "r", "version": "v", "context": "c"},
                                            {"id": "f91", "value": "RM3,000", "source": "S", "source_url": None, "data_year_month": "2025-01",
                                             "status": "sourced", "status_label": "Bersumber", "record_id": "r", "version": "v", "context": "c"}])
        m = balas([{"text": "Perbandingan {f90} dan {f91}.", "figures": ["f90", "f91"]}],
                  charts=[{"title": "Modal", "type": "pie", "items": [{"label": "Satu", "figure": "f90"}, {"label": "Dua", "figure": "f91"}]}])
        r = B.generate(FakeHaiku([m]), Q, d)
        self.assertEqual([i["value"] for i in r["charts"][0]["items"]], [8000.0, 3000.0])
        json.dumps(r["charts"])  # sedia untuk Chart.js: boleh disirikan JSON


if __name__ == "__main__":
    unittest.main()
