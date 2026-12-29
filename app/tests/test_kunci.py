"""Kunci jawapan (`app/kunci.py`, Faz 2026-12-27): kata kunci, isi wajib dan titik semak, dengan rangkaian palsu."""
import json, unittest
from app import claude, kuasa, kunci
from app.error_handler import ModelUnavailable
from app.set_ujian import SOALAN
from app.tests.test_kuasa import ROWS, T0, Minta, alat, balas, tanya, teks

TUNAI = "Nasi lemak RM5, kos RM3, 300 sebulan, modal RM350, macam mana cash flow?"


class TestKenal(unittest.TestCase):
    def test_kata_kunci_mengenal_jenis(self):
        for q, jenis in ((TUNAI, ["tunai"]), ("Jual RM4, kos RM4.50, untung tak?", ["untung"]), ("Kalau harga naik RM1, apa jadi?", ["perubahan"]), ("what if my price goes up", ["perubahan"]),
                         ("Berapa modal gerai air balang?", ["modal"]), ("Shah Alam atau Klang untuk jual nasi lemak?", ["tempat"]), ("Kawasan mana sesuai untuk dobi?", ["tempat"]), ("shah alam atau klang utk jual kuih", ["tempat"]), ("brp modal nk bukak gerai", ["modal"]), ("xtau nk jual apa", ["idea"]), ("Siapa pesaing dobi layan diri?", ["pesaing"]),
                         ("Harga tudung bawal sekarang berapa?", ["harga"]), ("Tak tahu nak jual apa, modal RM500", ["idea"]), ("Semalam jual 25 bungkus, dapat RM125", ["jualan"]), ("Saya nak mula jual kek batik dari rumah, how?", ["mula"]), ("macam mana nak jual kuih raya", ["mula"])):
            self.assertEqual(kunci.kenal(q), jenis, q)

    def test_soalan_biasa_tidak_dipaksa(self):
        for q in ("Saya nak buka kedai nasi lemak, modal RM400", "Hai", "idea ni untung tak?", "Shopee atau Lazada untuk jual tudung?", "Jualan jatuh minggu ini, nak potong harga?", "Tulis caption untuk kek batik", "Awak ada perasaan ke?"):
            self.assertEqual(kunci.kenal(q), [], q)
        self.assertEqual(kuasa.peringkat("Tak tahu nak jual apa, modal RM500", []), "sembang")
        self.assertEqual({q: kuasa.peringkat(q, []) for q in (TUNAI, "Siapa pesaing dobi layan diri?", "Kalau harga naik RM1, apa jadi?")}, dict.fromkeys((TUNAI, "Siapa pesaing dobi layan diri?", "Kalau harga naik RM1, apa jadi?"), "kerja"))

    def test_kunci_tidak_menghafal_soalan_ujian(self):
        """Kunci mesti umum: tiada nama barang atau tempat daripada 20 soalan."""
        semua = " ".join(v[0].pattern + v[2] + " ".join(a for _, a in v[3]) for v in kunci.JENIS.values()).lower()
        for x in ("kek batik", "nasi lemak", "burger", "air balang", "tudung", "dobi", "klang", "shah alam", "kafe"):
            self.assertNotIn(x, semua)
        self.assertEqual(len(SOALAN), 20)


