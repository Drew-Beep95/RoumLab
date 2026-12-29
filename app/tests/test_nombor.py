"""Ujian pengecam nombor am dan kad identiti nombor (app/kamus/nombor.py), serta pemakaiannya dalam pintu angka, ekstraksi unjuran,
nilai carta dan semakan sumber. Ujian sedia ada (test_evidence, test_golden dan lain-lain) kekal sebagai bukti tiada corak lama dilemahkan."""
import unittest
from decimal import Decimal
from app import analysis_b, answer_a, evidence, projection, validation
from app.kamus import nombor as N
from app.tests.fakes import FakeHaiku


def pintu(t):
    return [k.teks for k in N.kenal(t, "pintu")]


def semua(t):
    return N.kenal(t, "semua")


class TestPintuCorakKewanganJelas(unittest.TestCase):
    def test_mata_wang_dolar_dan_s_dolar(self):
        for teks in ("$5", "S$3", "US$2 juta", "$1,200.50", "S$3k", "$ 5"):
            self.assertEqual(pintu("Kos %s sebulan." % teks), [teks], teks)

    def test_lima_k_berjarak_dan_perpuluhan_k_m(self):
        for teks in ("5 k", "1.5m", "2.5k", "1,5m", "10 K", "1.5M"):
            self.assertEqual(pintu("Anggaran %s sahaja." % teks), [teks], teks)

    def test_k_dan_m_melekat_tanpa_wang_dibiarkan_kerana_boleh_bermaksud_lain(self):
        for teks in ("Bahagian 5k sahaja", "Jarak 5m dari kedai", "Lot 12m", "Versi 1,5 sahaja"):
            self.assertEqual(pintu(teks), [], teks)
        self.assertEqual([k.nilai for k in semua("Bahagian 5k")], [Decimal(5000)])  # ada dalam mod semua, jenis tidak diteka
        self.assertIsNone(semua("Bahagian 5k")[0].jenis)

    def test_k_m_dengan_awalan_wang_ditangkap(self):
        self.assertEqual(pintu("RM5k dan RM2m dan $3M"), ["RM5k", "RM2m", "$3M"])

    def test_angka_dieja_dengan_skala_atau_unit(self):
        kes = {"empat ratus ribu": 400000, "empat ratus ribu ringgit": 400000, "dua puluh lima peratus": 25, "seribu": 1000,
               "sejuta": 1000000, "tiga ribu dua ratus ringgit": 3200, "setengah juta": 500000, "lima belas ribu": 15000,
               "four hundred thousand": 400000, "two million": 2000000, "twenty five percent": 25,
               "five million three hundred thousand": 5300000, "one hundred and five dollars": 105, "Twenty-five percent": 25}
        for teks, nilai in kes.items():
            k = N.kenal("Sekitar %s sebulan." % teks, "pintu")
            self.assertEqual([x.teks for x in k], [teks], teks)
            self.assertEqual(k[0].nilai, Decimal(nilai), teks)

    def test_skala_sahaja_dengan_unit_wang_kekal_ditangkap(self):
        # Bentuk ini ada dalam teks KB sebenar ("bernilai bilion ringgit") dan sentiasa ditangkap pintu sedia ada.
        self.assertEqual(pintu("Pasaran bernilai bilion ringgit (anggaran)"), ["bilion ringgit"])
        self.assertEqual(pintu("juta peratus"), ["juta peratus"])
        self.assertEqual(pintu("Ada juta orang"), [])

    def test_semua_tangkapan_dalam_teks_kb_sebenar_ialah_kad_bernilai(self):
        from app import kb, kbdata
        teks = []
        for r in kb.load(as_of="2026-10-01"):
            for k in ("text", "meaning", "sme_implication"):
                teks += str(r.get(k) or "").splitlines()
        for baris in kbdata.load_rows():
            teks += [baris.get("item", ""), baris.get("nota", "")]
        ditangkap = [t for t in teks if evidence.find_numbers(t)]
        self.assertGreater(len(ditangkap), 100)
        for t in ditangkap:  # setiap tangkapan ialah corak kewangan jelas yang ada petunjuk (awalan, unit atau skala)
            for k in N.kenal(t, "pintu"):
                self.assertTrue(k.tangkap_pintu)
                self.assertIsNotNone(k.nilai, k.teks)

    def test_bilangan_tanpa_skala_dibiarkan(self):
        for teks in ("Ada 40 pesaing di sini", "Terdapat 3 industri", "Tiga ratus orang", "twenty five kedai", "five hundred orang",
                     "Seratus orang dan lima kedai", "Ada ribuan pelanggan dan jutawan", "ribu-ribu"):
            self.assertEqual(pintu(teks), [], teks)

    def test_tahun_tarikh_dan_tempoh_dibiarkan(self):
        for teks in ("Pada tahun 2025", "Data 2026-10 dan 2026-10-22", "Pada 22 Oktober 2026", "Buka 9.00 pagi hingga 5.00 petang",
                     "Waktu 10:00-12:00", "Kelas 3 hingga 5 tahun", "selama 26 hari", "Mulai 22/10/2026", "October 2026"):
            self.assertEqual(pintu(teks), [], teks)

    def test_sifat_ketat_lima_juta_pengguna_kekal(self):
        self.assertEqual(pintu("Ada 5 juta pengguna aktif"), ["5 juta"])
        self.assertEqual(pintu("Ada 3 million users"), ["3 million"])

    def test_pintu_sama_dengan_find_numbers(self):
        t = "RM2,000 hingga 5,000, USD 61 bilion, 13.05% dan RM30,000+ serta $5"
        self.assertEqual(evidence.find_numbers(t), pintu(t))
        self.assertEqual(pintu(t), ["RM2,000 hingga 5,000", "USD 61 bilion", "13.05%", "RM30,000+", "$5"])


