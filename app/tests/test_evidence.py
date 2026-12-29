import datetime as dt, unittest
from app import evidence as E
from app.db import DB

RAW = {"id": "kb-fnb-13", "text": "- Gerai, RM2,000 hingga 5,000", "meaning": "m", "sme_implication": "i", "status": "estimate",
       "data_year_month": "2025-01", "source": "KB", "source_url": None}
ROW = {"item": "Sewa", "jenis_kos": "kos operasi", "peringkat": "industri", "industri": "fnb", "kategori": "", "menu": "",
       "nilai_min": "1", "nilai_max": "2", "unit": "RM", "tempoh_data": "2025", "sumber_url": "https://contoh.gov.my/a",
       "tarikh_sumber": "2025-01-01", "jenis_sumber": "Rasmi", "status": "Bersumber", "nota": ""}
HARI = dt.datetime(2026, 10, 22, 4, 0, 0)  # 12:00 waktu Malaysia


class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.db = DB()

    def tearDown(self):
        self.db.close()

    def test_versi_rekod_berubah_bila_kandungan_berubah(self):
        rid, v1 = E.record_ref(RAW)
        self.assertEqual(rid, "kb-fnb-13")
        self.assertEqual(E.record_ref(dict(RAW))[1], v1)
        self.assertEqual(len(v1), 12)
        for medan, nilai in (("text", "- Gerai, RM2,000 hingga 6,000"), ("status", "stale"), ("data_year_month", "2026-01")):
            self.assertNotEqual(E.record_ref(dict(RAW, **{medan: nilai}))[1], v1, medan)

    def test_id_baris_sama_dengan_pemuat_dan_versi_ikut_kandungan(self):
        from kb_loader import tables
        rid, v1 = E.row_ref(ROW)
        self.assertEqual(rid, "row-" + tables.row_id(ROW))
        self.assertEqual(E.row_ref(dict(ROW, nilai_max="3"))[0], rid)  # kunci baris sama
        self.assertNotEqual(E.row_ref(dict(ROW, nilai_max="3"))[1], v1)  # kandungan berbeza

    def test_angka_wajib_ada_record_id_versi_dan_status_sah(self):
        f = E.make_figure("RM1", "KB", "2025-01", "sourced", "kb-x", "abc")
        self.assertEqual((f["status_label"], f["record_id"], f["version"]), ("Bersumber", "kb-x", "abc"))
        for args in (("RM1", "KB", None, "sourced", "", "abc"), ("RM1", "KB", None, "sourced", "kb-x", ""),
                     ("", "KB", None, "sourced", "kb-x", "abc"), ("RM1", "KB", None, "bagus", "kb-x", "abc")):
            with self.assertRaises(ValueError, msg=args):
                E.make_figure(*args)

    def test_bentuk_awam_tanpa_medan_dalaman(self):
        f = E.make_figure("RM1", "KB", None, "estimate", "kb-x", "abc")
        f["context"], f["id"] = "baris", "f1"
        self.assertEqual(set(E.public_figure(f)), {"value", "source", "source_url", "data_year_month", "status", "status_label", "record_id", "version"})

    def test_kesan_angka_rm_usd_dan_peratus(self):
        t = "RM2,000 hingga 5,000, USD 61 bilion, 13.05% dan RM30,000+ tetapi bukan 3 butir atau tahun 2025"
        self.assertEqual(E.find_numbers(t), ["RM2,000 hingga 5,000", "USD 61 bilion", "13.05%", "RM30,000+"])

    def test_kesan_bentuk_baharu_huruf_kecil_unit_akhiran_dan_dieja(self):
        kes = {"rm500": "rm500", "Rm 1,200": "Rm 1,200", "RM5k": "RM5k", "rm5K": "rm5K", "500 ringgit": "500 ringgit",
               "50 sen": "50 sen", "10 peratus": "10 peratus", "10 PERATUS": "10 PERATUS", "5 juta ringgit": "5 juta ringgit",
               "20 dolar": "20 dolar", "30 usd": "30 usd", "usd 61 bilion": "usd 61 bilion", "lima ratus ringgit": "lima ratus ringgit",
               "dua puluh lima peratus": "dua puluh lima peratus", "Seratus Ringgit": "Seratus Ringgit",
               "tiga ribu dua ratus ringgit": "tiga ribu dua ratus ringgit", "sepuluh peratus": "sepuluh peratus",
               "seribu dolar": "seribu dolar", "10 %": "10 %", "rm2,000 hingga 5,000": "rm2,000 hingga 5,000"}
        for teks, dijangka in kes.items():
            self.assertEqual(E.find_numbers("Kos kira-kira %s sebulan." % teks), [dijangka], teks)

    def test_bukan_nilai_wang_tidak_ditangkap(self):
        for teks in ("Ada 5 kedai dan 3 butir pada tahun 2025", "Data 2026-10 untuk e-commerce", "Seratus orang dan lima kedai",
                     "Sensitif dan senarai", "form500 dan pasaran", "Bahagian 5k sahaja"):
            self.assertEqual(E.find_numbers(teks), [], teks)

    def test_koma_perpuluhan_eropah_percent_dan_myr(self):
        kes = {"13,5%": "13,5%", "12,50 ringgit": "12,50 ringgit", "25 percent": "25 percent", "25 PERCENT": "25 PERCENT",
               "MYR500": "MYR500", "myr 1,200": "myr 1,200", "MYR 5 million": "MYR 5 million", "30 MYR": "30 MYR",
               "RM1,200.50": "RM1,200.50"}
        for teks, dijangka in kes.items():
            self.assertEqual(E.find_numbers("Kira-kira %s setahun." % teks), [dijangka], teks)

    def test_million_billion_dan_angka_berskala_tanpa_unit_wang(self):
        kes = {"5 million": "5 million", "2 billion": "2 billion", "USD 3 billion": "USD 3 billion", "5 ribu": "5 ribu",
               "1.5 juta": "1.5 juta", "1,5 juta": "1,5 juta", "2 bilion": "2 bilion", "3 thousand": "3 thousand", "5juta": "5juta"}
        for teks, dijangka in kes.items():
            self.assertEqual(E.find_numbers("Ada lebih kurang %s di sini." % teks), [dijangka], teks)

    def test_angka_berskala_dengan_unit_ditangkap_sebagai_satu_nilai(self):
        self.assertEqual(E.find_numbers("Modal 5 juta ringgit dan 2 million dollars"), ["5 juta ringgit", "2 million dollars"])

    def test_pintu_ketat_5_juta_pengguna_ditangkap_dan_butir_dibuang(self):
        # Keputusan Faz: pintu lebih ketat diterima. Angka berskala tanpa unit wang pun mesti datang daripada penanda kod.
        from app import answer_a
        self.assertEqual(E.find_numbers("Ada 5 juta pengguna aktif"), ["5 juta"])
        self.assertEqual(E.find_numbers("Ada 3 million users"), ["3 million"])
        data = {"figures": [{"id": "f1", "value": "RM30,000", "source": "KB", "data_year_month": "2025-01", "status_label": "Anggaran"}],
                "near_label": None, "gaps": [], "ask": None}
        parsed = {"data": [{"text": "Ada 5 juta pengguna aktif.", "figures": []},
                           {"text": "Modal permulaan sekitar {f1}.", "figures": ["f1"]}], "opinion": None, "action": None,
                  "suggested_questions": []}
        teks, cited, dropped = answer_a.render(parsed, data)
        self.assertEqual(dropped, ["unsupported_number"])
        self.assertNotIn("pengguna", teks)
        self.assertIn("RM30,000", teks)

    def test_angka_dieja_inggeris_dengan_unit(self):
        kes = ["twenty five percent", "Twenty-five percent", "five hundred ringgit", "one hundred and five dollars", "ten percent",
               "three thousand ringgit", "fifty cents", "two million myr"]
        for teks in kes:
            self.assertEqual(E.find_numbers("Anggaran %s sebulan." % teks), [teks], teks)

    def test_tahun_bilangan_biasa_dan_julat_masa_tidak_ditangkap(self):
        for teks in ("Pada tahun 2024 dan 2025", "Ada 3 industri dan 12 kedai", "Buka 9.00 pagi hingga 5.00 petang", "Waktu 10:00-12:00",
                     "Dari 9 hingga 5 setiap hari", "Data 2026-10", "twenty five kedai", "five hundred orang", "Bahagian 5k sahaja",
                     "Versi 1,5 sahaja", "Kelas 3 hingga 5 tahun", "Ada ribuan pelanggan dan jutawan", "Tiga ratus orang"):
            self.assertEqual(E.find_numbers(teks), [], teks)

    def test_angka_sah_daripada_kod_tidak_ditolak(self):
        import re
        from app import answer_a
        data = {"figures": [{"id": "f1", "value": "RM30,000", "source": "KB", "data_year_month": "2025-01", "status_label": "Anggaran"}],
                "near_label": None, "gaps": [], "ask": None}
        parsed = {"data": [{"text": "Modal permulaan sekitar {f1}.", "figures": ["f1"]}], "opinion": None, "action": None,
                  "suggested_questions": []}
        teks, cited, dropped = answer_a.render(parsed, data)
        self.assertEqual(dropped, [])
        self.assertIn("RM30,000", teks)
        self.assertIn("Anggaran", teks)
        self.assertEqual(E.find_numbers(re.sub(r"\{f\d+\}", "", "Modal permulaan sekitar {f1}. Anggaran, sumber KB, data setakat 2025-01")), [])

    def test_jadual_agregat_tanpa_identiti(self):
        E.count_usage(self.db, [{"record_id": "a", "version": "1"}, {"record_id": "a", "version": "1"}, {"record_id": "b", "version": "2"}], HARI)
        E.count_usage(self.db, [{"record_id": "a", "version": "1"}], HARI)
        lapor = {(r["record_id"], r["version"]): r["uses"] for r in E.usage_report(self.db)}
        self.assertEqual(lapor, {("a", "1"): 2, ("b", "2"): 1})  # sekali bagi setiap jawapan, walaupun angka berganda
        lajur = [r["name"] for r in self.db.all("PRAGMA table_info(record_usage)")]
        self.assertEqual(sorted(lajur), ["date", "record_id", "uses", "version"])
        for dilarang in ("user_id", "room_id", "email", "question", "text"):
            self.assertNotIn(dilarang, lajur)

    def test_kiraan_mengikut_hari_waktu_malaysia(self):
        sebelum = dt.datetime(2026, 10, 22, 15, 59, 0)  # 22 Okt 23:59 MY
        selepas = dt.datetime(2026, 10, 22, 16, 0, 0)  # 23 Okt 00:00 MY
        E.count_usage(self.db, [{"record_id": "a", "version": "1"}], sebelum)
        E.count_usage(self.db, [{"record_id": "a", "version": "1"}], selepas)
        self.assertEqual([r["date"] for r in E.usage_report(self.db)], ["2026-10-22", "2026-10-23"])
        self.assertEqual(len(E.usage_report(self.db, "2026-10-23")), 1)

    def test_tiada_angka_tiada_baris(self):
        self.assertEqual(E.count_usage(self.db, [], HARI), 0)
        self.assertEqual(E.usage_report(self.db), [])


if __name__ == "__main__":
    unittest.main()
