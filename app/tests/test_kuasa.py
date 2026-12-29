"""Kuasa Penuh (`app/kuasa.py`, Faz 2026-12-26): agent memilih alatnya sendiri, dengan rangkaian palsu. Tiada panggilan sebenar."""
import datetime as dt, json, os, re, time, unittest
from decimal import Decimal
from app import access, api, auth, channel, claude, kemahiran, kuasa, messages, quota, search, sulit
from app.db import DB
from app.error_handler import ModelUnavailable
from app.kb import load
from app.tests import soalan_skill

T0 = dt.datetime(2026, 12, 26, 10, 0, 0)
GUNA = {"input_tokens": 1000, "output_tokens": 500}
ROWS = search.kb_rows()


def teks(t, *petikan):
    return {"type": "text", "text": t, "citations": [{"type": "web_search_result_location", "url": u, "title": j, "cited_text": c} for u, j, c in petikan] or None}


def alat(nama, **a):
    return {"type": "tool_use", "id": "t-" + nama, "name": nama, "input": a}


def balas(*blok, henti=None, guna=GUNA):
    return {"content": list(blok), "stop_reason": henti or ("tool_use" if any(b["type"] == "tool_use" for b in blok) else "end_turn"), "usage": guna}


class Minta:
    def __init__(self, *jawapan):
        self.baki, self.badan = list(jawapan), []

    def __call__(self, nama, badan, timeout):
        self.badan.append(json.loads(json.dumps(badan)))
        j = self.baki.pop(0)
        if isinstance(j, Exception):
            raise j
        return j


def tanya(*jawapan, soalan="Untung jual nasi lemak?", sejarah=(), nama="opus"):
    m, calls = Minta(*jawapan), []
    return kuasa.jawab(m, nama, soalan, list(sejarah), "tiada", ROWS, T0, claude.HARGA, calls), m, calls