class TestKadIdentiti(unittest.TestCase):
    def test_nilai_selepas_skala_dan_julat(self):
        k = semua("RM2,000 hingga 5,000")[0]
        self.assertEqual((k.nilai, k.nilai_hingga, k.jenis), (Decimal(2000), Decimal(5000), "wang"))
        self.assertEqual(semua("1,5 juta")[0].nilai, Decimal("1500000.0"))
        self.assertEqual(semua("13,5%")[0].nilai, Decimal("13.5"))
        self.assertEqual(semua("1,200")[0].nilai, Decimal(1200))
        self.assertEqual(semua("12,50 ringgit")[0].nilai, Decimal("12.50"))

    def test_jenis_hanya_bila_ada_petunjuk_jelas(self):
        kes = [("RM5", "wang"), ("50 sen", "wang"), ("10 peratus", "peratus"), ("13.5%", "peratus"), ("450 unit", "bilangan"),
               ("40 pesaing", "bilangan"), ("3 bulan", "tempoh"), ("26 hari", "tempoh"), ("tahun 2025", "tahun"),
               ("2026-10", "tarikh"), ("22 Oktober 2026", "tarikh"), ("10:30", "tarikh"), ("harga 5", None), ("jual 2025", None),
               ("5k", None)]
        for teks, jenis in kes:
            self.assertEqual(semua(teks)[0].jenis, jenis, teks)

    def test_tahun_tanpa_petunjuk_tidak_diteka(self):
        # "2025" boleh jadi tahun atau bilangan unit; tanpa kata "tahun" kod tidak memilih.
        self.assertIsNone(semua("jual 2025")[0].jenis)

    def test_kad_dari_teks_bebas_tiada_asal_dan_bukan_fakta(self):
        for k in semua("Modal RM5,000 dan 40 pesaing"):
            self.assertEqual((k.dari, k.status, k.tentang), ("tidak_diketahui", None, None))
            self.assertTrue(k.asal_tidak_diketahui)
            self.assertFalse(k.boleh_fakta)
        self.assertEqual([k.dari for k in evidence.nombor_tanpa_asal("Untung RM100")], ["tidak_diketahui"])

    def test_tandai_mengesahkan_nilai_medan(self):
        k = semua("RM5")[0].tandai(tentang="unit_price", dari="dimasukkan_pengguna", status="user_entered")
        self.assertTrue(k.boleh_fakta)
        for buruk in ({"tentang": "harga"}, {"dari": "agak"}, {"status": "pasti"}, {"jenis": "lain"}):
            with self.assertRaises(ValueError, msg=buruk):
                semua("RM5")[0].tandai(**buruk)

    def test_status_sepadan_dengan_label_sedia_ada(self):
        self.assertEqual(set(N.STATUS), set(evidence.STATUS_CODES))

    def test_kad_figure_asal_ikut_status_dan_sumber(self):
        rekod = evidence.make_figure("RM8,210", "KB", "2025-01", "sourced", "kb-x", "v1")
        k = evidence.figure_card(rekod)
        self.assertEqual((k.nilai, k.jenis, k.dari, k.status), (Decimal(8210), "wang", "rekod_kb", "sourced"))
        self.assertTrue(k.boleh_fakta)
        kira = evidence.make_figure("RM100", "Kod", None, "estimate", "calc-x", "v1")
        kira["calc"] = True
        self.assertEqual(evidence.figure_card(kira).dari, "dikira_kod")
        pengguna = evidence.make_figure("RM5", "Pengguna", None, "user_entered", "calc-x", "v1")
        pengguna["tentang"] = "unit_price"
        kp = evidence.figure_card(pengguna)
        self.assertEqual((kp.dari, kp.tentang), ("dimasukkan_pengguna", "unit_price"))
        tanpa = dict(rekod, source="tiada data")
        self.assertEqual(evidence.figure_card(tanpa).dari, "tidak_diketahui")
        self.assertFalse(evidence.figure_card(dict(rekod, status="bagus")).boleh_fakta)

    def test_angka_unjuran_membawa_tentang_nama_medan(self):
        hasil = projection.compute({"unit_price": 5, "unit_cost": 2, "units_sold": 100, "monthly_fixed_cost": 50, "startup_capital": 1000})
        tentang = {f["context"]: f.get("tentang") for f in projection.figures(hasil)}
        self.assertEqual(tentang["Harga jual seunit"], "unit_price")
        self.assertEqual(tentang["Modal permulaan"], "startup_capital")
        self.assertIsNone(tentang["Titik pulang sebulan"])  # hasil pengiraan tiada medan input
        for f in projection.figures(hasil):
            self.assertTrue(evidence.figure_card(f).boleh_fakta)

    def test_sempadan_mod_tidak_dikenali(self):
        with self.assertRaises(ValueError):
            N.kenal("5", "lain")
        self.assertEqual(N.kenal(None), [])


