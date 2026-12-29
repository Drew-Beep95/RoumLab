import unittest
from app import data_agent, industry_compare as C, style
from app import limits as L
from app.kb import INDUSTRY_NAMES, load

RECORDS = load(as_of="2026-10-01")
SEKSYEN = {"modal": 13, "margin": 14, "persaingan": 10, "risiko": 5, "pelanggan": 2, "saluran": 7, "peraturan": 12}


def kosongkan(industri, medan):
    """Salinan rekod dengan teks kosong bagi medan yang diberi (data nipis ialah data tiada, bukan data direka)."""
    no = {str(SEKSYEN[m]) for m in medan}
    return [dict(r, text="") if r.get("industry") == industri and r.get("type") == "industry_kb" and str(r.get("section_no")) in no else r
            for r in RECORDS]


def baris(industri, **kw):
    r = {"item": "Modal contoh", "jenis_kos": "modal permulaan", "peringkat": "", "industri": industri, "kategori": "", "menu": "",
         "nilai_min": "1000", "nilai_max": "2000", "unit": "RM", "tempoh_data": "2025-09", "sumber_url": "https://contoh.gov.my/a",
         "tarikh_sumber": "2025-09-01", "jenis_sumber": "Rasmi", "status": "Anggaran", "nota": ""}
    r.update(kw)
    return r


