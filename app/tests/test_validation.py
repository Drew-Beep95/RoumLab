import json, unittest
from decimal import Decimal
from app import disclaimer, projection as P, style, validation as V
from app import limits as L
from app.error_handler import BadModelOutput, ModelTimeout, estimate_input_tokens
from app.tests.fakes import FakeHaiku

BASE = {"unit_price": 5, "unit_cost": 2, "units_sold": 450, "monthly_fixed_cost": 300, "startup_capital": 1000}


def fig(value="RM2,000 hingga 5,000", **kw):
    f = {"id": "f1", "value": value, "source": "KB Marketing Tools", "source_url": None, "data_year_month": "2025-09", "status": "estimate",
         "status_label": "Anggaran", "record_id": "kb-fnb-13", "version": "v"}
    f.update(kw)
    return f


def baris(f, ayat="Modal sekitar"):
    return "• %s %s (%s, sumber %s, data setakat September 2025)." % (ayat, f["value"], f["status_label"], f["source"])


class TestCheckAngka(unittest.TestCase):
    def test_angka_lengkap_lulus_tanpa_bendera(self):
        f = fig()
        r = V.check(baris(f), [f])
        self.assertEqual((r.flags, r.removed), ([], []))
        self.assertIn(f["value"], r.text)

    def test_tanpa_sumber_baris_dibuang(self):
        for sumber in ("", None, "tiada data"):
            f = fig(source=sumber)
            r = V.check(baris(f) + "\n• Ayat lain.", [f])
            self.assertIn("figure_no_source", r.flags)
            self.assertEqual(r.text, "• Ayat lain.")

    def test_baris_dibuang_ikut_sempadan_angka(self):
        f = fig("22%", source="")
        r = V.check("• Margin 22% (x).\n• Margin 122% (y).\n• Margin 22.5% (z).\n• Margin 1,22% (w).", [f])
        self.assertEqual(r.text, "• Margin 122% (y).\n• Margin 22.5% (z).\n• Margin 1,22% (w).")

    def test_status_tidak_sah_baris_dibuang(self):
        f = fig(status="pasti")
        r = V.check(baris(f) + "\n• Ayat lain.", [f])
        self.assertIn("figure_bad_status", r.flags)
        self.assertNotIn(f["value"], r.text)

    def test_tarikh_tiada_mesti_berlabel(self):
        f = fig(data_year_month=None)
        ada = "• Modal %s (Anggaran, sumber KB Marketing Tools, data setakat: tarikh data tiada)." % f["value"]
        self.assertEqual(V.check(ada, [f]).flags, [])
        tiada = "• Modal %s (Anggaran, sumber KB Marketing Tools)." % f["value"]
        self.assertEqual(V.check(tiada, [f]).flags, ["figure_no_date_label"])

    def test_nilai_pengguna_mesti_berlabel(self):
        f = fig("RM5.00", status="user_entered", status_label="Dimasukkan pengguna", source="Pengguna", data_year_month=None)
        baik = "• Harga RM5.00 (Dimasukkan pengguna, sumber Pengguna, data setakat: tarikh data tiada)."
        self.assertEqual(V.check(baik, [f]).flags, [])
        buruk = "• Harga RM5.00 sekarang.\n• Ayat lain."
        r = V.check(buruk, [f])
        self.assertIn("user_value_unlabeled", r.flags)
        self.assertEqual(r.text, "• Ayat lain.")

    def test_kod_tidak_mengubah_angka(self):
        f = fig()
        teks = baris(f) + "\n• Margin 150% ditaip."  # angka lain dibiarkan: pintu bukti ialah kerja modul jawapan
        self.assertIn("150%", V.check(teks, [f]).text)


