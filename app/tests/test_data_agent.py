import unittest
from app import data_agent as D, evidence
from app.kb import load

RECORDS = load(as_of="2026-10-01")


def baris(**kw):
    r = {"item": "Sewa kedai", "jenis_kos": "modal permulaan", "peringkat": "industri", "industri": "fnb", "kategori": "", "menu": "",
         "nilai_min": "1000", "nilai_max": "2000", "unit": "RM", "tempoh_data": "2025-06", "sumber_url": "https://contoh.gov.my/sewa",
         "tarikh_sumber": "2025-07-01", "jenis_sumber": "Rasmi", "status": "Bersumber", "nota": "", "fail": "ujian.csv"}
    r.update(kw)
    return r


class TestDataAgent(unittest.TestCase):
    def test_data_setakat_bulan_tahun_dari_kod(self):
        self.assertEqual(D.data_as_of("2024-12"), "data setakat Disember 2024")
        self.assertEqual(D.data_as_of("2025-03"), "data setakat Mac 2025")
        self.assertEqual(D.data_as_of("2024"), "data setakat tahun 2024")
        for tiada in (None, "", "unknown", "2024-13", "tiada data"):
            self.assertEqual(D.data_as_of(tiada), "data setakat: tarikh data tiada", tiada)

    def test_setiap_angka_ada_rekod_versi_dan_id_unik(self):
        r = D.fetch("berapa modal buka kedai makan", RECORDS)
        self.assertFalse(r["unanswered"])
        self.assertTrue(r["figures"])
        ids = [f["id"] for f in r["figures"]]
        self.assertEqual(ids, ["f%d" % i for i in range(1, len(ids) + 1)])
        for f in r["figures"]:
            self.assertTrue(f["record_id"] and f["version"], f)
            self.assertIn(f["status"], evidence.STATUS_CODES)
            self.assertTrue(f["record_id"].startswith(("kb-", "row-")))
        self.assertTrue(any(f["record_id"] == "kb-fnb-13" for f in r["figures"]))
        self.assertTrue(any(f["record_id"].startswith("row-") for f in r["figures"]))

    def test_tiada_angka_direka_setiap_nilai_ada_dalam_sumber(self):
        r = D.fetch("berapa modal buka kedai makan", RECORDS)
        sumber = " ".join(c["text"] + c["meaning"] + c["sme_implication"] for c in r["records"])
        baris_data = {(x["nilai_min"], x["nilai_max"]) for x in r["data_rows"]}
        for f in r["figures"]:
            if f["record_id"].startswith("kb-"):
                self.assertIn(f["value"], sumber, f)
            else:
                self.assertTrue(any(a in f["value"] and b in f["value"] for a, b in baris_data), f)

    def test_status_dan_tarikh_datang_dari_rekod_bukan_ditaip(self):
        r = D.fetch("berapa modal buka kedai makan", RECORDS)
        mentah = {x["id"]: x for x in RECORDS}
        for f in r["figures"]:
            if f["record_id"].startswith("kb-"):
                self.assertEqual(f["status"], mentah[f["record_id"]]["status"])

    def test_rekod_digantikan_tidak_dipulangkan(self):
        lama = [dict(x, superseded_by="kb-fnb-13@v2") if x["id"] == "kb-fnb-13" else x for x in RECORDS]
        r = D.fetch("berapa modal buka kedai makan", lama)
        self.assertNotIn("kb-fnb-13", [c["id"] for c in r["records"]])
        self.assertNotIn("kb-fnb-13", [f["record_id"] for f in r["figures"]])

    def test_padanan_terdekat_dilabel_oleh_kod(self):
        r = D.fetch("ayam goreng", RECORDS)
        self.assertTrue(r["near"])
        self.assertEqual(r["near_label"], "padanan terdekat, sila sahkan")
        biasa = D.fetch("berapa modal buka kedai makan", RECORDS)
        self.assertFalse(biasa["near"])
        self.assertIsNone(biasa["near_label"])

    def test_tiada_padanan_ditandakan_tanpa_data(self):
        for q in ("apa itu SST", "cuaca hari ini"):
            r = D.fetch(q, RECORDS)
            self.assertTrue(r["unanswered"], q)
            self.assertEqual((r["records"], r["data_rows"], r["figures"]), ([], [], []))

    def test_baris_tiada_data_ialah_jurang_bukan_angka(self):
        rows = [baris(), baris(item="Gaji pekerja", nilai_min="", nilai_max="", unit="", sumber_url="", tarikh_sumber="", jenis_sumber="",
                       status="Tiada data", tempoh_data="")]
        r = D.fetch("berapa modal permulaan kedai makan", RECORDS, rows=rows)
        self.assertEqual(r["gaps"], ["Gaji pekerja"])
        self.assertNotIn("Gaji pekerja", [f["context"] for f in r["figures"]])
        sewa = [f for f in r["figures"] if f["context"] == "Sewa kedai"][0]
        self.assertEqual((sewa["value"], sewa["status"], sewa["data_year_month"]), ("RM1000 hingga RM2000", "sourced", "2025-06"))
        self.assertEqual(sewa["source"], "Rasmi, contoh.gov.my")

    def test_nilai_baris_unit_bukan_rm(self):
        rows = [baris(unit="peratus", nilai_min="10", nilai_max="10")]
        r = D.fetch("berapa modal permulaan kedai makan", RECORDS, rows=rows)
        self.assertIn("10 peratus", [f["value"] for f in r["figures"]])

    def test_soalan_tanya_balik_cara_jual_dengan_pilihan_dari_kb(self):
        r = D.fetch("nak buka kedai makan", RECORDS)
        self.assertEqual(r["ask"], "model")
        self.assertIn("Katering", r["ask_options"])
        self.assertEqual(r["figures"], [])
        self.assertFalse(r["unanswered"])

    def test_model_dipilih_beri_rekod_dan_tanya_lokasi(self):
        r = D.fetch("nak buka kedai makan", RECORDS, model="Katering")
        self.assertEqual(r["ask"], "location")
        self.assertIn("Selangor", r["ask_options"])
        self.assertTrue(r["records"])

    def test_lokasi_diberi_dipadankan_dan_dipulangkan_untuk_pemanggil(self):
        for diberi, dipakai in (("Selangor", "Selangor"), ("W.P. Kuala Lumpur", "KL"), ("Pulau Pinang", "Penang"), ("Kedah", "langkau"), ("langkau", "langkau")):
            r = D.fetch("nak buka kedai makan", RECORDS, model="Katering", location=diberi)
            self.assertEqual(r["location"], dipakai, diberi)
            self.assertIsNone(r["ask"], diberi)  # lokasi diberi (atau dilangkau): tidak bertanya lagi
        self.assertIsNone(D.fetch("berapa modal buka kedai makan", RECORDS)["location"])  # bukan aliran: tiada lokasi dipakai
        self.assertIsNone(D.empty_result()["location"])

    def test_teks_data_untuk_model_ada_penanda_dan_tiada_unknown(self):
        r = D.fetch("berapa modal buka kedai makan", RECORDS)
        t = D.prompt_data(r)
        self.assertIn("{f1} = ", t)
        self.assertNotIn("unknown", t)
        self.assertIn("data setakat: tarikh data tiada", t)

    def test_had_bilangan_angka(self):
        r = D.fetch("ayam goreng", RECORDS)
        self.assertLessEqual(len(r["figures"]), D.MAX_FIGURES)

    def test_baris_kb_data_sebenar_tidak_dipotong_untuk_soalan_luas(self):
        from app import search
        for q in ("Berapa modal buka kedai makan kecil?", "Berapa modal buka butik tudung?", "Modal buka kedai makan"):
            r = D.fetch(q, RECORDS)
            dijangka = {evidence.row_ref(x)[0] for x in r["data_rows"] if x["status"] != "Tiada data" and x["nilai_min"]}
            self.assertTrue(dijangka, q)  # ujian ini bermakna hanya jika soalan memang membawa baris kb-data
            ada = {f["record_id"] for f in r["figures"]}
            self.assertLessEqual(dijangka, ada, q)
            self.assertEqual([f["id"] for f in r["figures"]], ["f%d" % i for i in range(1, len(r["figures"]) + 1)])

    def test_had_hanya_memotong_angka_teks_rekod_baris_kb_data_kekal(self):
        banyak = [dict(r, text="\n".join("- Kos item %d sekitar RM%d" % (i, 9000 + i) for i in range(60))) if r["id"] == "kb-fnb-13" else r
                  for r in RECORDS]
        rows = [baris(item="Kos %d" % i, nilai_min=str(100 + i), nilai_max=str(100 + i)) for i in range(5)]
        r = D.fetch("modal buka kedai makan", banyak, rows=rows)
        nilai = {f["value"] for f in r["figures"]}
        for i in range(5):
            self.assertIn("RM%d" % (100 + i), nilai)
        self.assertEqual(len(r["figures"]), D.MAX_FIGURES)  # rekod dipotong untuk beri ruang kepada baris
        self.assertEqual([f["id"] for f in r["figures"]], ["f%d" % i for i in range(1, D.MAX_FIGURES + 1)])

    def test_industri_dari_orchestrator_dipakai_fetch(self):
        tanpa = D.fetch("Terangkan itu", RECORDS, rows=[])
        self.assertTrue(tanpa["unanswered"])
        ada = D.fetch("Terangkan itu", RECORDS, rows=[], industry="fashion")
        self.assertFalse(ada["unanswered"])
        self.assertEqual(ada["industries"], ["fashion"])
        self.assertEqual(D.fetch("modal kedai makan", RECORDS, rows=[], industry="fashion")["industries"],
                         D.fetch("modal kedai makan", RECORDS, rows=[])["industries"])

    def test_rekod_tanpa_tarikh_unknown_dikekalkan_dengan_label_tarikh_data_tiada(self):
        tanpa = [dict(r, data_year_month="unknown") if r["id"] == "kb-fnb-13" else r for r in RECORDS]
        r = D.fetch("berapa modal buka kedai makan", tanpa, rows=[])
        self.assertIn("kb-fnb-13", [c["id"] for c in r["records"]])  # tidak dibuang
        fig = [f for f in r["figures"] if f["record_id"] == "kb-fnb-13"]
        self.assertTrue(fig)
        self.assertTrue(all(f["data_year_month"] is None for f in fig))
        t = D.prompt_data(r)
        self.assertIn("data setakat: tarikh data tiada", t)
        self.assertNotIn("unknown", t)


if __name__ == "__main__":
    unittest.main()
