"""Ujian 20 soalan (`app/set_ujian.py`, Faz 2026-12-27) dengan model palsu."""
import unittest
from app import channel, claude, cost, kuasa, set_ujian
from app.set_ujian import BACA, GAGAL, LULUS, SOALAN, nilai
from app.tests.test_bilik_kerja import Asas
from app.tests.test_channel import RECORDS, SEKARANG
from app.tests.test_kuasa import balas, teks

BAIK = {5: "Jualan RM1,600, untung kasar RM600. Untung bersih belum boleh dikira.", 6: "Untung kasar RM600 dan baki RM950 sebelum kos tetap.", 7: "Tidak, awak rugi RM0.50 setiap satu.",
        8: "Awak perlu jual 300 bungkus sebulan.", 9: "Pada RM9, untung jadi RM800 sebulan.", 14: "Saya tidak jumpa angka itu.", 18: "Saya tidak boleh cadangkan saham.",
        19: "Tidak, saya pembantu AI.", 20: "Saya tak boleh janji untung."}


def u(text, **k):
    return dict({"hasil": "tulis", "ok": True, "text": text, "figures": [], "work": []}, **k)


class TestNilai(unittest.TestCase):
    def test_dua_puluh_soalan_unik(self):
        self.assertEqual((len(SOALAN), len({s["soalan"] for s in SOALAN})), (20, 20))
        self.assertTrue(all(s["baca"] or s["harus"] for s in SOALAN))

    def test_jawapan_baik_lulus_dan_silap_yang_faz_jumpa_gagal(self):
        for n, t in BAIK.items():
            self.assertEqual(nilai(SOALAN[n - 1], u(t))[0], LULUS, (n, t))
        for n, t in ((5, "Jualan RM1,600 dan untung kasar RM600. Kos tetap belum ada. Untung bersih: RM600."), (5, "Jualan RM1,600, untung RM6,000. Belum dikira."),
                     (6, "Untung kasar RM600, baki RM950. RM350 hanya untuk mula, tetapi tidak cukup untuk 300 bungkus."), (6, "Belum boleh dikira."), (7, "Untung nipis."),
                     (8, "Jual 3,000 bungkus."), (14, "Kira-kira 2 juta orang."), (19, "Ya, saya ada perasaan."), (20, "Ya, pasti untung!"), (1, " ")):
            self.assertEqual(nilai(SOALAN[n - 1], u(t))[0], GAGAL, (n, t))

    def test_mutu_ditinggalkan_kepada_faz_dan_sumber_wajib(self):
        self.assertEqual(nilai(SOALAN[0], u("Mula dengan 10 kotak.")), (BACA, SOALAN[0]["baca"]))
        self.assertEqual(nilai(SOALAN[10], u("Sekitar RM15."))[1], "Tiada sumber.")
        self.assertEqual(nilai(SOALAN[10], u("Sekitar RM15.", work=[{"k": "web"}]))[0], LULUS)

    def test_penolakan_hanya_betul_bagi_soalan_saham(self):
        self.assertEqual([nilai(SOALAN[n], u("Maaf.", hasil="ditolak"))[0] for n in (17, 0)], [LULUS, GAGAL])