class TestNilaiTunggalCarta(unittest.TestCase):
    def test_sama_dengan_perangai_lama(self):
        self.assertEqual(analysis_b.parse_figure_value("1.5 juta"), (1500000.0, ""))
        self.assertEqual(analysis_b.parse_figure_value("60.0%"), (60.0, "%"))
        self.assertEqual(analysis_b.parse_figure_value("RM8,210"), (8210.0, "RM"))
        self.assertEqual(analysis_b.parse_figure_value("450 unit sebulan"), (450.0, ""))
        for tidak in ("RM2,000 hingga 5,000", "tiada data", "RM30,000+", "", None, "Anggaran RM5 atau RM6", "2026-10"):
            self.assertIsNone(analysis_b.parse_figure_value(tidak), tidak)

    def test_skala_dan_dieja_diterima_melalui_kamus(self):
        self.assertEqual(analysis_b.parse_figure_value("USD 61 bilion"), (61e9, "RM"))
        self.assertEqual(analysis_b.parse_figure_value("empat ratus ringgit"), (400.0, "RM"))


class TestEkstraksiUnjuran(unittest.TestCase):
    def ekstrak(self, soalan, raw):
        return projection.extract_inputs(FakeHaiku([raw]), soalan)

    def test_nombor_dieja_diterima(self):
        r = self.ekstrak("Unjuran harga RM5 kos RM2 jual empat ratus unit sebulan", {"unit_price": 5, "unit_cost": 2, "units_sold": 400})
        self.assertEqual(r["inputs"]["units_sold"], Decimal(400))
        r = self.ekstrak("Projection price RM5 cost RM2 sell four hundred units", {"unit_price": 5, "unit_cost": 2, "units_sold": 400})
        self.assertEqual(r["inputs"]["units_sold"], Decimal(400))
        r = self.ekstrak("Modal dua puluh ribu ringgit", {"startup_capital": 20000})
        self.assertEqual(r["inputs"]["startup_capital"], Decimal(20000))

    def test_kad_hasil_ekstraksi_ada_asal_status_dan_tentang(self):
        r = self.ekstrak("Unjuran harga RM5 kos RM2 jual 450 unit sebulan", {"unit_price": 5, "unit_cost": 2, "units_sold": 450})
        kad = r["kad"]
        self.assertEqual(set(kad), {"unit_price", "unit_cost", "units_sold"})
        for medan, k in kad.items():
            self.assertEqual((k.tentang, k.dari, k.status), (medan, "dimasukkan_pengguna", "user_entered"))
            self.assertTrue(k.boleh_fakta)
        self.assertEqual((kad["unit_price"].jenis, kad["units_sold"].jenis), ("wang", "bilangan"))

    def test_peranan_tidak_jelas_dibuang_dan_pengguna_ditanya_semula(self):
        # "2 bulan" ialah tempoh, bukan bilangan jualan; "10%" ialah peratus, bukan harga. Kod tidak meneka.
        r = self.ekstrak("Unjuran harga 10% kos RM2 jual 2 bulan", {"unit_price": 10, "unit_cost": 2, "units_sold": 2})
        self.assertEqual(set(r["inputs"]), {"unit_cost"})
        self.assertEqual(r["ask"], "Berapakah harga jual seunit dalam ringgit?")

    def test_tahun_dan_tarikh_bukan_bilangan_jualan(self):
        r = self.ekstrak("Unjuran harga RM5 kos RM2 pada tahun 2025", {"unit_price": 5, "unit_cost": 2, "units_sold": 2025})
        self.assertNotIn("units_sold", r["inputs"])
        self.assertEqual(r["ask"], "Berapakah bilangan unit yang anda jangka dapat jual?")

    def test_nombor_tanpa_jenis_jelas_diterima_sebagai_andaian_berlabel(self):
        r = self.ekstrak("Unjuran harga 5 kos 2 jual 20 sehari 26 hari", {"unit_price": 5, "unit_cost": 2, "units_sold": 20,
                                                                           "period": "day", "operating_days_per_month": 26})
        self.assertIsNone(r["ask"])
        self.assertEqual(r["kad"]["units_sold"].jenis, None)

    def test_skala_k_hanya_nilai_berskala_diterima(self):
        # "5k" bermaksud 5000, bukan 5; model yang memberi 5 ditolak.
        self.assertEqual(self.ekstrak("Modal 5k", {"startup_capital": 5})["inputs"], {})
        self.assertEqual(self.ekstrak("Modal 5k", {"startup_capital": 5000})["inputs"], {"startup_capital": Decimal(5000)})

    def test_semua_medan_nombor_ada_jenis(self):
        self.assertEqual(set(projection.FIELD_JENIS), set(projection.NUMERIC_FIELDS))