class TestGelung(unittest.TestCase):
    def test_cari_kira_jawab(self):
        r, m, calls = tanya(
            balas(teks("Saya cari dahulu."), alat("cari_data", kata="nasi lemak", jenis="harga jual")),
            balas(alat("kira", andaian=[{"nama": "kos", "label": "Kos sebungkus", "nilai": 2, "unit": "RM"}, {"nama": "bungkus", "nilai": 80, "unit": "sehari"}, {"nama": "hari", "nilai": 26, "unit": "sebulan"}], langkah=[{"nama": "untung", "kira": "(3.68 - kos) * bungkus * hari", "unit": "RM"}])),
            balas(teks("Untung kasar kira-kira RM3,494 sebulan. Ini guna andaian kos RM2 sebungkus.\nPurata harga RM3.68.\nBerapa kos awak?\n\nGUNA: d1, d99")))
        self.assertTrue(r["text"].startswith("Untung kasar") and r["text"].endswith("Berapa kos awak?"))
        self.assertEqual(len(r["figures"]), 1)
        self.assertTrue(all(r["figures"][0][k] for k in ("value", "source", "status", "item")))
        self.assertEqual([b["a"][0] for b in r["work"] if b["k"] == "andaian"], ["Kos sebungkus: RM2", "bungkus: 80 sehari", "hari: 26 sebulan"])
        self.assertEqual(r["work"][-1]["a"][0], "Opus 5.6")
        self.assertEqual((len(calls), len(m.badan)), (3, 3))
        hasil = json.loads(m.badan[1]["messages"][-1]["content"][0]["content"])
        self.assertIn("RM3.68 per pinggan", [h["nilai"] for h in hasil["hasil"]])
        self.assertIn("3494.40", m.badan[2]["messages"][-1]["content"][0]["content"])

    def test_nombor_tanpa_asal_ditolak_oleh_alat_kira(self):
        k = kuasa.Kerja(ROWS, set())
        h, gagal = k.guna("kira", {"langkah": [{"nama": "x", "kira": "4321 * 2", "unit": "RM"}]})
        self.assertTrue(gagal and "4321" in h)
        for jahat in ("__import__('os')", "9**9**9", "(1).real", "kos * 2", "1/0", "x" * 400, "[1,2]"):
            self.assertTrue(k.guna("kira", {"langkah": [{"nama": "x", "kira": jahat, "unit": "RM"}]})[1], jahat)
        self.assertTrue(k.guna("padam_semua", {})[1] and k.guna("kira", None)[1])

    def test_angka_direka_dibetulkan_dua_kali_kemudian_dibuang(self):
        r, m, _ = tanya(balas(teks("Pasaran bernilai RM9.7 bilion. Cuba dahulu di satu tempat.")), *[balas(teks("Pasaran bernilai RM9.7 bilion. Cuba dahulu di satu tempat. Setuju?"))] * 2)
        self.assertEqual(r["text"], "Cuba dahulu di satu tempat. Setuju?")
        self.assertIn("RM9.7 bilion", m.badan[1]["messages"][-1]["content"])
        self.assertEqual(len(m.badan), 3)
        self.assertIn("peluang terakhir", m.badan[2]["messages"][-1]["content"])  # model diberi peluang menyambung semula ayat yang tinggal

    def test_seratus_ringgit_disemak_seperti_angka_lain(self):
        """Pepijat dalam ujian spaghetti Faz 2026-12-26: RM100 elektrik dan gas hilang daripada senarai andaian kerana 100 dianggap penukar unit."""
        k = kuasa.Kerja(ROWS, set())
        ayat = "Elektrik dan gas RM100 sebulan."
        self.assertEqual(k.semak(ayat)[1], [ayat])
        self.assertEqual(k.semak("Habis 100% sebelum tengah hari.")[1], [])
        jual = {"nama": "jual", "label": "Jualan", "nilai": 1311, "unit": "RM sebulan"}
        self.assertTrue(k.guna("kira", {"andaian": [jual], "langkah": [{"nama": "untung", "kira": "jual - 100", "unit": "RM"}]})[1])
        _, gagal = k.guna("kira", {"andaian": [jual, {"nama": "gas", "label": "Elektrik dan gas", "nilai": 100, "unit": "RM sebulan"}, {"nama": "gram", "label": "Gram", "nilai": 100, "unit": "g"}],
                                   "langkah": [{"nama": "untung", "kira": "(jual - gas) * gram / 100 * (1 - 0)", "unit": "RM"}]})
        self.assertFalse(gagal)
        self.assertEqual(k.senarai_andaian(), ["Jualan: RM1,311 sebulan", "Elektrik dan gas: RM100 sebulan"])
        self.assertEqual(k.semak("Saya anggap elektrik dan gas RM100 sebulan.")[1], [])

    def test_jumlah_daripada_andaian_tidak_hilang(self):
        """Ujian spaghetti Faz 2026-12-26: dia bertanya modal, agent mengira RM194 tetapi jawapan akhir tiada jumlah."""
        kiraan = balas(alat("kira", andaian=[{"nama": "bahan", "label": "Bahan sebungkus", "nilai": 1.7, "unit": "RM"}, {"nama": "bekas", "label": "Bekas", "nilai": 0.5, "unit": "RM"}, {"nama": "alatan", "label": "Peralatan", "nilai": 150, "unit": "RM"}, {"nama": "bungkus", "label": "Bungkus", "nilai": 20, "unit": "bungkus"}],
                            langkah=[{"nama": "modal", "kira": "bungkus * (bahan + bekas) + alatan", "unit": "RM"}]))
        # tanpa jumlah: diminta sekali, kemudian jawapan diterima
        r, m, _ = tanya(kiraan, balas(teks("Kos bahan awak perlu kira sendiri.")), balas(teks("Modal ujian kira-kira RM194. Ini guna andaian bahan RM1.70 sebungkus.")), soalan="Berapa modal untuk jual spaghetti?")
        self.assertTrue(r["text"].startswith("Modal ujian kira-kira RM194."))
        self.assertIn("mulakan dengan jumlah", m.badan[2]["messages"][-1]["content"])
        r, m, _ = tanya(kiraan, *[balas(teks("Mula kecil dahulu."))] * 2, soalan="Berapa modal?")
        self.assertEqual((r["text"], len(m.badan)), ("Anggaran modal: RM194 (andaian).\n\nMula kecil dahulu.", 3))  # model tertinggal dua kali: kod meletakkan jumlahnya
        r, m, _ = tanya(kiraan, balas(teks("Mula kecil dahulu.")), soalan="Boleh jadi ke idea ini?")
        self.assertEqual(len(m.badan), 2)
        # andaian yang tidak disebut selepas dua peluang ditandakan oleh kod; angka tanpa asal tetap dibuang
        degil = balas(teks("Modal RM194, dengan bahan RM1.70 sebungkus. Pasaran RM9.7 bilion. Mula kecil."))
        r, m, _ = tanya(kiraan, *[degil] * 3, soalan="Berapa modal?")
        self.assertEqual(r["text"], "Modal RM194, dengan bahan RM1.70 sebungkus (andaian). Mula kecil.")
        r, m, _ = tanya(kiraan, *[balas(teks("You need the RM194, with RM1.70 of food."))] * 3, soalan="How much capital?")
        self.assertEqual(r["text"], "You need the RM194, with RM1.70 of food (assumption).")

    def test_watak_ada_dan_tidak_mendakwa_kesedaran(self):
        """Faz 2026-12-27: satu watak bagi semua model (dokumen 13 bahagian 4a). Ia menggantikan arahan lama, jadi arahan tidak bertambah panjang."""
        watak = kuasa.PROMPT.split("WATAK\n")[1].split("SKOP\n")[0]
        for sifat in ("Teliti", "Amalan terbaik", "Pelaksana", "Perunding", "Strategik"):
            self.assertIn("- %s: " % sifat, watak)
        self.assertIn("jangan mendakwa ada pengalaman bekerja, perasaan atau kesedaran", watak)
        self.assertLessEqual(len(kuasa.PROMPT), 11606)

    def test_sumber_kekal_walaupun_nama_laman_tidak_disebut(self):
        """Faz 2026-12-26: jawapan ialah satu kesimpulan tanpa nama laman, tetapi sumbernya masih ada di belakang butang."""
        self.assertIn("SATU JAWAPAN AKHIR", kuasa.PROMPT)
        r, _, _ = tanya(balas(teks("Ada peniaga yang jual serendah RM4.50.", ("https://www.contoh-resipi.my/a", "Jual spaghetti", "jual RM4.50 sahaja"))))
        self.assertEqual(r["text"], "Ada peniaga yang jual serendah RM4.50 (anggaran).")  # laman tanpa tarikh berstatus Anggaran (Faz 2026-12-27)
        self.assertEqual([b["a"][2] for b in r["work"] if b["k"] == "web"], ["contoh-resipi.my"])

    def test_nasi_lemak_rugi_disebut_rugi(self):
        """Ujian Faz 2026-12-27: kos RM4.07, harga RM3 hingga RM3.50, tetapi jawapan berkata "untung hampir tiada"."""
        k = kuasa.Kerja(ROWS, {Decimal("3"), Decimal("3.5")})
        a = {"produk_harga": "nasi lemak biasa", "produk_kos": "nasi lemak ayam", "harga": 3, "harga_tinggi": 3.5, "kos_seunit": 4.07}
        self.assertTrue(k.guna("kira_untung", a)[1])  # kos tanpa asal ditolak
        teks_alat, gagal = k.guna("kira_untung", dict(a, andaian=["kos_seunit"]))
        h = json.loads(teks_alat)
        self.assertFalse(gagal)
        self.assertEqual([x["keputusan"] for x in h["hasil"]], ["RUGI RM1.07 seunit", "RUGI RM0.57 seunit"])
        self.assertIn("barangnya berbeza", h["amaran"])
        self.assertEqual(k.senarai_andaian(), ["Kos seunit: RM4.07"])
        salah = "Kalau awak jual pada RM3.50, untung hampir tiada."
        self.assertIn("ini RUGI", " ".join(k.audit("Boleh untung?", salah)))
        self.assertEqual(k.audit("Boleh untung?", "Pada RM3.50, awak rugi RM0.57 sebungkus."), [])
        r, m, _ = tanya(balas(alat("kira_untung", **dict(a, andaian=["kos_seunit"]))), balas(teks("Saya anggap kos RM4.07. " + salah + " Setuju?")), balas(teks("Saya anggap kos RM4.07. Pada RM3.50 awak rugi RM0.57 sebungkus. Setuju?")), soalan="Boleh untung pada harga RM3 hingga RM3.50?")
        self.assertIn("ini RUGI", m.badan[2]["messages"][-1]["content"])
        self.assertIn("rugi RM0.57", r["text"])

    def test_kira_untung_sebulan_dan_pulang_modal(self):
        k = kuasa.Kerja(ROWS, set())
        nilai = {"harga": 6, "kos_seunit": 3.5, "kos_tetap_sebulan": 300, "unit_sebulan": 200, "unit_sebulan_lemah": 80, "modal": 400}
        h = json.loads(k.guna("kira_untung", dict(nilai, produk_harga="burger", produk_kos="burger", andaian=list(nilai)))[0])
        self.assertNotIn("amaran", h)
        x = h["hasil"][0]
        self.assertEqual((x["keputusan"], x["margin_peratus"], x["unit_untuk_tutup_kos_tetap_sebulan"]), ("UNTUNG RM2.50 seunit", "41.7", 120))
        self.assertEqual(x["keadaan_biasa"], {"sebulan": "UNTUNG RM200.00", "bulan_untuk_pulang_modal": "2.0"})
        self.assertEqual(x["keadaan_lemah"], {"sebulan": "RUGI RM100.00", "bulan_modal_bertahan": "4.0"})
        for jahat in ({"harga": -1}, {"harga": None}, {"harga": "x"}):
            self.assertTrue(k.guna("kira_untung", {**nilai, "produk_harga": "a", "produk_kos": "a", "andaian": list(nilai), **jahat})[1])

    def test_data_tudung_didahulukan_daripada_baju_kurung(self):
        k = kuasa.Kerja(ROWS, set())
        perkara = [x["perkara"] for x in k.cari_data({"kata": "modal jual tudung"})["hasil"]]
        self.assertTrue(all("tudung" in p.lower() for p in perkara[:5]), perkara[:5])
        self.assertTrue(any("ejen jualan semula tudung" in p for p in perkara))

    def test_audit_akhir(self):
        k = kuasa.Kerja(ROWS, set())
        for ayat in ("Anggaran blog vendor ialah tinggi.", "Dalam sampel senarai tudung baharu yang saya semak, harganya rendah.", "Ada peniaga di Lemon8 yang jual murah.", "Tiada data dalam sistem."):
            self.assertEqual(len(k.audit("Okay ke?", ayat)), 1, ayat)
        for ayat in ("Harga tudung bermula rendah.", "Jual melalui GrabFood atau Shopee.", "Buat senarai harga pesaing awak."):
            self.assertEqual(k.audit("Okay ke?", ayat), [], ayat)
        self.assertEqual(k.audit("Dari mana awak dapat harga itu?", "Menurut artikel berita April 2025."), [])
        self.assertEqual(len(k.audit("Okay ke?", "Jenis apa? Beli borong?")), 1)
        self.assertEqual(len(k.audit("Okay ke?", "Harga RM5 dan kos RM3 memberi untung.")), 1)

    def test_tahun_dan_anggaran_ditanda(self):
        """Faz 2026-12-27: jawapan nasi tomato menulis harga 2024 dan angka anggaran seperti fakta semasa."""
        k = kuasa.Kerja(ROWS, {Decimal("3000")})
        k.sebut = set()
        k.data = {"d1": {"value": "RM3.68 per pinggan", "data_year_month": "2024", "item": "Harga purata nasi lemak, kebangsaan (DOSM, 2024)"}, "d2": {"value": "RM3 hingga RM3.5 per hidangan", "data_year_month": "2025-04", "item": "Harga nasi lemak biasa, peniaga di TTDI Kuala Lumpur"},
                  "d3": {"value": "RM7.50 per kg", "data_year_month": "2026-12", "item": "Tomato, harga borong"}, "d4": {"value": "RM7.50 per kg", "data_year_month": "2025-01", "item": "Santan segar"}}
        k.wang_web = {Decimal("3000"): {"https://contoh.my/a"}}
        ids = ["d1", "d2", "d3", "d4"]
        self.assertEqual(k.tanda_umur("Seorang penjual mula dengan RM3,000.\n\u2022 Harga jual nasi lemak RM3 hingga RM3.50, dan purata RM3.68.\nTomato RM7.50. Purata itu RM3.68.", ids),
                         "Seorang penjual mula dengan RM3,000 (anggaran).\n\u2022 Harga jual nasi lemak RM3 hingga RM3.50 (data 2025), dan purata RM3.68 (data 2024).\nTomato RM7.50. Purata itu RM3.68.")
        self.assertEqual(k.tanda_umur("Nasi lemak purata RM3.68 sepinggan, jadi masih ada ruang untuk RM1 lagi.", ids), "Nasi lemak purata RM3.68 sepinggan (data 2024), jadi masih ada ruang untuk RM1 lagi.")
        for sudah in ("Purata RM3.68 pada 2024.", "Kira-kira RM3,000 untuk mula.", "Tiada harga di sini."):
            self.assertEqual(k.tanda_umur(sudah, ids), sudah)
        self.assertEqual(k.tanda_umur("The average nasi lemak is RM3.68.", ids), "The average nasi lemak is RM3.68 (2024 data).")
        k.anggap = {Decimal("3.68")}  # harga data yang dimasukkan ke dalam kiraan sebagai andaian tetap ditanda
        self.assertEqual(k.tanda_umur("Nasi lemak biasa dijual. Purata RM3.68.", ids), "Nasi lemak biasa dijual. Purata RM3.68 (data 2024).")
        k.cerita = "Berapa untung jual nasi lemak?"
        self.assertEqual(k.tanda_umur("Purata RM3.68 sepinggan.", ids), "Purata RM3.68 sepinggan (data 2024).")
        k.cerita = "Bandingkan nasi lemak dengan nasi tomato"
        self.assertEqual(k.tanda_umur("Purata RM3.68 sepinggan.", ids), "Purata RM3.68 sepinggan.")
        k.cerita = ""
        # keputusan "5 pengguna" Faz: harga yang kebetulan sama dengan data nasi lemak tidak boleh mendapat tahunnya
        k.anggap, k.andaian = {Decimal("3.5")}, {"beras": ("Beras", Decimal("3.5"), "RM sekg")}
        for bukan in ("Beras RM3.50 sekilo untuk nasi lemak.", "Untuk nasi lemak, beras RM3.50 dan santan.", "Baki bajet RM3 sahaja.", "Tomato RM7.50 sekilo.", "Nasi lemak laris. Harga jual nasi tomato RM3.50."):
            self.assertEqual(k.tanda_umur(bukan, ids), bukan)
        k.andaian = {}
        k.sebut = {Decimal("3.68")}  # pengguna sendiri menyebutnya: asalnya tidak pasti
        self.assertEqual(k.tanda_umur("Harga awak RM3.68.", ids), "Harga awak RM3.68.")

    def test_soalan_dalam_perenggan_sendiri(self):
        panjang = "Nasi lemak mudah diterima ramai, tetapi pasarannya padat, jadi kelebihan awak perlu jelas dari segi rasa."
        self.assertEqual(kuasa.soalan_sendiri(panjang + " Awak nak mula dari gerai, atau dari rumah?"), panjang + "\n\nAwak nak mula dari gerai, atau dari rumah?")
        for sama in ("Hai! Nak jual apa?", panjang, "Satu.\n\nNak saya kira?", "\u2022 " + panjang + " Betul?"):
            self.assertEqual(kuasa.soalan_sendiri(sama), sama)

    def test_satu_perkara_untuk_disemak(self):
        k = kuasa.Kerja(ROWS, set())
        banyak = "Pergi ke pasar, dan catat harga sekilo santan, sekilo tomato, sekilo beras basmati dan sebotol minyak sapi."
        self.assertEqual(k.audit("Okay ke?", banyak), [kuasa.AUDIT_SATU])
        self.assertEqual(k.audit("Ajar saya buat kajian lapangan", banyak), [])
        for baik in ("Semak harga ayam, dan beritahu saya.", "Catat harga beras basmati di tiga gerai, kemudian taip di sini."):
            self.assertEqual(k.audit("Okay ke?", baik), [], baik)

    def test_banding_modal_mesti_ada_dua_jumlah(self):
        from app import kunci
        soalan = "Bandingkan modal buka nasi lemak dengan nasi tomato?"
        self.assertEqual(kunci.kenal(soalan), ["banding_modal"])
        self.assertEqual(kunci.kenal("Saya ada modal RM400 dengan gerai"), [])
        kiraan = alat("banding_modal", pilihan=[{"nama": "nasi lemak", "barang": [{"label": "Peralatan", "jumlah": 400}, {"label": "Santan", "kuantiti": 1.5, "harga_seunit": 19, "unit": "kg"}]},
                                                {"nama": "nasi tomato", "barang": [{"label": "Peralatan", "jumlah": 400}, {"label": "Tomato", "kuantiti": 2.4, "harga_seunit": 8, "unit": "kg"}]}])
        baik = "Dengan andaian saya, modal nasi lemak sekitar RM430 dan nasi tomato RM420, jadi hampir sama. Pilih nasi lemak jika awak mahu jual waktu pagi, dan nasi tomato jika awak ada tempahan. Satu idea: jual kedua-duanya pada hari berlainan."
        r, m, _ = tanya(balas(teks("Belum ada data modal nasi tomato.")), balas(kiraan), balas(teks(baik)), soalan=soalan)
        self.assertIn("kedua-dua pilihan", m.badan[1]["messages"][-1]["content"])
        self.assertEqual(r["text"], baik)
        h = json.loads(m.badan[2]["messages"][-1]["content"][0]["content"])
        self.assertEqual((h["jumlah_dibundarkan"], h["beza"]), ({"nasi lemak": "RM430", "nasi tomato": "RM420"}, "RM9"))
        self.assertIn("HAMPIR SAMA", h["kesimpulan"])
        self.assertTrue(h["bahagian_terbesar"].startswith("Peralatan"))
        self.assertTrue(h["punca_beza"][0].startswith("Santan"))
        self.assertIn("Santan: RM19 sekg", [b["a"][0].replace("Andaian: ", "") for b in r["work"] if b["k"] == "andaian"])
        k = kuasa.Kerja(ROWS, set())
        k.banding = {"kecil": True, "besar": "peralatan"}  # tanpa nama pilihan: minat tidak dikenal, jadi syarat dan idea wajib
        self.assertEqual(kunci.semak(["banding_modal"], k, baik + " Modal paling besar ialah peralatan.", True), [])
        self.assertEqual(len(kunci.semak(["banding_modal"], k, baik + " Bahan yang paling mengubah jumlah ini ialah santan.", True)), 1)
        self.assertEqual(len(kunci.semak(["banding_modal"], k, "Andaian: RM590 lawan RM600.", True)), 3)
        for salah in ([{"nama": "a", "barang": []}], [{"nama": "a", "barang": [{"label": "x"}]}, {"nama": "b", "barang": [{"label": "x", "jumlah": 1}]}], [{"nama": "a", "barang": [{"label": "x", "jumlah": 1}]}] * 2):
            self.assertTrue(k.guna("banding_modal", {"pilihan": salah})[1], salah)

    def test_banding_ikut_apa_yang_dia_sudah_ada(self):
        """Faz 2026-12-27, ujian "5 pengguna": peralatan yang sudah ada dikira lagi, asas bertukar-tukar, dan orang yang sama mendapat pemenang berbeza."""
        from app import kunci
        for ada in ("Dapur dan periuk besar sudah ada", "Saya dah ada gerai nasi lemak di Kajang", "Sudah ada: periuk, meja", "I already have a stall"):
            self.assertTrue(kunci.punya(ada), ada)
        for belum in ("Peralatan belum ada", "Saya pelajar, bajet RM300", "Sudah ada pelanggan, peralatan belum"):
            self.assertFalse(kunci.punya(belum), belum)
        k = kuasa.Kerja(ROWS, set())
        k.cerita = "Saya dah ada gerai nasi lemak di Kajang. Bandingkan modal nasi lemak dengan nasi tomato?"
        pilihan = lambda alat_: [{"nama": n, "barang": [{"label": "Peralatan", "jumlah": alat_}, {"label": "Bahan", "jumlah": b}]} for n, b in (("nasi lemak", 100), ("nasi tomato", 102))]
        self.assertIn("sudah memiliki", k.guna("banding_modal", {"pilihan": pilihan(400), "unit_pusingan": 30})[0])
        self.assertIn("mesti 30", k.guna("banding_modal", {"pilihan": pilihan(0), "unit_pusingan": 50})[0])
        self.assertFalse(k.guna("banding_modal", {"pilihan": pilihan(0), "unit_pusingan": 30})[1])
        self.assertTrue(kunci.minat(k))
        baik = "Untuk 30 bungkus, andaian saya nasi lemak RM100 dan nasi tomato RM102, hampir sama. Saya condong kepada nasi lemak. Satu idea: jual nasi tomato pada hari Jumaat."
        self.assertEqual(kunci.semak(["banding_modal"], k, baik, True), [])
        self.assertEqual(len(kunci.semak(["banding_modal"], k, baik + " Awak sudah ada periuk besar?", True)), 1)
        k.cerita = "Bandingkan modal nasi lemak dengan nasi tomato untuk 50 bungkus?"
        self.assertFalse(kunci.minat(k))
        self.assertEqual(len(kunci.semak(["banding_modal"], k, baik, True)), 1)  # pemenang diumumkan tanpa sebab
        self.assertFalse(k.guna("banding_modal", {"pilihan": pilihan(400), "unit_pusingan": 50})[1])

    def test_sen_dibundar_dan_rugi_disebut(self):
        k = kuasa.Kerja(ROWS, set())
        k.hasil, k.asal = {Decimal("265.50"), Decimal("31.50"), Decimal("3.92")}, {Decimal("42.90")}
        self.assertEqual(k.bundar("Jumlah RM265.50, sayur RM31.50, kos RM3.92, minyak RM42.90."), "Jumlah RM266, sayur RM32, kos RM3.92, minyak RM42.90.")
        rendah = "Kos RM3.92 sebungkus. Harga pasaran RM3 hingga RM3.50."
        self.assertEqual(k.audit("Okay ke?", rendah), [kuasa.AUDIT_BAWAH_KOS % ("3.50", "3.92")])
        for baik in (rendah + " Itu rugi.", "Kos RM2.50 sebungkus. Harga pasaran RM3 hingga RM3.50.", "Kos bahan RM150. Harga jual RM5."):
            self.assertEqual(k.audit("Okay ke?", baik), [], baik)

    def test_baris_fikiran_daripada_kerja_sebenar(self):
        k = kuasa.Kerja(ROWS, set())
        self.assertIsNone(k.fikiran(3))  # borak biasa: tiada baris
        k.cari_data({"kata": "nasi lemak"})
        self.assertEqual(k.fikiran(9), {"k": "fikir", "t": kuasa.F_DATA, "a": [], "saat": 9})
        k.guna("kira_untung", {"produk_harga": "a", "produk_kos": "a", "harga": 5, "kos_seunit": 3, "andaian": ["harga", "kos_seunit"]})
        self.assertEqual(k.fikiran(9)["t"], kuasa.F_UNTUNG)
        satu = lambda n: {"nama": n, "barang": [{"label": "Bahan", "jumlah": 100}]}
        k.guna("banding_modal", {"pilihan": [satu("Nasi lemak"), satu("Nasi tomato")]})
        self.assertEqual((k.fikiran(9)["t"], k.fikiran(9)["a"]), (kuasa.F_BANDING, ["nasi lemak", "nasi tomato"]))
        k.guna("banding_modal", {"pilihan": [satu("a"), satu("b"), satu("c")]})
        self.assertEqual((k.fikiran(9)["t"], k.fikiran(9)["a"]), (kuasa.F_BANDING_BANYAK, [3]))
        r, _, _ = tanya(balas(teks("Hai! Awak nak jual apa?")), soalan="Hai")
        self.assertFalse([b for b in r["work"] if b["k"] == "fikir"])

    def test_semak_diri_hanya_untuk_kerja_dan_tanpa_panggilan_tambahan(self):
        """Metacognition (Faz 2026-12-27): dalam panggilan yang sama, tidak untuk borak, dan keyakinan tidak ditulis sebagai peratus."""
        baik = "Mulakan dengan tapak kecil di taman, sebab risikonya rendah."
        r, m, _ = tanya(balas(teks(baik)), soalan="Rancang cara mula jual kek batik di taman perumahan")
        self.assertIn("SEMAK DIRI", m.badan[0]["messages"][-1]["content"])
        self.assertEqual((len(m.badan), r["text"]), (1, baik))
        for soalan in ("Hai", "Penyata untung rugi burger, harga RM8, kos RM5, 200 biji sebulan"):
            _, m, _ = tanya(*[balas(teks("Baik."))] * 4, soalan=soalan)
            self.assertNotIn("SEMAK DIRI", json.dumps(m.badan[0]["messages"], ensure_ascii=False), soalan)
        k = kuasa.Kerja(ROWS, {Decimal("85")})
        self.assertEqual(k.semak("Saya 85% yakin tentang ini. Saya kurang pasti tentang harga beras.")[0], "Saya kurang pasti tentang harga beras.")

    def test_banding_tiga_cara_jual(self):
        """Ujian Faz 2026-12-27 (Haiku, cara Banding, kedai nasi lemak di Petaling Jaya)."""
        k = kuasa.Kerja(ROWS, set())
        ragu = "Saya kurang pasti tentang kos sewa tapak di PJ; jika tapak itu lebih mahal daripada yang awak sanggup bayar, pilihan gerai kekal lebih sesuai."
        self.assertEqual(k.buang_ragu_kosong("Mula dengan gerai.\n\n" + ragu + "\n\nAwak ada kawasan?"), "Mula dengan gerai.\n\nAwak ada kawasan?")
        for baik in ("Saya kurang pasti tentang harga beras; jika ia naik, pilihan ini boleh berubah.", "Saya kurang pasti tentang sewa. Kalau ia melebihi RM500, pilih tempahan.", "Pilihan saya kekal gerai pagi."):
            self.assertEqual(k.buang_ragu_kosong(baik), baik)
        self.assertEqual(k.audit("Okay ke?", "Modalnya rendah, tiada sewa tetap. Semak sewa tapak di majlis perbandaran."), [kuasa.AUDIT_SEWA])
        self.assertEqual(k.audit("Okay ke?", "Dari rumah tiada sewa. Mulakan dengan tempahan."), [])
        kabur = "Gerai pagi\n\u2022 Modal: rendah, tanpa sewa kedai penuh.\nKedai\n\u2022 Modal: tinggi, dan sewa tetap perlu dibayar."
        self.assertEqual(k.audit("Okay ke?", kabur, cara="banding"), [kuasa.AUDIT_MODAL_RM])
        self.assertEqual(k.audit("Okay ke?", kabur), [])  # Auto tidak disentuh
        self.assertEqual(k.audit("Okay ke?", "\u2022 Modal: rendah, sekitar RM400 (andaian).\n\u2022 Modal: tinggi, sekitar RM9,000 (andaian).", cara="banding"), [])
        k.cari_data({"kata": "nasi lemak"})
        self.assertEqual((k.fikiran(9, "banding")["t"], k.fikiran(9)["t"]), (kuasa.F_PILIHAN, kuasa.F_DATA))

    def test_lesen_industri_yang_sama_turut_dijumpai(self):
        """Faz 2026-12-27: wangian ialah kategori dalam Kecantikan, dan snek dalam Makanan dan minuman."""
        k = kuasa.Kerja(ROWS, set())
        k.cari_data({"kata": "minyak wangi"})
        self.assertIn("beauty", {r["industri"] for r in k.baris.values()})
        k = kuasa.Kerja(ROWS, set())
        k.cari_data({"kata": "kerepek"})
        self.assertTrue(k.baris and {(r["industri"], r["jenis_kos"]) for r in k.baris.values()} == {("fnb", "lesen")})

    def test_sudut_ikut_orang_dan_konsisten(self):
        self.assertEqual([kemahiran.sudut(t) for t in ("Saya kerja tetap, free hujung minggu", "Ada anak kecil dan takut rugi", "Bajet RM300, nak jimat", "Dah ada gerai, ramai pesaing", "Nasi lemak atau nasi tomato?")],
                         ["masa", "risiko", "duit", "menang", ""])
        _, m, _ = tanya(balas(teks("Baik.")), soalan="Bandingkan jual kek dengan biskut, saya kerja tetap", sejarah=[{"role": "user", "text": "Hai"}, {"role": "assistant", "text": "Kek mudah dijual kepada jiran."}])
        q = m.badan[0]["messages"][-1]["content"]
        self.assertIn("MASA DAN TENAGA", q)
        self.assertIn("IDEA SEGAR", q)
        self.assertIn("Kek mudah dijual kepada jiran.", q)
        _, m, _ = tanya(*[balas(teks("Baik."))] * 4, soalan="Penyata untung rugi burger, harga RM8, kos RM5, 200 biji sebulan")
        self.assertNotIn("SUDUT JAWAPAN", m.badan[0]["messages"][-1]["content"])

    def test_kad_kemahiran(self):
        self.assertEqual(kemahiran.pilih("Hai"), [])
        self.assertIn("pelanggan", kemahiran.pilih("Saya nak jual tudung online, ok ke?"))
        self.assertIn("wang", kemahiran.pilih("Saya nak buka kedai nasi lemak, modal rm400."))
        self.assertIn("wang", kemahiran.pilih("10 bungkus", "Berapa modal saya perlukan?"))
        self.assertEqual(kemahiran.pilih("Yang mana lagi bagus?", cara="fikir")[0], "fikir")
        self.assertEqual(kemahiran.pilih("Berapa modal?", cara="ringkas"), [])
        self.assertEqual(kemahiran.pilih("Buatkan poster burger")[0], "poster")
        self.assertLessEqual(max(len(kemahiran.pilih(" ".join(v[0] for v in kemahiran.KAD.values()), cara=c)) for c in kuasa.CARA), kemahiran.MAKS)
        semua = " ".join(v[1] for v in kemahiran.KAD.values())
        for undang in ("Akta", "KPDN", "JAKIM", "notis", "Peraturan"):  # menunggu peguam
            self.assertNotIn(undang, semua)
        _, m, _ = tanya(*[balas(teks("Baik. Setuju?"))] * 2, soalan="Berapa modal jual tudung online?")
        self.assertIn("KEMAHIRAN UNTUK SOALAN INI", m.badan[0]["messages"][-1]["content"])
        self.assertEqual(m.badan[0]["system"], kuasa.PROMPT)

    def test_ringkasan_perbualan_lama(self):
        m = Minta(balas(teks("Baik. Setuju?")))
        kuasa.jawab(m, "haiku", "Sambung yang lepas", [], "tiada", ROWS, T0, claude.HARGA, [], lalu="Dia mahu jual kek batik.")
        self.assertIn("RINGKASAN PERBUALAN LAMA (dia minta ia dipakai): Dia mahu jual kek batik.", m.badan[0]["messages"][0]["content"])

    def test_titik_perubahan_daripada_berborak_kepada_kerja(self):
        """Faz 2026-12-27: ayat umum dibalas dengan berborak, bukan analisis penuh 56 saat."""
        tawar = [{"role": "user", "text": "Dari rumah"}, {"role": "assistant", "text": "Saya dah nampak gambarannya. Nak saya kira modal dan untungnya?"}]
        tanya_biasa = [{"role": "user", "text": "Hai"}, {"role": "assistant", "text": "Awak nak jual di mana?"}]
        for soalan, lama, jangka in (("Saya nak buka kedai nasi lemak, modal RM400", [], "sembang"), ("Saya nak jual tudung online, okay ke?", [], "sembang"), ("Yang mana lagi bagus?", [], "sembang"), ("Kicap pedas", tanya_biasa, "sembang"),
                                     ("Ya", tanya_biasa, "sembang"), ("Kira-kira macam tu lah", [], "sembang"), ("Ya", tawar, "kerja"), ("okay boleh", tawar, "kerja"), ("Belum lagi", tawar, "sembang"), ("Boleh saya tahu macam mana orang lain biasa mula jual benda ni", tawar, "sembang"),
                                     ("Saya jual burger RM6, kos RM3.50, sewa tapak RM300 sebulan. Berapa perlu jual untuk balik modal?", [], "kerja"), ("Bandingkan rumah dengan gerai", [], "kerja"), ("Buatkan poster burger", [], "kerja"), ("How much capital do I need?", [], "kerja")):
            self.assertEqual(kuasa.peringkat(soalan, lama), jangka, soalan)
        for c in ("fikir", "kira", "banding"):
            self.assertEqual(kuasa.peringkat("Hai", [], c), "kerja")

    def test_sembang_tiada_alat_berat_dan_boleh_bertukar(self):
        soalan = "Saya nak buka kedai nasi lemak, modal RM400"
        r, m, _ = tanya(balas(teks("RM400 boleh untuk mula kecil dari rumah. Awak nak kedai, atau okay mula dengan tempahan?")), soalan=soalan)
        self.assertEqual([t["name"] for t in m.badan[0]["tools"]], ["cari_data", "data_kawasan", "catat_jualan", "hidupkan_skill", "mula_kerja"])
        akhir = m.badan[0]["messages"][-1]["content"]
        self.assertTrue("PERINGKAT: SEMBANG" in akhir and akhir.count("\n- ") == 1 and "jawapan kekal pendek" in akhir and "KEMAHIRAN UNTUK SOALAN INI" not in akhir and "CARIAN INTERNET" not in akhir)
        r, m, _ = tanya(balas(alat("mula_kerja", diminta="kiraan modal")), balas(teks("Baik. Setuju?")), soalan=soalan)
        self.assertTrue({"kira", "kira_untung", "web_search"} <= {t["name"] for t in m.badan[1]["tools"]})
        self.assertIn("KEMAHIRAN", m.badan[1]["messages"][-1]["content"][0]["content"])

    def test_detector_suis_dan_alert(self):
        """Faz 2026-12-27: agent ada banyak skill tetapi jarang memanggilnya."""
        kena = lambda s, j: bool(set(kemahiran.pilih(s)) & set(j.split()))
        self.assertGreaterEqual(sum(kena(s, j) for s, j in soalan_skill.BIASA), 36)
        self.assertGreaterEqual(sum(kena(s, j) or kemahiran.perlu_alert(s) for s, j in soalan_skill.BAHARU), 45)
        for s in soalan_skill.KOSONG:
            self.assertEqual((kemahiran.pilih(s), kemahiran.perlu_alert(s)), ([], False), s)
        for s in soalan_skill.ALERT:
            self.assertTrue(kemahiran.perlu_alert(s), s)
            self.assertFalse(kemahiran.perlu_alert(s, cara="ringkas"))
        self.assertEqual(set(kemahiran.BILA), set(kemahiran.KAD))
        soalan, siap = soalan_skill.ALERT[1], balas(teks("Kita habiskan stok itu dahulu. Setuju?"))
        r, m, _ = tanya(balas(dict(alat("hidupkan_skill"), input={"nama": "kajian"})), siap, soalan=soalan)
        self.assertIn("ALERT (cuitan sistem", m.badan[0]["messages"][-1]["content"])
        self.assertIn("KAJIAN. Lima langkah", m.badan[1]["messages"][-1]["content"][0]["content"])
        self.assertIn("web_search", [t["name"] for t in m.badan[1]["tools"]])
        self.assertEqual(r["skill"], {"skill": {"kajian": "agent"}, "alert": "hidup"})
        self.assertEqual(tanya(siap, soalan=soalan)[0]["skill"], {"skill": {}, "alert": "tanya"})
        self.assertEqual(tanya(balas(teks("Kita habiskan stok itu dahulu.")), soalan=soalan)[0]["skill"]["alert"], "abai")
        r, m, _ = tanya(balas(dict(alat("hidupkan_skill"), input={"nama": "tiada"})), siap, soalan=soalan)
        self.assertTrue(m.badan[1]["messages"][-1]["content"][0]["is_error"])
        self.assertNotIn("skill", (r["text"] + json.dumps(r["work"])).lower())
        k = kuasa.Kerja(ROWS, set())
        k.skill = {"wang": "kod", "pelanggan": "kod", "mula": "kod"}
        self.assertIn('Panduan "mula" tidak lagi dipakai', k.hidupkan("kajian")[0])
        self.assertEqual([k.hidupkan(x)[1] for x in ("kajian", "iklan", "seo", "ukur", None)], [False, False, False, True, True])
        self.assertEqual(k.skill, {"kajian": "agent", "iklan": "agent", "seo": "agent"})
        _, m, _ = tanya(siap, soalan="Hai")
        self.assertFalse({"ALERT", "KEMAHIRAN"} & set(re.findall(r"[A-Z]+", m.badan[0]["messages"][-1]["content"])))

    def test_mendengar_cerita(self):
        """Faz 2026-12-27: dia bercerita tentang spaghetti pada 2013, tetapi agent terus bercakap tentang jualan."""
        for s in soalan_skill.CERITA:
            self.assertEqual(kemahiran.pilih(s), ["cerita"], s)
        for s in soalan_skill.BUKAN_CERITA:
            self.assertNotIn("cerita", kemahiran.pilih(s), s)
        s, bagus = soalan_skill.CERITA[0], "Spaghetti bolognese tahun 2013, lama juga itu. Apa jadi lepas itu?"
        self.assertEqual(kemahiran.butiran(s), {"spaghetti", "bolognese", "2013"})
        r, m, _ = tanya(balas(teks("Bidang ini luas. Apa hidangan yang awak yakin untuk dijual?")), balas(teks(bagus)), soalan=s)
        akhir = m.badan[0]["messages"][-1]["content"]
        self.assertTrue("MENDENGAR CERITA" in akhir and "Ayat terakhirnya tergantung" in akhir and "ALERT" not in akhir)
        self.assertTrue("spaghetti" in m.badan[1]["messages"][-1]["content"] and "belum menyebut jualan" in m.badan[1]["messages"][-1]["content"])
        self.assertEqual(r["text"], bagus)
        self.assertEqual(len(tanya(balas(teks(bagus)), soalan=s)[1].badan), 1)
        self.assertNotIn("tergantung", tanya(balas(teks("Kuih mak awak, seronok dengar. Kuih apa?")), soalan=soalan_skill.CERITA[1])[1].badan[0]["messages"][-1]["content"])
        self.assertEqual(set(kemahiran.PEMILIK), set(kemahiran.KAD))

    def test_sembang_terlalu_panjang_diringkaskan(self):
        panjang = " ".join(["kata"] * 150) + "."
        r, m, _ = tanya(balas(teks(panjang)), balas(teks("Pendek sahaja. Setuju?")), soalan="Saya nak buka kedai nasi lemak, modal RM400")
        self.assertEqual(r["text"], "Pendek sahaja. Setuju?")
        self.assertIn("masih berborak", m.badan[1]["messages"][-1]["content"])
        _, m, _ = tanya(balas(teks(panjang)), soalan="Senaraikan langkah buka kedai")
        self.assertEqual(len(m.badan), 1)

    def test_tidak_bertanya_tiga_kali_berturut(self):
        def lama(n):
            return [x for _ in range(n) for x in ({"role": "user", "text": "Ya"}, {"role": "assistant", "text": "Di mana?"})]
        for n, ada in ((1, False), (2, True)):
            _, m, _ = tanya(balas(teks("Baik.")), soalan="Dari rumah", sejarah=lama(n))
            self.assertEqual("bukan soalan lagi" in m.badan[0]["messages"][-1]["content"], ada)

    def test_had_carian_ikut_cara(self):
        for cara, soalan, had in (("auto", "Berapa harga spaghetti?", 1), ("ringkas", "Berapa harga spaghetti?", 1), ("auto", "Buat kajian penuh pasaran spaghetti", 3), ("auto", "Berapa kos kelengkapan dapur?", 1), ("fikir", "Nak jual spaghetti", 3), ("banding", "Spaghetti atau mi?", 3)):
            m = Minta(*[balas(teks("Baik. Setuju?"))] * 2)  # jawapan tanpa harga diminta sekali lagi (`app/kunci.py`)
            kuasa.jawab(m, "haiku", soalan, [], "tiada", ROWS, T0, claude.HARGA, [], cara=cara)
            self.assertEqual([t["max_uses"] for t in m.badan[0]["tools"] if t["name"] == "web_search"], [had], (cara, soalan))
            self.assertEqual("CARIAN INTERNET:" in m.badan[0]["messages"][-1]["content"], had == 1)

    def test_ringkasan_diminta_selepas_beberapa_mesej(self):
        def lama(*jawapan):
            return [x for j in jawapan for x in ({"role": "user", "text": "Ya"}, {"role": "assistant", "text": j})]
        self.assertFalse(kuasa.perlu_ringkasan(lama("a", "b")))
        self.assertTrue(kuasa.perlu_ringkasan(lama("a", "b", "c")))
        self.assertFalse(kuasa.perlu_ringkasan(lama("a", "b", "Setakat ini: spaghetti dari rumah.")))
        self.assertTrue(kuasa.perlu_ringkasan(lama("So far: spaghetti.", "b", "c", "d")))
        for cara, ada in (("auto", True), ("ringkas", False)):
            m = Minta(balas(teks("Baik. Setuju?")))
            kuasa.jawab(m, "haiku", "Ya", lama("a", "b", "c"), "tiada", ROWS, T0, claude.HARGA, [], cara=cara)
            self.assertEqual("RINGKASAN:" in m.badan[0]["messages"][-1]["content"], ada)

    def test_janji_dan_nasihat_terlarang_dibuang(self):
        k = kuasa.Kerja(ROWS, set())
        for ayat in ("Bisnes ini pasti untung.", "Beli saham syarikat itu."):
            self.assertEqual(k.semak(ayat)[1], [ayat])
        for ayat in ("Saya tidak boleh beri nasihat saham.", "Katakan awak jual pada RM5.", "Sasarkan 3 kedai dahulu."):
            self.assertEqual(k.semak(ayat)[1], [])

    def test_sumber_internet(self):
        r, _, calls = tanya(balas({"type": "web_search_tool_result", "content": [{"url": "https://www.bernama.com/a", "page_age": "December 1, 2026"}]},
                                  teks("Harga santan naik kepada RM18 sekilogram.", ("https://www.bernama.com/a", "Harga santan", "santan RM18 sekilogram"))),
                            )
        web = [b for b in r["work"] if b["k"] == "web"]
        self.assertEqual((len(web), web[0]["a"][4], r["text"]), (1, "Bersumber", "Harga santan naik kepada RM18 sekilogram."))

    def test_andaian_tidak_boleh_ditulis_sebagai_fakta(self):
        """Lubang yang ditemui dalam ujian Haiku Faz 2026-12-26: RM1.49 diisytiharkan andaian tetapi ditulis "mengikut harga bahan"."""
        k = kuasa.Kerja(ROWS, set())
        k.guna("kira", {"andaian": [{"nama": "bahan", "label": "Bahan", "nilai": 1.47, "unit": "RM"}, {"nama": "rosak", "label": "Tidak terjual", "nilai": 0.1, "unit": "peratus"}, {"nama": "seribu", "label": "Seribu", "nilai": 1000, "unit": "g"}],
                          "langkah": [{"nama": "kos", "kira": "bahan * 100", "unit": "RM"}]})
        fakta = "Mengikut harga bahan minggu lepas, kos bahan RM1.47 sepinggan."
        self.assertEqual(k.semak(fakta)[1], [fakta])
        self.assertEqual(k.semak("Saya anggap kos bahan RM1.47. Jumlahnya RM147.\nAndaian:\n\u2022 Bahan RM1.47\n\u2022 10% tidak terjual")[1], [])
        self.assertEqual(k.semak("Andaian:\n\u2022 Bahan RM1.47\nKos sebenar\n\u2022 Bahan RM1.47")[1], ["\u2022 Bahan RM1.47"])
        self.assertEqual(k.senarai_andaian(), ["Bahan: RM1.47", "Tidak terjual: 10%"])
        k.baca_web([teks("x", ("https://www.bernama.com/a", "T", "kos bahan RM1.47 sepinggan"))])
        self.assertEqual((k.semak(fakta)[1], k.senarai_andaian()), ([], ["Tidak terjual: 10%"]))

    def test_cara_tidak_melonggarkan_semakan_angka(self):
        for c in kuasa.CARA:
            m, buruk = Minta(*[balas(teks("Pasaran bernilai RM9.7 bilion. Cuba dahulu."))] * 3), []
            self.assertEqual(kuasa.jawab(m, "haiku", "Boleh untung?", [], "tiada", ROWS, T0, claude.HARGA, buruk, cara=c)["text"], "Cuba dahulu.", c)
            self.assertEqual(m.badan[0]["system"], kuasa.PROMPT)

    def test_sembang_biasa_tanpa_langkah_dan_sumber(self):
        r, m, _ = tanya(balas(teks("Boleh, tetapi bergantung pada berapa bungkus habis sehari. Awak sudah mula jual?\nGUNA: tiada")), soalan="Boleh untung ke jual nasi lemak?")
        self.assertEqual(([b["k"] for b in r["work"]], r["figures"], len(m.badan)), (["ujian"], [], 1))

    def test_langkah_tidak_berulang(self):
        r, _, _ = tanya(balas(alat("cari_data", kata="nasi lemak"), alat("cari_data", kata="telur ayam")), balas(alat("cari_data", kata="beras")), balas(teks("Siap. Setuju?")))
        cari = [b for b in r["work"] if b["t"].startswith("Cari data")]
        self.assertEqual(len(cari), 1)
        self.assertGreater(cari[0]["a"][0], 5)

    def test_kemajuan(self):
        for t in (kuasa.FIKIR, kuasa.DATA, kuasa.FIKIR, kuasa.DATA, kuasa.KIRA, kuasa.FIKIR):
            kuasa.maju("r1", t)
        self.assertEqual(kuasa.kemajuan("r1"), (kuasa.FIKIR, [kuasa.DATA, kuasa.KIRA]))
        kuasa.SEKARANG.pop("r1")
        self.assertEqual(kuasa.kemajuan("r1"), (kuasa.FIKIR, []))

    def test_salinan_ayat_sumber_dibuang(self):
        k, ayat = kuasa.Kerja(ROWS, set()), "satu dua tiga empat lima enam tujuh lapan sembilan sepuluh sebelas belas akhir"
        k.baca_web([teks("x", ("https://www.bernama.com/a", "T", ayat))])
        self.assertEqual((k.semak(ayat)[1], k.semak("Ringkasan saya sendiri.")[1]), ([ayat], []))

    def test_brek_satu_dolar(self):
        mahal = {"input_tokens": 100000, "output_tokens": 12000}  # USD 0.64 dengan Opus
        r, m, calls = tanya(balas(alat("cari_data", kata="nasi lemak"), guna=mahal), balas(teks("Mula kecil dahulu. Setuju?")))
        self.assertEqual(m.badan[1]["tool_choice"], {"type": "none"})
        self.assertEqual(m.badan[1]["max_tokens"], kuasa.KELUAR_AKHIR)
        self.assertEqual(sum(c[4] for c in calls), 640000 + 14000)

    def test_tiada_had_pusingan_untuk_semua_model(self):
        for nama in kuasa.MODEL:
            r, m, _ = tanya(*[balas(alat("cari_data", kata="nasi lemak"), guna={"input_tokens": 100, "output_tokens": 50}) for _ in range(60)], balas(teks("Siap. Setuju?")), nama=nama)
            self.assertEqual((len(m.badan), "tool_choice" in m.badan[-1], r["text"]), (61, False, "Siap. Setuju?"))

    def test_menjawab_sebelum_ingatan_model_penuh(self):
        _, m, _ = tanya(balas(alat("cari_data", kata="nasi lemak"), guna={"input_tokens": 175000, "output_tokens": 100}), balas(teks("Siap. Setuju?")), nama="haiku")
        self.assertEqual(m.badan[-1]["tool_choice"], {"type": "none"})

    def test_perbualan_lama_dihantar(self):
        _, m, _ = tanya(balas(teks("Baik. Teruskan?")), sejarah=[{"role": "assistant", "text": "yatim"}, {"role": "user", "text": "Hai"}, {"role": "assistant", "text": "Hai juga"}])
        self.assertEqual([x["role"] for x in m.badan[0]["messages"]], ["user", "assistant", "user"])
        self.assertNotIn("cache_control", str(m.badan[0]["messages"]))

    def test_sumber_jawapan_lama_dibawa(self):
        """Haiku pernah menarik balik angka Sonnet yang betul kerana ia tidak nampak sumbernya."""
        lama = [{"role": "user", "text": "Hai"}, {"role": "assistant", "text": "Telur 46 sen.", "figures": [{"value": "RM13.50 hingga RM18.20 /30 biji", "item": "Telur ayam gred A", "source": "Rasmi", "data_year_month": "2026-12"}],
                 "work": [{"k": "web", "a": [1, "Harga gas", "contoh.gov.my"]}]}]
        r, m, _ = tanya(balas(teks("Sepapan telur RM13.50. Setuju?")), sejarah=lama)
        akhir = m.badan[0]["messages"][-1]["content"]
        self.assertIn("Telur ayam gred A: RM13.50 hingga RM18.20 /30 biji (2026-12; sumber: Rasmi); Laman: Harga gas (contoh.gov.my)", akhir)
        self.assertIn("RM13.50", r["text"])

    def test_data_kawasan(self):
        k = kuasa.Kerja(ROWS, set())
        for tempat in ("Selangor", "Kajang"):
            h, gagal = k.guna("data_kawasan", {"tempat": tempat})
            self.assertFalse(gagal)
            self.assertGreater(json.loads(h)["hasil"][0]["penduduk"], 10000)
        self.assertEqual(json.loads(k.guna("data_kawasan", {"tempat": "Atlantis"})[0])["hasil"], [])