class TestSalinan(unittest.TestCase):
    REF = ("Pengusaha kecil biasanya memulakan gerai pasar malam dengan peralatan asas bahan mentah dan deposit gerai sebelum "
           "membuka perniagaan tetap")

    def test_penguji_ngram_12_perkataan(self):
        self.assertTrue(V.shares_verbatim("Pengusaha kecil biasanya memulakan gerai pasar malam dengan peralatan asas bahan mentah dan deposit", [self.REF]))
        sebelas = "Pengusaha kecil biasanya memulakan gerai pasar malam dengan peralatan asas bahan"
        self.assertFalse(V.shares_verbatim(sebelas, [self.REF]))  # 11 perkataan sahaja dibenarkan
        self.assertFalse(V.shares_verbatim("Ayat lain sepenuhnya tentang perkara berbeza yang tidak berkaitan langsung dengan rujukan itu", [self.REF]))
        self.assertTrue(V.shares_verbatim("PENGUSAHA, kecil biasanya; memulakan gerai pasar malam dengan peralatan asas bahan mentah dan deposit", [self.REF]))

    def test_tepat_12_perkataan_dikesan(self):
        dua_belas = " ".join(self.REF.split()[:12])
        self.assertEqual(len(dua_belas.split()), 12)
        self.assertTrue(V.shares_verbatim(dua_belas, [self.REF]))
        self.assertFalse(V.shares_verbatim(" ".join(self.REF.split()[:11]), [self.REF]))

    def test_ayat_disalin_dibuang_ayat_lain_kekal(self):
        salin = "Pengusaha kecil biasanya memulakan gerai pasar malam dengan peralatan asas bahan mentah dan deposit gerai."
        teks = "• %s Ayat ini dalam kata sendiri. (Anggaran, sumber S, data setakat September 2025)\n• Butir lain yang selamat." % salin
        r = V.check(teks, [], [self.REF])
        self.assertEqual(r.flags, ["verbatim"])
        self.assertIn("Butir lain yang selamat.", r.text)
        self.assertNotIn("Pengusaha kecil biasanya", r.text)

    def test_baris_yang_tinggal_petikan_sahaja_dibuang(self):
        salin = "Pengusaha kecil biasanya memulakan gerai pasar malam dengan peralatan asas bahan mentah dan deposit gerai."
        r = V.check("• %s (Anggaran, sumber S, data setakat September 2025)\n• Lain." % salin, [], [self.REF])
        self.assertEqual(r.text, "• Lain.")

    def test_rujukan_daripada_data_rekod_dan_baris(self):
        data = {"records": [{"text": "satu dua", "meaning": "tiga", "sme_implication": "tiada data"}],
                "data_rows": [{"item": "Sewa kedai bulanan", "nota": ""}]}
        self.assertEqual(V.reference_texts(data), ["satu dua", "tiga", "Sewa kedai bulanan"])


class TestUnjuran(unittest.TestCase):
    def setUp(self):
        self.r = P.compute(BASE)
        self.blok = P.render_text(self.r)
        self.teks = "• Ringkasan dalam kata sendiri.\n\n" + self.blok

    def test_unjuran_konsisten_lulus_dan_blok_dilindungi(self):
        r = V.check(self.teks, [], [], self.r, self.blok)
        self.assertEqual((r.flags, r.removed), ([], []))
        self.assertIn(self.blok, r.text)

    def test_blok_dilindungi_daripada_semakan_label_dan_salinan(self):
        f = fig("RM300.00", status="user_entered", status_label="Dimasukkan pengguna", source="Pengguna", data_year_month=None)
        r = V.check(self.teks, [f], [self.blok], self.r, self.blok)  # nilai pengguna ada dalam blok tanpa petikan: tidak dibuang
        self.assertIn(self.blok, r.text)

    def test_aritmetik_tidak_sepadan_blok_dibuang_angka_tidak_dibetulkan(self):
        self.r["scenarios"][1]["net_profit"] += Decimal(5)
        r = V.check(self.teks, [], [], self.r, self.blok)
        self.assertIn("projection_arithmetic", r.flags)
        self.assertIn("projection_payback_mismatch", r.flags)
        self.assertEqual(r.removed, ["projection"])
        self.assertNotIn("RM1,050.00", r.text)
        self.assertIn("Ringkasan dalam kata sendiri.", r.text)

    def test_margin_melebihi_100_ditanda(self):
        self.r["scenarios"][1]["gross_margin"] = Decimal(120)
        r = V.check(self.teks, [], [], self.r, self.blok)
        self.assertIn("margin_over_100", r.flags)
        self.assertIn("projection", r.removed)

    def test_unjuran_dalam_teks_mesti_sepadan_compute(self):
        berubah = self.r["scenarios"][0]["display"]
        berubah["revenue"] = "RM9,999.00"  # paparan tidak sama dengan compute() semula
        r = V.check(self.teks, [], [], self.r, self.blok)
        self.assertIn("projection_mismatch", r.flags)

    def test_blok_hilang_daripada_teks_ditanda(self):
        r = V.check("• Ringkasan sahaja.", [], [], self.r, self.blok)
        self.assertEqual(r.flags, ["projection_missing_in_text"])

    def test_pulang_modal_tidak_sepadan_ditanda(self):
        self.r["scenarios"][1]["payback_months"] = Decimal("2.5")
        self.assertIn("projection_payback_mismatch", V.check(self.teks, [], [], self.r, self.blok).flags)