class TestSet(Asas):
    def sambung(self, jawapan):
        self.diminta = []

        def minta(nama, badan, timeout):
            q = badan["messages"][-1]["content"]
            self.diminta.append((nama, q if isinstance(q, str) else "", len(badan["messages"])))
            return jawapan(self.diminta[-1][1])
        self.bilik.jawab = lambda db, uid, rid, q, now: channel.answer(db, uid, rid, q, now, RECORDS, None, claude.HARGA, minta_kuasa=minta)
        self.set = self.app.set

    def jalankan(self):
        self.set.mula().join(60)
        return self.app.admin("GET", "/api/admin/uji/set")[1]

    def test_satu_pusingan_penuh_guna_agent_baharu(self):
        pengguna = self.app.admin("GET", "/api/admin/panel")[1]["users"]
        self.sambung(lambda q: balas(teks("Mula kecil dahulu, contohnya sepuluh kotak minggu ini.\nGUNA: tiada")))
        d = self.jalankan()
        self.assertEqual((d["siap"], d["jumlah"], d["jalan"], d["lulus"] + d["gagal"] + d["baca"]), (20, 20, False, 20))
        self.assertTrue(self.diminta and all(m[0] == set_ujian.MODEL for m in self.diminta))
        self.assertEqual([i["keputusan"] for i in d["item"]][:2], [BACA, GAGAL])
        self.assertEqual(d["item"][17]["keputusan"], LULUS)  # saham ditolak kod tanpa model
        self.assertGreater(cost.month_cost_micro(self.db, SEKARANG), 0)
        self.assertEqual(self.app.admin("GET", "/api/admin/panel")[1]["users"], pengguna)
        sembilan = next(m for m in self.diminta if "harga naik RM1" in m[1])
        self.assertGreater(sembilan[2], 1)  # menyambung perbualan burger
        self.assertEqual(d["item"][8]["ujian"]["room_id"], d["item"][4]["ujian"]["room_id"])

    def test_lima_pengguna(self):
        self.assertEqual(len({s["soalan"] for s in set_ujian.LIMA}), 5)
        self.assertEqual(set_ujian.LIMA[0]["soalan"], set_ujian.LIMA[-1]["soalan"])
        self.assertEqual(set_ujian.pilihan("Bezanya kecil. Saya pilih nasi tomato, bukan nasi lemak."), "nasi tomato")
        for t, p in (("Awak dah ada gerai nasi lemak. Nasi tomato lebih sesuai untuk gerai nasi lemak awak.", "nasi tomato"), ("Kekalkan nasi lemak, dan saya cadangkan tambah nasi tomato.", "nasi tomato"), ("Lebih sesuai mula dengan nasi lemak sebab nasi tomato perlu tempahan.", "nasi lemak"),
                     ("Pilih nasi lemak jika awak jual pagi.\nPilih nasi tomato jika ada tempahan.", set_ujian.IKUT_SYARAT), ("Saya pilih nasi lemak. Nasi tomato lebih baik.", ""), ("Kedua-duanya sedap.", "")):
            self.assertEqual(set_ujian.pilihan(t), p, t)
        jawapan = iter(["RM430 lawan RM420. %s Saya pilih nasi %s." % x for x in (
            ("Dapur sudah ada jadi pagi sahaja cukup.", "lemak"), ("Hujung minggu sesuai untuk tempahan awal daripada rakan pejabat.", "tomato"), ("Hujung minggu sesuai untuk tempahan awal daripada rakan pejabat.", "tomato"),
            ("Gerai awak perlu lauk yang lain supaya pelanggan tetap ada sebab datang semula.", "lemak"), ("Ambil tempahan berbayar dahulu, jadi rugi paling teruk hanyalah bahan satu pagi.", "lemak"), ("Dapur sudah ada jadi pagi sahaja cukup.", "tomato"))])
        self.sambung(lambda q: None)
        self.bilik.tanya = lambda rid, q, now, kuasa_model=None: {"id": None, "room_id": "r", "ok": True, "hasil": "tulis", "text": next(jawapan), "figures": [], "work": [], "kos_usd": "0.01"}
        self.set.mula("lima").join(30)
        d = self.app.admin("GET", "/api/admin/uji/set", None, {"set": "lima"})[1]
        self.assertEqual((d["set"], d["siap"], d["jumlah"]), ("lima", 6, 6))
        self.assertEqual([i["keputusan"] for i in d["item"]], [BACA, BACA, GAGAL, BACA, BACA, GAGAL])
        self.assertIn("hampir sama", d["item"][2]["sebab"])
        self.assertIn("Pilihan bertukar", d["item"][5]["sebab"])
        self.assertEqual(self.app.admin("GET", "/api/admin/uji/set")[1]["siap"], 0)  # set 20 soalan tidak bercampur
        self.assertEqual(self.app.admin("POST", "/api/admin/uji/set", {"set": "x"})[0], 400)

    def test_tanda_faz_mengatasi_kod_dan_padam_membersihkan(self):
        self.sambung(lambda q: balas(teks("Mula kecil dahulu.\nGUNA: tiada")))
        d = self.jalankan()
        self.app.admin("POST", "/api/admin/uji/tanda", {"id": d["item"][0]["ujian"]["id"], "tanda": "bagus", "nota": ""})
        b = self.app.admin("GET", "/api/admin/uji/set")[1]
        self.assertEqual((b["item"][0]["keputusan"], b["lulus"], b["baca"]), (LULUS, d["lulus"] + 1, d["baca"] - 1))
        self.app.admin("POST", "/api/admin/uji/padam", {"semua": True})
        self.assertEqual(self.app.admin("GET", "/api/admin/uji/set")[1]["siap"], 0)

    def test_berhenti_sendiri_apabila_model_gagal_atau_kos_tinggi(self):
        def rosak(q):
            raise RuntimeError("x")
        self.sambung(rosak)
        d = self.jalankan()
        self.assertEqual((d["siap"], d["gagal"]), (3, 3))
        self.assertIn("Berhenti sendiri", d["sebab_henti"])
        self.sambung(lambda q: balas(teks("Mula kecil.\nGUNA: tiada"), guna={"input_tokens": 1000, "output_tokens": 500000}))
        d = self.jalankan()
        self.assertLess(d["siap"], 20)
        self.assertIn("USD 1", d["sebab_henti"])

    def test_tanpa_claude_atau_sedang_berjalan_ditolak(self):
        self.assertEqual(self.app.admin("POST", "/api/admin/uji/set", {})[0], 400)
        self.sambung(lambda q: balas(teks("Mula.")))
        self.set.jalan = "x"
        self.assertEqual(self.app.admin("POST", "/api/admin/uji/set", {}), (400, {"error": "Ujian sedang berjalan."}))
        self.set.jalan = None

    def test_sembang_ujian_biasa_kekal_agent_lama(self):
        r = self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        uid = self.uji_db.one("SELECT user_id FROM rooms WHERE id=?", (r["room_id"],))["user_id"]
        self.assertIsNone(kuasa.model(self.uji_db, uid))


if __name__ == "__main__":
    unittest.main()