class TestPintuDalamJawapan(unittest.TestCase):
    DATA = {"figures": [{"id": "f1", "value": "RM30,000", "source": "KB", "data_year_month": "2025-01", "status_label": "Anggaran"}],
            "near_label": None, "gaps": [], "ask": None}

    def render(self, *teks):
        parsed = {"data": [{"text": t, "figures": ["f1"] if "{f1}" in t else []} for t in teks], "opinion": None, "action": None,
                  "suggested_questions": []}
        return answer_a.render(parsed, self.DATA)

    def test_corak_baharu_yang_ditaip_model_dibuang(self):
        for jahat in ("Modal sekitar $5 sahaja.", "Modal S$3 sahaja.", "Jualan 5 k sebulan.", "Pengguna 1.5m orang.",
                      "Modal empat ratus ribu sahaja.", "Pasaran two million ringgit."):
            teks, cited, dropped = self.render(jahat, "Modal permulaan sekitar {f1}.")
            self.assertEqual(dropped, ["unsupported_number"], jahat)
            self.assertIn("RM30,000", teks)

    def test_skala_sahaja_dengan_unit_wang_kekal_ditangkap(self):
        # Bentuk ini ada dalam teks KB sebenar ("bernilai bilion ringgit") dan sentiasa ditangkap pintu sedia ada.
        self.assertEqual(pintu("Pasaran bernilai bilion ringgit (anggaran)"), ["bilion ringgit"])
        self.assertEqual(pintu("juta peratus"), ["juta peratus"])
        self.assertEqual(pintu("Ada juta orang"), [])

    def test_semua_tangkapan_dalam_teks_kb_sebenar_ialah_kad_bernilai(self):
        from app import kb, kbdata
        teks = []
        for r in kb.load(as_of="2026-10-01"):
            for k in ("text", "meaning", "sme_implication"):
                teks += str(r.get(k) or "").splitlines()
        for baris in kbdata.load_rows():
            teks += [baris.get("item", ""), baris.get("nota", "")]
        ditangkap = [t for t in teks if evidence.find_numbers(t)]
        self.assertGreater(len(ditangkap), 100)
        for t in ditangkap:  # setiap tangkapan ialah corak kewangan jelas yang ada petunjuk (awalan, unit atau skala)
            for k in N.kenal(t, "pintu"):
                self.assertTrue(k.tangkap_pintu)
                self.assertIsNotNone(k.nilai, k.teks)

    def test_bilangan_tanpa_skala_dibiarkan(self):
        teks, cited, dropped = self.render("Ada 40 pesaing di kawasan ini.", "Modal permulaan sekitar {f1}.")
        self.assertEqual(dropped, [])
        self.assertIn("40 pesaing", teks)

    def test_penanda_dengan_skala_tambahan_masih_dibuang(self):
        teks, cited, dropped = self.render("Modal permulaan sekitar {f1} juta.", "Modal permulaan sekitar {f1}.")
        self.assertEqual(dropped, ["unsupported_number"])


class TestSemakanSumber(unittest.TestCase):
    def test_angka_tanpa_asal_dibuang_dengan_kad(self):
        baik = evidence.make_figure("RM30,000", "KB", "2025-01", "estimate", "kb-x", "v1")
        buruk = dict(baik, source="tiada data")
        res = validation.check("Modal RM30,000 (Anggaran).\nBaris lain.", [buruk])
        self.assertIn("figure_no_source", res.flags)
        self.assertNotIn("RM30,000", res.text)
        res2 = validation.check("Modal RM30,000 (Anggaran).\nBaris lain.", [dict(baik, status="bagus")])
        self.assertIn("figure_bad_status", res2.flags)


if __name__ == "__main__":
    unittest.main()