class TestDakwaan(unittest.TestCase):
    TEKS = ("• Modal kedai makan sekitar RM2,000 hingga 5,000.\n• Pasaran kafe di Klang tumbuh pesat setiap tahun kerana pelancong asing.\n"
            "• Lesen premis diperlukan sebelum membuka kedai.")

    def test_dakwaan_tanpa_sokongan_dibuang(self):
        h = FakeHaiku([{"unsupported_claims": ["Pasaran kafe di Klang tumbuh pesat setiap tahun kerana pelancong"]}], tokens=(50, 20))
        cc = V.claims_check(h, self.TEKS, "DATA", "tiada")
        self.assertEqual((cc["claims"], cc["usage"]), (["Pasaran kafe di Klang tumbuh pesat setiap tahun kerana pelancong"], (50, 20)))
        r = V.apply_claims(self.TEKS, cc["claims"])
        self.assertNotIn("pelancong", r.text)
        self.assertIn("Modal kedai makan", r.text)
        self.assertIn("Lesen premis", r.text)
        self.assertEqual((r.removed, r.flags), (["claim"], []))
        self.assertEqual(h.calls[0]["system"], style.CLAIMS_PROMPT)
        self.assertEqual((h.calls[0]["max_tokens"], h.calls[0]["timeout"]), (L.MAX_TOKENS_CLAIMS, L.API_CALL_TIMEOUT_SECONDS))
        self.assertIn("<laporan>", h.calls[0]["user"])
        self.assertIn("DATA:\nDATA", h.calls[0]["user"])

    def test_dakwaan_tidak_dapat_dipadankan_ditanda_dengan_nota_kod(self):
        r = V.apply_claims(self.TEKS, ["dakwaan yang langsung tidak wujud dalam teks laporan"])
        self.assertEqual(r.flags, ["claim_unmatched"])
        self.assertTrue(r.text.endswith(V.CLAIMS_NOTE))
        self.assertIn("Pasaran kafe", r.text)  # tiada apa dibuang tanpa padanan

    def test_tiada_dakwaan_teks_tidak_berubah(self):
        r = V.apply_claims(self.TEKS, [])
        self.assertEqual((r.text, r.flags, r.removed), (self.TEKS, [], []))

    def test_blok_unjuran_tidak_dibuang_oleh_dakwaan(self):
        blok = P.render_text(P.compute(BASE))
        r = V.apply_claims("• Ringkas.\n\n" + blok, ["Senario Sederhana jualan 450 unit sebulan hasil RM2,250.00 untung kasar"], blok)
        self.assertIn(blok, r.text)

    def test_output_dakwaan_disahkan_kod(self):
        for buruk in ("bukan json", "[]", json.dumps({"x": []}), json.dumps({"unsupported_claims": "a"}), json.dumps({"unsupported_claims": [1]})):
            with self.assertRaises(BadModelOutput, msg=buruk) as c:
                V.claims_check(FakeHaiku([buruk], tokens=(9, 4)), self.TEKS, "D")
            self.assertEqual(c.exception.usage, (9, 4))

    def test_tamat_masa_semakan_membawa_anggaran_token(self):
        h = FakeHaiku([ModelTimeout("lambat")])
        with self.assertRaises(ModelTimeout) as c:
            V.claims_check(h, self.TEKS, "D")
        self.assertEqual(c.exception.usage, (estimate_input_tokens(h.calls[0]["system"], h.calls[0]["user"]), 0))


class TestDisclaimer(unittest.TestCase):
    def test_laporan_membawa_disclaimer_dan_unjuran_bila_ada(self):
        t, f = disclaimer.inject("Isi laporan.", True, False)
        self.assertTrue(t.endswith(disclaimer.DISCLAIMER))
        self.assertEqual(f, disclaimer.DISCLAIMER)
        blok = P.render_text(P.compute(BASE))
        t, f = disclaimer.inject("Isi.\n\n" + blok, True, True)
        self.assertTrue(t.endswith(disclaimer.DISCLAIMER))
        self.assertEqual(t.count(P.DISCLAIMER), 1)  # sudah ada dalam blok: tidak diulang
        self.assertEqual(f, disclaimer.DISCLAIMER + " " + P.DISCLAIMER)
        t, _ = disclaimer.inject("Isi laporan tanpa blok.", True, True)
        self.assertIn(P.DISCLAIMER, t)

    def test_bukan_laporan_teks_tidak_diubah(self):
        self.assertEqual(disclaimer.inject("Isi.", False, False), ("Isi.", disclaimer.DISCLAIMER))

    def test_tiada_dash(self):
        self.assertFalse(style.has_dash(disclaimer.DISCLAIMER + P.DISCLAIMER + V.CLAIMS_NOTE + V.CLAIMS_UNCHECKED_NOTE))


if __name__ == "__main__":
    unittest.main()