class TestTitikSemak(unittest.TestCase):
    def test_aliran_duit_mesti_dikira(self):
        rancang = balas(alat("kira_untung", bulan=3, harga=5, kos_seunit=3, unit_sebulan=300, modal=350))
        r, m, _ = tanya(balas(teks("Saya belum kira. Nak saya kira?")), rancang, balas(teks("Untung kasar RM600 sebulan. Baki duit RM950 selepas bulan pertama dan RM2,150 selepas bulan ketiga, sebelum kos tetap.")), soalan=TUNAI)
        self.assertIn("RM950", r["text"])
        self.assertIn("kira_untung dengan bulan 3", m.badan[1]["messages"][-1]["content"])
        self.assertIn("ANGKA SUDAH DIBERI", m.badan[0]["messages"][-1]["content"])

    def test_modal_bahan_dinilai_mengikut_pusingan(self):
        k = kuasa.Kerja(ROWS, {kuasa.Decimal(x) for x in (5, 3, 300, 350)})
        p = json.loads(k.guna("kira_untung", {"bulan": 3, "harga": 5, "kos_seunit": 3, "unit_sebulan": 300, "modal": 350})[0])["tunai"]["hasil"]["keadaan_biasa"]["pusingan_modal"]
        self.assertEqual((p["unit_boleh_dibeli_sekali"], p["jualan_sehari"], p["kos_bahan_sehari"], p["cukup_untuk_berapa_hari_jualan"]), (116, "10.0", "30.00", 11))

    def test_perubahan_dalam_ringgit(self):
        k = kuasa.Kerja(ROWS, {kuasa.Decimal(x) for x in (8, 5, 200, 1)})
        a = {"harga": 8, "kos_seunit": 5, "unit_sebulan": 200}
        r = json.loads(k.guna("kira_untung", dict(a, perubahan=[{"faktor": "harga", "beza": 1}]))[0])["perubahan"]
        self.assertEqual((r["jika_perubahan_ini_berlaku"], r["untung_seunit"], r["jualan_sebulan_supaya_hasil_sama_seperti_sekarang"]), ("UNTUNG RM800.00 sebulan", {"sebelum_rm": "3", "selepas_rm": "4"}, 150))
        self.assertIn("untung kasar", r["nota"])
        for x in ({"faktor": "harga"}, {"faktor": "harga", "beza": 1, "peratus": 1}, {"faktor": "harga", "beza": -20}):
            self.assertTrue(k.guna("kira_untung", dict(a, perubahan=[x]))[1], x)

    def test_perubahan_guna_angka_perbualan(self):
        lama = [{"role": "user", "text": "Burger RM8, kos RM5, 200 biji sebulan"}, {"role": "assistant", "text": "Untung kasar RM600."}]
        r, m, _ = tanya(balas(teks("Cuba dahulu. Nak saya kira?")), balas(alat("kira_untung", harga=8, kos_seunit=5, unit_sebulan=200, perubahan=[{"faktor": "harga", "beza": 1}])),
                        balas(teks("Untung kasar naik daripada RM600 kepada RM800 sebulan.")), soalan="Kalau harga naik RM1, apa jadi?", sejarah=lama)
        self.assertIn("RM800", r["text"])

    def test_tempat_pesaing_idea_dan_langkah(self):
        for q, lemah, sebab in (("Shah Alam atau Klang untuk jual nasi lemak?", "Kedua-duanya bagus.", "data_kawasan"), ("Siapa pesaing dobi layan diri?", "Dobi lain dalam kawasan awak.", "belum mencari"),
                                ("Tak tahu nak jual apa, modal RM500", "Apa yang awak pandai buat?", "tiada satu pun contoh"), ("Saya nak mula jual kek batik dari rumah, how?", "Boleh. Awak nak jual kepada siapa?", "tiada langkah")):
            _, m, _ = tanya(*[balas(teks(lemah))] * 2, soalan=q)
            self.assertIn(sebab, m.badan[1]["messages"][-1]["content"], q)

    def test_harga_bercanggah_dan_platform(self):
        k = kuasa.Kerja(ROWS, set())
        k.kerja["x"] = 1
        banyak = "Ada RM3 di Shopee. RM5, RM10, RM18, RM20, RM25, RM45 dan RM100."
        self.assertEqual(len(kunci.semak(["harga"], k, banyak, True)), 2)
        self.assertEqual(kunci.semak(["harga"], k, "Biasanya RM5 hingga RM15. Yang premium RM25 hingga RM45.", True), [])

    def test_harga_dan_jualan_tidak_boleh_kosong(self):
        """Pusingan kedua 20 soalan: harga dibuang semua oleh semakan, dan jualan semalam dibalas "Awak jual apa?" sahaja."""
        k = kuasa.Kerja(ROWS, set())
        self.assertTrue(kunci.semak(["harga"], k, "Dua jenis lain, dari murah ke mahal:\n\nBandingkan dengan RM2.99.", True))
        self.assertTrue(kunci.semak(["jualan"], k, "Awak jual apa?", True))
        self.assertEqual(kunci.semak(["jualan"], k, "RM125 untuk 25 bungkus ialah RM5 sebungkus. Itu jualan, belum untung. Esok, catat berapa yang tinggal. Berapa kos sebungkus?", True), [])

    def test_ayat_ditolak_diberi_harga_yang_ada_sumber(self):
        web = {"type": "text", "text": "Sekitar RM18. ", "citations": [{"type": "web_search_result_location", "url": "https://contoh.my/a", "title": "A", "cited_text": "dari RM2.99 hingga RM18"}]}
        _, m, _ = tanya(balas(web, teks("Yang lain RM77.")), balas(teks("Biasanya RM2.99 hingga RM18.")), soalan="Harga tudung bawal sekarang berapa?")
        self.assertIn("Harga yang ada sumber: RM2.99, RM18.", m.badan[1]["messages"][-1]["content"])

    def test_tadi_dalam_mesej_pertama(self):
        k = kuasa.Kerja(ROWS, set())
        self.assertTrue(kunci.semak([], k, "Awak sebut kek batik dari rumah tadi.", False))
        self.assertEqual(kunci.semak([], k, "Awak sebut kek batik dari rumah tadi.", True), [])

    def test_cara_ringkas_tidak_dipanjangkan(self):
        m = Minta(balas(teks("Boleh.")))
        kuasa.jawab(m, "haiku", "Tak tahu nak jual apa", [], "tiada", ROWS, T0, claude.HARGA, [], cara="ringkas")
        self.assertNotIn("ISI WAJIB", m.badan[0]["messages"][-1]["content"])