class TestKos(unittest.TestCase):
    def test_cache_dan_carian_dikira_tepat(self):
        g = {"input_tokens": 1000, "cache_read_input_tokens": 10000, "cache_creation_input_tokens": 2000, "output_tokens": 500, "server_tool_use": {"web_search_requests": 2}}
        self.assertEqual(claude.HARGA.kos_guna("opus", g), 4000 + 2000 + 10000 + 10000 + 20000)
        self.assertEqual(claude.HARGA.kos_guna("haiku", {"cache_read_input_tokens": 200000}), 10000)

    def test_harga_sama_dengan_dokumen_8(self):
        from app.tests.test_limits import DOC
        d = open(DOC, encoding="utf-8").read()
        self.assertIn("| Opus 5.6 | USD 4 | USD 20 | USD 0.20 |", d)
        h = claude.HARGA
        self.assertEqual((h.prices["opus"], h.cache["opus"], h.cache["sonnet"], h.cache["haiku"]), ((4, 20), (Decimal("0.20"),), (Decimal("0.10"),), (Decimal("0.01"), Decimal("0.05"))))


class TestAkaun(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("MESSAGES_KEY", "TOTP_KEY")}
        os.environ["MESSAGES_KEY"], os.environ["TOTP_KEY"] = sulit.generate_key(), sulit.generate_key()
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v is not None else os.environ.pop(k, None) for k, v in self.env.items()])
        self.db = DB(":memory:")
        self.uid, self.lain = auth.add_user(self.db, "faz@contoh.my", T0), auth.add_user(self.db, "lain@contoh.my", T0)
        self.rid = access.create_room(self.db, self.uid, "R", T0)
        self.minta = Minta()
        rekod = load(as_of="2026-12-01")
        gagal = lambda *a, **k: self.fail("cara lama tidak patut dipanggil")
        self.app = api.App(self.db, auth.Outbox(None), jawab=lambda db, u, r, q, now, **k: channel.answer(db, u, r, q, now, rekod, gagal, claude.HARGA, gagal, minta_kuasa=self.minta, **k), clock=lambda: T0, emel_sahaja="faz@contoh.my")

    def req(self, uid=None, **k):
        return dict({"uid": uid or self.uid, "rid": self.rid, "now": T0, "body": {}}, **k)

    def siap(self):
        for _ in range(200):
            s, r = self.app.jawapan(self.req())
            if not r.get("pending"):
                return s, r
            time.sleep(0.01)
        self.fail("tidak siap")

    def test_hanya_akaun_ujian(self):
        with self.assertRaises(api.ApiError) as e:
            self.app.tukar_kuasa(self.req(self.lain, body={"model": "opus"}))
        self.assertEqual(e.exception.status, 403)
        self.assertEqual((self.app.account(self.req(self.lain))[1]["power_allowed"], self.app.account(self.req())[1]["power_allowed"]), (False, True))
        with self.assertRaises(api.ApiError):
            self.app.tukar_kuasa(self.req(body={"model": "gpt"}))

    def test_haiku_ialah_model_lalai(self):
        self.assertEqual((self.app.account(self.req())[1]["power"], self.app.account(self.req(self.lain))[1]["power"]), ("haiku", None))
        self.app.tukar_kuasa(self.req(body={"model": "opus"}))
        self.assertEqual(self.app.account(self.req())[1]["power"], "opus")

    def test_jawapan_di_belakang_disimpan_dan_kos_dicatat(self):
        self.app.tukar_kuasa(self.req(body={"model": "opus"}))
        self.minta.baki = [balas(teks("Mula dengan 20 bungkus. Setuju?"))]
        self.assertEqual(self.app.send(self.req(body={"text": "Macam mana nak uji nasi lemak saya?"})), (202, {"pending": True}))
        s, r = self.siap()
        self.assertEqual((s, r["text"], r["model_used"]), (200, "Mula dengan 20 bungkus. Setuju?", "opus"))
        self.assertEqual(messages.list_messages(self.db, self.uid, self.rid)[-1]["text"], r["text"])
        self.assertEqual(self.db.one("SELECT cost_micro_usd AS c FROM daily_costs WHERE model='opus'")["c"], 14000)
        with self.assertRaises(api.ApiError) as e:
            self.app.jawapan(self.req())
        self.assertEqual(e.exception.status, 404)

    def test_cara_jawab_disimpan_bagi_ruangan(self):
        self.assertEqual(self.app.room(self.req())[1]["answer_mode"], "auto")
        for salah in ("lain", 3, ["fikir"], ""):
            with self.assertRaises(api.ApiError) as e:
                self.app.send(self.req(body={"text": "Macam mana?", "mode": salah}))
            self.assertEqual(e.exception.status, 400)
        self.minta.baki = [balas(teks("Cuba dahulu 20 bungkus.")) for _ in range(3)]
        self.app.send(self.req(body={"text": "Macam mana nak uji nasi lemak saya?", "mode": "fikir"}))
        r = self.siap()[1]
        self.assertIn("Cara: Fikir dalam", [b["t"] for b in r["work"]])
        self.assertEqual(self.app.room(self.req())[1]["answer_mode"], "fikir")
        self.app.send(self.req(body={"text": "Lepas itu macam mana?"}))  # pilihan terakhir kekal
        self.siap()
        self.app.send(self.req(body={"text": "Dan selepas itu?", "mode": "auto"}))
        self.siap()
        self.assertEqual([b.get("usaha") for b in self.minta.badan], ["high", "high", None])
        akhir = [b["messages"][-1]["content"] for b in self.minta.badan]
        self.assertEqual(["FIKIR DALAM" in t for t in akhir], [True, True, False])
        self.assertTrue(all("FIKIR DALAM" not in json.dumps(m) for b in self.minta.badan for m in b["messages"][:-1]))
        lain = access.create_room(self.db, self.uid, "Lain", T0)
        self.assertEqual(self.app.room(self.req(rid=lain))[1]["answer_mode"], "auto")

    def test_ubah_soalan_terakhir(self):
        self.minta.baki = [balas(teks(t)) for t in ("Jawapan satu.", "Jawapan dua.", "Jawapan baharu.")]
        for q in ("Soalan pertama saya?", "Soalan kedua saya?"):
            self.app.send(self.req(body={"text": q}))
            self.siap()
        lama = messages.list_messages(self.db, self.uid, self.rid)
        for salah in (lama[0]["id"], lama[3]["id"], "x"):  # bukan soalan terakhir
            with self.assertRaises(api.ApiError) as e:
                self.app.send(self.req(body={"text": "Ubah?", "replace": salah}))
            self.assertEqual(e.exception.status, 409)
        self.app.send(self.req(body={"text": "Soalan yang diubah?", "replace": lama[2]["id"]}))
        self.assertEqual(self.siap()[0], 200)
        kini = messages.list_messages(self.db, self.uid, self.rid)
        self.assertEqual([m["text"] for m in kini], ["Soalan pertama saya?", "Jawapan satu.", "Soalan yang diubah?", "Jawapan baharu."])
        dihantar = json.dumps(self.minta.badan[-1]["messages"])
        self.assertTrue("Soalan pertama saya?" in dihantar and "Soalan kedua" not in dihantar and "Jawapan dua" not in dihantar)
        guna = self.db.one("SELECT tokens_used AS t, message_count AS n FROM rooms WHERE id=?", (self.rid,))
        self.assertEqual((guna["t"], guna["n"]), (sum(m["input_tokens"] + m["output_tokens"] for m in kini), 3))  # penggunaan lama tetap dikira

    def test_ubah_gagal_mengekalkan_jawapan_lama(self):
        self.minta.baki = [balas(teks("Jawapan satu.")), ModelUnavailable("x")]
        self.app.send(self.req(body={"text": "Soalan pertama saya?"}))
        self.siap()
        lama = messages.list_messages(self.db, self.uid, self.rid)
        self.app.send(self.req(body={"text": "Ubah soalan ini?", "replace": lama[0]["id"]}))
        self.assertEqual(self.siap()[0], 503)
        self.assertEqual([m["text"] for m in messages.list_messages(self.db, self.uid, self.rid)], ["Soalan pertama saya?", "Jawapan satu."])

    def test_ralat_sampai_dan_kos_kekal(self):
        self.app.tukar_kuasa(self.req(body={"model": "sonnet"}))
        self.minta.baki = [balas(alat("cari_data", kata="nasi lemak")), ModelUnavailable("x"), ModelUnavailable("x")]  # pusingan kemudian dicuba semula sekali
        self.app.send(self.req(body={"text": "Harga nasi lemak?"}))
        s, r = self.siap()
        self.assertEqual((s, r["code"]), (503, "model_down"))
        self.assertEqual(self.db.one("SELECT cost_micro_usd AS c FROM daily_costs WHERE model='sonnet'")["c"], 7000)

    def test_tiada_had_token_dan_ruangan_bila_hidup(self):
        self.db.execute("UPDATE rooms SET tokens_used=9000000")
        self.assertRaises(quota.QuotaExceeded, quota.check_message, self.db, self.uid, self.rid)
        self.app.tukar_kuasa(self.req(body={"model": "haiku"}))
        quota.check_message(self.db, self.uid, self.rid)
        self.assertEqual(quota.room_meter(self.db, self.uid, self.rid)["usage_percent"], 0)
        kuasa.tetapkan(self.db, self.uid, None)
        self.assertEqual(quota.room_meter(self.db, self.uid, self.rid)["usage_percent"], 100)

    def test_saham_ditolak_tanpa_kos(self):
        self.app.tukar_kuasa(self.req(body={"model": "opus"}))
        self.app.send(self.req(body={"text": "Saham apa patut saya beli?"}))
        self.assertFalse(self.siap()[1]["ok"])
        self.assertEqual(self.minta.badan, [])


if __name__ == "__main__":
    unittest.main()