class TestIndustryCompare(unittest.TestCase):
    def test_data_cukup_semua_medan_sepunya_dibanding(self):
        r = C.build("Bandingkan kedai makan dengan tuisyen", ["fnb", "education"], RECORDS, [])
        self.assertTrue(r["enough"])
        self.assertEqual([m["field"] for m in r["common"]], list(SEKSYEN))
        self.assertEqual(r["missing"], [])
        d = r["data"]
        self.assertEqual(sorted({c["industry"] for c in d["records"]}), ["education", "fnb"])
        self.assertEqual(len(d["records"]), 14)
        self.assertEqual(d["gaps"], [])
        self.assertTrue(d["figures"] and all(f["id"].startswith("f") for f in d["figures"]))
        self.assertEqual(d["industries"], ["fnb", "education"])
        self.assertFalse(d["unanswered"] or d["near"])
        self.assertEqual(r["names"], [INDUSTRY_NAMES["fnb"], INDUSTRY_NAMES["education"]])

    def test_data_nipis_satu_industri_hanya_ada_dua_medan_tidak_cukup(self):
        rec = kosongkan("manufacturing", ["modal", "margin", "persaingan", "risiko", "pelanggan"])  # tinggal saluran dan peraturan
        r = C.build("Bandingkan kedai makan dengan perkilangan", ["fnb", "manufacturing"], rec, [])
        self.assertEqual([m["field"] for m in r["common"]], ["saluran", "peraturan"])
        self.assertFalse(r["enough"])
        self.assertEqual([m["field"] for m in r["missing"]], ["modal", "margin", "persaingan", "risiko", "pelanggan"])
        self.assertTrue(all(m["industries"] == ["manufacturing"] for m in r["missing"]))
        self.assertEqual(len(r["data"]["gaps"]), 5)
        self.assertIn("Modal permulaan: tiada data bagi %s" % INDUSTRY_NAMES["manufacturing"], r["data"]["gaps"])

    def test_ambang_tepat_dari_limits(self):
        self.assertEqual(L.COMPARE_MIN_COMMON_FIELDS, 3)
        tiga = kosongkan("craft", ["margin", "persaingan", "risiko", "pelanggan"])
        self.assertTrue(C.build("q", ["fnb", "craft"], tiga, [])["enough"])  # tepat 3 daripada 7
        dua = kosongkan("craft", ["margin", "persaingan", "risiko", "pelanggan", "saluran"])
        self.assertFalse(C.build("q", ["fnb", "craft"], dua, [])["enough"])  # 2 daripada 7

    def test_medan_tiada_data_pada_kedua_dua_industri_disenaraikan_kedua_duanya(self):
        rec = kosongkan("fnb", ["risiko"])
        rec = [dict(r, text="Tiada data") if r.get("industry") == "education" and str(r.get("section_no")) == "5" else r for r in rec]
        r = C.build("q", ["fnb", "education"], rec, [])
        m = [x for x in r["missing"] if x["field"] == "risiko"][0]
        self.assertEqual(m["industries"], ["fnb", "education"])
        self.assertIn("Risiko: tiada data bagi %s dan %s" % (INDUSTRY_NAMES["fnb"], INDUSTRY_NAMES["education"]), r["data"]["gaps"])
        self.assertEqual(len(r["common"]), 6)

    def test_baris_kb_data_menyokong_medan_modal(self):
        rec = kosongkan("manufacturing", ["modal"])
        tanpa = C.build("q", ["fnb", "manufacturing"], rec, [])
        self.assertIn("modal", [m["field"] for m in tanpa["missing"]])
        dengan = C.build("q", ["fnb", "manufacturing"], rec, [baris("manufacturing")])
        self.assertIn("modal", [m["field"] for m in dengan["common"]])
        self.assertEqual(len(dengan["data"]["data_rows"]), 1)
        self.assertTrue(any(f["value"] == "RM1000 hingga RM2000" for f in dengan["data"]["figures"]))

    def test_baris_tiada_data_atau_tanpa_nilai_tidak_dikira(self):
        rec = kosongkan("manufacturing", ["modal"])
        for buruk in (baris("manufacturing", status="Tiada data"), baris("manufacturing", nilai_min="", nilai_max=""),
                      baris("manufacturing", jenis_kos="kos operasi"), baris("fashion")):
            r = C.build("q", ["fnb", "manufacturing"], rec, [buruk])
            self.assertIn("modal", [m["field"] for m in r["missing"]], buruk)
            self.assertEqual(r["data"]["data_rows"], [])

    def test_kategori_disebut_hanya_baris_kategori_itu(self):
        rec = kosongkan("fnb", ["modal"])
        rows = [baris("fnb", kategori="Cloud kitchen", item="CK"), baris("fnb", kategori="Cafe kecil", item="CF")]
        r = C.build("Bandingkan cloud kitchen dengan tuisyen", ["fnb", "education"], rec, rows)
        self.assertEqual([x["item"] for x in r["data"]["data_rows"]], ["CK"])
        r = C.build("Bandingkan makanan dengan tuisyen", ["fnb", "education"], rec, rows)  # tiada kategori: baris peringkat industri sahaja
        self.assertEqual(r["data"]["data_rows"], [])
        self.assertIn("modal", [m["field"] for m in r["missing"]])

    def test_rekod_digantikan_tidak_dipakai(self):
        rec = [dict(r, superseded_by="kb-baru") if r.get("industry") == "fnb" and str(r.get("section_no")) == "13" else r for r in RECORDS]
        r = C.build("q", ["fnb", "education"], rec, [])
        self.assertIn("modal", [m["field"] for m in r["missing"]])

    def test_dua_industri_berbeza_dan_dikenali_sahaja(self):
        for buruk in (["fnb"], ["fnb", "fnb"], ["fnb", "tidakwujud"], ["fnb", "education", "craft"]):
            with self.assertRaises(ValueError, msg=buruk):
                C.build("q", buruk, RECORDS, [])

    def test_mesej_data_belum_cukup_piawai_status_200(self):
        rec = kosongkan("manufacturing", ["modal", "margin", "persaingan", "risiko", "pelanggan"])
        r = C.thin_reply(C.build("q", ["fnb", "manufacturing"], rec, []))
        self.assertEqual((r["ok"], r["code"], r["status"]), (False, "compare_thin", 200))
        self.assertTrue(r["message"].startswith("Data belum cukup untuk membandingkan"))
        self.assertIn("2 daripada 7", r["message"])
        self.assertIn("minimum 3", r["message"])
        for nama in ("Modal permulaan", "Margin dan potensi pendapatan", "Persaingan", "Risiko", "Pelanggan"):
            self.assertIn(nama, r["message"])
        self.assertFalse(style.has_dash(r["message"]))

    def test_teks_data_untuk_model_menyenaraikan_jurang(self):
        rec = kosongkan("craft", ["margin", "persaingan"])
        r = C.build("q", ["fnb", "craft"], rec, [])
        teks = data_agent.prompt_data(r["data"])
        self.assertIn("## Jurang data (tiada data)", teks)
        self.assertIn("Margin dan potensi pendapatan: tiada data bagi %s" % INDUSTRY_NAMES["craft"], teks)
        self.assertNotIn("Potensi Pendapatan (%s)" % INDUSTRY_NAMES["craft"], teks)  # rekod yang kosong tidak dihantar


if __name__ == "__main__":
    unittest.main()