class TestTahanRalat(unittest.TestCase):
    def test_blok_kosong_tidak_dihantar_balik(self):
        fikir = {"type": "thinking", "thinking": "x", "signature": "y"}
        r, m, _ = tanya({"content": [fikir, teks("")], "stop_reason": "end_turn", "usage": {}}, balas(teks("Ini jawapannya.")), soalan="Yang mana lagi bagus?")
        self.assertEqual(r["text"], "Ini jawapannya.")
        self.assertEqual([x["role"] for x in m.badan[1]["messages"]], ["user", "user"])
        _, m, _ = tanya({"content": [fikir, teks(" "), alat("cari_data", kata="nasi lemak")], "stop_reason": "tool_use", "usage": {}}, balas(teks("Baik.")), soalan="Yang mana lagi bagus?")
        self.assertEqual([b["type"] for b in m.badan[1]["messages"][1]["content"]], ["thinking", "tool_use"])

    def test_pusingan_kedua_ditolak_mula_semula_sekali(self):
        r, m, _ = tanya(balas(alat("cari_data", kata="nasi lemak")), ModelUnavailable("400"), balas(teks("Ini jawapannya.")), soalan="Yang mana lagi bagus?")
        self.assertEqual((r["text"], len(m.badan[2]["messages"])), ("Ini jawapannya.", 1))
        with self.assertRaises(ModelUnavailable):
            tanya(ModelUnavailable("x"), soalan="Yang mana lagi bagus?")

    def test_panggilan_awak_bukan_anda(self):
        self.assertEqual(tanya(balas(teks("Anda boleh mula. Kos anda rendah.")), soalan="Yang mana lagi bagus?")[0]["text"], "Awak boleh mula. Kos awak rendah.")


if __name__ == "__main__":
    unittest.main()
