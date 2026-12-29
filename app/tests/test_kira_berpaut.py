"""Ujian empat topik berpaut yang disambung ke saluran soalan melalui app/kira.py: penyata_untung_rugi_berpaut, aliran_tunai, kunci_kira_kira dan
ramalan. Soalan lengkap, input tiada, nilai mustahil dan angka sama dengan resolve diuji bersama sembilan topik lain dalam test_kira.py (KES).
Fail ini menguji perkara khusus topik berpaut: pemilihan topik, satu mesej senarai input, had soalan penjelasan setiap ruangan, pinjaman dipecah dua,
kunci kira-kira imbang, ramalan 3 dan 12 tempoh, laluan B, token ekstraksi dan lajur kiraan soalan penjelasan. Semua model ialah model palsu."""
import os, sqlite3, tempfile, unittest
from decimal import Decimal
from app import channel, evidence, format_spec, kira, orchestrator, quota, render_chat, style
from app import limits as L
from app.access import Forbidden
from app import sulit
from app.db import DB
from app.tests.fakes import FakeHaiku
from app.tests.test_kira import (Asas, HARGA, KUNCI_EKSTRAK, KUNCI_NILAI, KUNCI_SOALAN, RAMALAN_EKSTRAK, RAMALAN_NILAI, RAMALAN_SOALAN, RECORDS,
                                 SEKARANG, e, paparan_hasil)

KES_LENGKAP_ALIRAN = ("hasil RM10,000, kos barang dijual RM4,000, kos operasi RM2,000, susut nilai RM500, faedah RM100, tunai awal RM5,000, "
                      "aset semasa lain awal RM1,800, aset semasa lain akhir RM2,000, pemiutang awal RM300, pemiutang akhir RM400 dan belanja modal RM1,000")
BERPAUT = ("penyata_untung_rugi_berpaut", "aliran_tunai", "kunci_kira_kira", "ramalan")


class TestPilihTopikBerpaut(unittest.TestCase):
    def test_topik_berpaut_ialah_empat_topik_yang_betul(self):
        self.assertEqual(kira.BERPAUT, BERPAUT)
        self.assertTrue(set(BERPAUT) <= set(kira.TOPIK))

    def test_label_input_topik_mudah_tidak_mengatasi_topik_berpaut(self):
        self.assertEqual(kira.pilih_topik("Kira aliran tunai: hasil RM10,000 dan kos barang dijual RM4,000"), "aliran_tunai")
        self.assertEqual(kira.pilih_topik("Kira penyata berpaut: hasil RM10,000 dan kos barang dijual RM4,000"), "penyata_untung_rugi_berpaut")
        self.assertEqual(kira.pilih_topik("Kira kunci kira-kira: hasil RM10,000 dan kos barang dijual RM4,000"), "kunci_kira_kira")
        self.assertEqual(kira.pilih_topik("Kira ramalan berbilang tempoh: hasil RM10,000 dan kos barang dijual 40%"), "ramalan")

    def test_topik_mudah_kekal_bila_tiada_kata_kunci_berpaut(self):
        self.assertEqual(kira.pilih_topik("Kira kos barang dijual: stok awal RM1,000, belian RM500 dan stok akhir RM300"), "cogs")
        self.assertEqual(kira.pilih_topik("Kira penyata untung rugi: hasil RM5,000, kos barang dijual RM2,000"), "income_statement")

    def test_frasa_penuh_penyata_untung_rugi_berpaut_memilih_topik_berpaut(self):
        # "penyata untung rugi" (mudah) dan "untung rugi berpaut" (berpaut) sama panjang; topik berpaut didahulukan, bukan tiada topik
        self.assertEqual(kira.pilih_topik("Kira penyata untung rugi berpaut: hasil RM5,000 dan kos operasi RM1,000"), "penyata_untung_rugi_berpaut")

    def test_topik_yang_dirujuk_diketepikan(self):
        self.assertEqual(kira.pilih_topik("Kira ramalan berbilang tempoh dan kunci kira-kira, hasil RM5,000"), "ramalan")
        self.assertEqual(kira.pilih_topik("Kira kunci kira-kira dan aliran tunai, hasil RM5,000"), "kunci_kira_kira")
        self.assertEqual(kira.pilih_topik("Kira aliran tunai dan penyata berpaut, hasil RM5,000"), "aliran_tunai")

    def test_nombor_wang_tunggal_tidak_cukup_untuk_topik_berpaut(self):
        for q in ("Aliran tunai kedai kopi modal RM50,000?", "Kunci kira-kira syarikat saya, hasil RM5,000", "Ramalan kewangan kedai makan RM10,000",
                  "Penyata berpaut hasil RM10,000 dan kos operasi RM2,000"):
            with self.subTest(q):
                self.assertEqual(kira.pilih_topik(q), "")
                self.assertEqual(orchestrator.classify(q).calc_topic, "")
        r = orchestrator.classify("Aliran tunai kedai kopi modal RM50,000?")
        self.assertEqual(r.calc_topic, "")  # kekal soalan data (laluan A atau B seperti biasa)

    def test_topik_mudah_menang_bila_topik_berpaut_tiada_niat_kuat(self):
        self.assertEqual(kira.pilih_topik("Breakeven ringgit kos tetap sebulan RM3,000, harga RM10, kos berubah RM4 dan aliran tunai saya RM3,000"), "breakeven_rm")
        self.assertEqual(orchestrator.classify("Breakeven ringgit kos tetap sebulan RM3,000 dan aliran tunai saya RM3,000").calc_topic, "breakeven_rm")

    def test_kata_kerja_mengira_memilih_topik_berpaut(self):
        for q in ("Kirakan aliran tunai saya, hasil RM10,000", "Hitung kunci kira-kira saya", "Sediakan ramalan berbilang tempoh untuk kedai saya",
                  "Buatkan penyata berpaut hasil RM10,000", "Kira aliran tunai saya"):
            with self.subTest(q):
                self.assertTrue(kira.pilih_topik(q) in BERPAUT, q)
        self.assertEqual(kira.pilih_topik("Kirakan aliran tunai saya, hasil RM10,000"), "aliran_tunai")

    def test_soalan_penerangan_dan_kira_kira_anggaran_kekal_laluan_data(self):
        for q in ("Cara kira aliran tunai?", "Terangkan cara hitung kunci kira-kira", "Bagaimana sediakan ramalan berbilang tempoh?",
                  "Apa itu penyata berpaut, tolong kira", "How to calculate cash flow statement?", "Aliran tunai kira-kira RM5,000",
                  "Aliran tunai kira kira 5000 sebulan"):
            with self.subTest(q):
                self.assertEqual(kira.pilih_topik(q), "")
                self.assertEqual(orchestrator.classify(q).calc_topic, "")

    def test_kata_kerja_sebenar_tetap_memilih_walaupun_ada_kira_kira_anggaran(self):
        self.assertEqual(kira.pilih_topik("Kirakan aliran tunai saya, hasil kira-kira RM10,000"), "aliran_tunai")
        self.assertEqual(kira.pilih_topik("Kirakan aliran tunai saya ..."), "aliran_tunai")

    def test_penerangan_dengan_nombor_berlabel_mencukupi_tetap_dikira(self):
        self.assertEqual(kira.pilih_topik("Terangkan aliran tunai saya: " + KES_LENGKAP_ALIRAN), "aliran_tunai")

    def test_tepat_sebelum_had_nombor_penyata_berpaut(self):
        empat = "Penyata berpaut: hasil RM10,000, kos operasi RM2,000, susut nilai RM500 dan faedah RM100"
        lima = "Penyata berpaut: hasil RM10,000, kos barang dijual RM4,000, kos operasi RM2,000, susut nilai RM500 dan faedah RM100"
        self.assertEqual(kira.pilih_topik(empat), "")  # input wajib ialah lima; empat nombor tanpa kata kerja tidak cukup
        self.assertEqual(kira.pilih_topik(lima), "penyata_untung_rugi_berpaut")
        self.assertEqual(kira.pilih_topik("Kira " + empat), "penyata_untung_rugi_berpaut")  # dengan kata kerja, empat nombor memadai

    def test_kira_dalam_kunci_kira_kira_bukan_kata_kerja(self):
        self.assertEqual(kira.pilih_topik("Kunci kira-kira saya hasil RM10,000"), "")
        self.assertEqual(kira.pilih_topik("Kira kunci kira-kira saya hasil RM10,000"), "kunci_kira_kira")

    def test_banyak_nombor_berlabel_cukup_tanpa_kata_kerja(self):
        lengkap = "Aliran tunai: " + KES_LENGKAP_ALIRAN
        self.assertEqual(kira.pilih_topik(lengkap), "aliran_tunai")
        kurang = "Aliran tunai: hasil RM10,000, kos barang dijual RM4,000 dan kos operasi RM2,000"
        self.assertEqual(kira.pilih_topik(kurang), "cogs")  # nombor tidak cukup untuk aliran tunai: jatuh ke topik mudah yang dipadan

    def test_tanpa_niat_mengira_kekal_laluan_data(self):
        for q in ("Apa itu aliran tunai?", "Terangkan kunci kira-kira", "Apa maksud ramalan kewangan?", "Apakah penyata berpaut"):
            with self.subTest(q):
                self.assertEqual(orchestrator.classify(q).calc_topic, "")

    def test_unjuran_dan_perbandingan_dua_industri_didahulukan(self):
        r = orchestrator.classify("Unjuran aliran tunai kedai makan, hasil RM5,000 sebulan")
        self.assertTrue(r.needs_projection)
        self.assertEqual(r.calc_topic, "")
        r = orchestrator.classify("Bandingkan aliran tunai kedai makan dengan tuisyen, hasil RM5,000")
        self.assertEqual(len(r.compare), 2)
        self.assertEqual(r.calc_topic, "")

    def test_kata_tolak_didahulukan(self):
        # "pelaburan" ialah kata tolak (peraturan 4): soalan yang menyebut "aliran tunai pelaburan" ditolak, bukan dikira
        self.assertEqual(orchestrator.classify("Kira aliran tunai pelaburan, hasil RM5,000").route, "rejected")


class TestSenaraiInput(Asas):
    def label_wajib_tiada(self, topik, ada):
        return [f["label"] for f in format_spec.input_fields(topik) if not f["optional"] and f["key"] not in ada]

    def test_mesej_pertama_menyenaraikan_semua_input_wajib_yang_tiada_sekali_gus(self):
        for topik in BERPAUT:
            with self.subTest(topik):
                self.db.conn.execute("UPDATE rooms SET message_count=0, tokens_used=0, clarify_count=0 WHERE id=?", (self.room,))
                ada = {"revenue": e(10000, "hasil RM10,000")}
                if topik == "ramalan":
                    ada = {"base_revenue": e(10000, "hasil terkini RM10,000")}
                soalan = "Kira %s dengan %s" % ({"penyata_untung_rugi_berpaut": "penyata berpaut", "aliran_tunai": "aliran tunai", "kunci_kira_kira": "kunci kira-kira",
                                                 "ramalan": "ramalan berbilang tempoh"}[topik], list(ada.values())[0]["petikan"])
                r, haiku = self.jalankan(soalan, ada)
                self.assertTrue(r["ok"], r)
                kunci = {k for k in ada}
                perlu = self.label_wajib_tiada(topik, kunci)
                self.assertGreater(len(perlu), 3)
                for label in perlu:
                    self.assertEqual(r["text"].count("• " + label), 1, label)
                self.assertEqual(r["text"].count("•"), len(perlu))  # tiada input pilihan dalam senarai
                self.assertEqual(r["text"].count("?"), 1)
                self.assertTrue(r["text"].endswith("Bolehkah anda beri semuanya?"))
                self.assertEqual((len(haiku.calls), self.mesej(), r["figures"]), (1, 1, []))
                self.assertNotIn("RM", r["text"])
                self.assertFalse(style.has_dash(r["text"]))

    def test_soalan_kedua_menyenaraikan_baki_sahaja(self):
        soalan = "Kira penyata berpaut: hasil RM50,000, kos barang dijual RM30,000 dan kos operasi RM8,000"
        ekstrak = {"revenue": e(50000, "hasil RM50,000"), "cost_of_goods": e(30000, "kos barang dijual RM30,000"), "operating_cost": e(8000, "kos operasi RM8,000")}
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertEqual(r["text"].count("•"), 2)
        self.assertIn("• Susut nilai, dalam ringgit", r["text"])
        self.assertIn("• Faedah, dalam ringgit", r["text"])
        self.assertNotIn("• Hasil", r["text"])

    def test_input_pilihan_tidak_ditanya_dan_dinyatakan_diandaikan_sifar(self):
        soalan, ekstrak, nilai = _lengkap("penyata_untung_rugi_berpaut")
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertIn("Cukai berkait SST (jumlah yang anda masukkan sendiri) | RM0.00 (tidak dimasukkan, dikira RM0.00)", r["text"])
        sifar = [f for f in r["figures"] if f["value"] == "RM0.00"]
        self.assertEqual(len(sifar), 1)
        self.assertEqual(sifar[0]["status"], "estimate")  # bukan user_entered: pengguna tidak memasukkannya
        angka = [f for f in kira.figures(kira.compute("penyata_untung_rugi_berpaut", {k: Decimal(v) for k, v in nilai.items()})) if f["context"].startswith("Cukai")]
        self.assertEqual([(f["citation"], f["calc"]) for f in angka], [(kira.LABEL_ASSUMED, True)])
        self.assertEqual(kira.LABEL_ASSUMED, "diandaikan sifar")

    def test_senarai_semua_topik_berpaut_ikut_susunan_bergantung_dahulu(self):
        kunci = [f["key"] for f in format_spec.input_fields("kunci_kira_kira")]
        self.assertLess(kunci.index("revenue"), kunci.index("cash_open"))  # penyata dahulu, kemudian aliran tunai, kemudian kunci kira-kira
        self.assertLess(kunci.index("cash_open"), kunci.index("fa_open"))
        self.assertEqual(len(kunci), len(set(kunci)))
        ramalan = [f["key"] for f in format_spec.input_fields("ramalan")]
        self.assertNotIn("revenue", ramalan)  # hasil setiap tempoh diterbitkan kod daripada pertumbuhan
        self.assertNotIn("oca_close", ramalan)

    def test_kunci_input_berpaut_dibaca_daripada_format_spec_tanpa_taip_semula(self):
        for topik in BERPAUT:
            prompt = kira.extract_prompt(topik)
            for f in format_spec.input_fields(topik):
                self.assertIn('"%s"' % f["key"], prompt)
            self.assertFalse(style.has_dash(prompt))


def _lengkap(topik):
    from app.tests.test_kira import KES
    soalan, ekstrak, nilai = KES[topik]["lengkap"]
    return soalan, ekstrak, nilai


class TestHadSoalanPenjelasan(Asas):
    SOALAN = "Kira aliran tunai: hasil RM10,000 dan tunai awal RM5,000"
    EKSTRAK = {"revenue": e(10000, "hasil RM10,000"), "cash_open": e(5000, "tunai awal RM5,000")}

    def test_had_ialah_dua(self):
        self.assertEqual(L.MAX_CLARIFY_PER_ROOM, 2)

    def test_soalan_ketiga_menjadi_penerangan_tanpa_pengiraan(self):
        tanya, tanya2 = self.jalankan(self.SOALAN, self.EKSTRAK)[0], self.jalankan(self.SOALAN, self.EKSTRAK)[0]
        for r in (tanya, tanya2):
            self.assertTrue(r["text"].endswith("Bolehkah anda beri semuanya?"))
        self.assertEqual(quota.clarify_count(self.db, self.user, self.room), 2)
        r, haiku = self.jalankan(self.SOALAN, self.EKSTRAK)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["text"].startswith("Had soalan penjelasan dalam satu ruangan sudah dicapai"), r["text"])
        self.assertNotIn("?", r["text"])
        self.assertIn("Maklumat berikut belum lengkap dan saya tidak meneka nilainya", r["text"])
        self.assertIn("• Kos barang dijual, dalam ringgit", r["text"])
        self.assertIn("• Belanja modal, dalam ringgit", r["text"])
        self.assertTrue(r["text"].endswith("Tiada pengiraan dibuat dan tiada angka diganti."))
        self.assertEqual(r["figures"], [])
        self.assertNotIn("RM", r["text"])
        self.assertFalse(style.has_dash(r["text"]))
        self.assertEqual(len(haiku.calls), 1)
        self.assertEqual(self.mesej(), 3)  # setiap soalan tetap satu mesej kuota
        self.assertEqual(quota.clarify_count(self.db, self.user, self.room), 2)  # penerangan bukan soalan baharu

    def test_selepas_had_input_lengkap_tetap_dikira(self):
        for _ in range(3):
            self.jalankan(self.SOALAN, self.EKSTRAK)
        soalan, ekstrak, nilai = _lengkap("aliran_tunai")
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertIn("## Aliran tunai (kaedah tidak langsung)", r["text"])
        self.assertEqual(self.mesej(), 4)

    def test_had_terpakai_pada_topik_mudah_dan_penerangan_menyebut_soalan_itu(self):
        soalan, ekstrak = "Kira margin kasar hasil jualan RM10,000", {"revenue": e(10000, "hasil jualan RM10,000")}
        for _ in range(2):
            self.jalankan(soalan, ekstrak)
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertTrue(r["text"].startswith("Had soalan penjelasan"))
        self.assertIn("• Berapakah kos berubah dalam ringgit", r["text"])
        self.assertNotIn("?", r["text"])

    def test_had_ialah_setiap_ruangan(self):
        for _ in range(3):
            self.jalankan(self.SOALAN, self.EKSTRAK)
        bilik_baharu = quota.start_room(self.db, self.user, "baharu", SEKARANG)
        self.assertEqual(quota.clarify_count(self.db, self.user, bilik_baharu), 0)
        r = channel.answer(self.db, self.user, bilik_baharu, self.SOALAN, SEKARANG, RECORDS, FakeHaiku([self.EKSTRAK]), HARGA)
        self.assertTrue(r["text"].endswith("Bolehkah anda beri semuanya?"))

    def test_bukan_pemilik_ruangan_tidak_boleh_mengira_atau_menambah(self):
        from app import auth
        orang = auth.add_user(self.db, "b@contoh.my", SEKARANG)
        with self.assertRaises(Forbidden):
            quota.clarify_count(self.db, orang, self.room)
        with self.assertRaises(Forbidden):
            quota.record_clarify(self.db, orang, self.room)
        self.assertEqual(quota.clarify_count(self.db, self.user, self.room), 0)

    def test_kegagalan_ekstraksi_tidak_menambah_kiraan_soalan_penjelasan(self):
        r, _ = self.jalankan(self.SOALAN, "bukan json")
        self.assertFalse(r["ok"])
        self.assertEqual(quota.clarify_count(self.db, self.user, self.room), 0)
        self.assertEqual(self.mesej(), 1)

    def test_penerangan_dibina_kod_dan_tidak_memuatkan_nilai_pengguna(self):
        teks = kira.explain_text("ramalan", ["• Kos operasi setiap tempoh, dalam ringgit"])
        self.assertIn("ramalan berbilang tempoh", teks)
        self.assertNotIn("RM", teks)


class TestPinjaman(unittest.TestCase):
    SOALAN = "Kira kunci kira-kira: tunai awal RM5,000 dan pinjaman RM2,000"

    def sah(self, raw, soalan=None):
        kad, tambahan = {}, []
        return kira.validate_extracted("kunci_kira_kira", raw, soalan or self.SOALAN, kad, tambahan), tambahan

    def test_satu_angka_pinjaman_tanpa_pecahan_dibuang_dan_ditanya(self):
        for raw in ({"loan_open_cur": e(2000, "pinjaman RM2,000")}, {"loan_open_nc": e(2000, "pinjaman RM2,000")},
                    {"loan_open_cur": e(2000, "pinjaman RM2,000"), "loan_open_nc": e(2000, "pinjaman RM2,000")}):
            with self.subTest(raw):
                inputs, tambahan = self.sah(raw)
                self.assertNotIn("loan_open_cur", inputs)
                self.assertNotIn("loan_open_nc", inputs)
                self.assertEqual(tambahan, [kira.ASK_PINJAMAN])
                ask = kira.next_question("kunci_kira_kira", inputs, tambahan)
                self.assertIn("• Pinjaman awal, bahagian jatuh tempo dalam setahun, dalam ringgit", ask)
                self.assertIn("• Pinjaman awal, bahagian jatuh tempo selepas setahun, dalam ringgit", ask)
                self.assertIn("Pinjaman mesti dipecah kepada bahagian jatuh tempo dalam setahun dan bahagian selepas setahun, dan saya tidak meneka pecahannya.", ask)

    def test_pecahan_yang_jelas_diterima_sebagai_dua_input_berasingan(self):
        soalan = "Kira kunci kira-kira dengan pinjaman dalam setahun RM500 dan pinjaman selepas setahun RM1,500"
        inputs, tambahan = self.sah({"loan_open_cur": e(500, "pinjaman dalam setahun RM500"), "loan_open_nc": e(1500, "pinjaman selepas setahun RM1,500")}, soalan)
        self.assertEqual((inputs["loan_open_cur"], inputs["loan_open_nc"], tambahan), (Decimal(500), Decimal(1500), []))

    def test_petikan_dengan_bahagian_bertentangan_dibuang(self):
        soalan = "Kira kunci kira-kira dengan pinjaman dalam setahun RM500 dan pinjaman selepas setahun RM1,500"
        inputs, tambahan = self.sah({"loan_open_cur": e(1500, "pinjaman selepas setahun RM1,500"), "loan_open_nc": e(500, "pinjaman dalam setahun RM500")}, soalan)
        self.assertEqual(inputs, {})  # model menukar bahagian: kod tidak menerima
        self.assertEqual(tambahan, [kira.ASK_PINJAMAN])

    def test_istilah_lain_bagi_bahagian_pinjaman_diterima(self):
        soalan = "Kira kunci kira-kira dengan pinjaman semasa RM500 dan pinjaman bukan semasa RM1,500"
        inputs, _ = self.sah({"loan_open_cur": e(500, "pinjaman semasa RM500"), "loan_open_nc": e(1500, "pinjaman bukan semasa RM1,500")}, soalan)
        self.assertEqual((inputs["loan_open_cur"], inputs["loan_open_nc"]), (Decimal(500), Decimal(1500)))
        soalan = "Kira kunci kira-kira dengan pinjaman jangka pendek RM500 dan pinjaman jangka panjang RM1,500"
        inputs, _ = self.sah({"loan_open_cur": e(500, "pinjaman jangka pendek RM500"), "loan_open_nc": e(1500, "pinjaman jangka panjang RM1,500")}, soalan)
        self.assertEqual((inputs["loan_open_cur"], inputs["loan_open_nc"]), (Decimal(500), Decimal(1500)))

    def test_pinjaman_akhir_tanpa_bahagian_ditanya_walaupun_semua_input_wajib_ada(self):
        soalan = KUNCI_SOALAN + " dan pinjaman akhir RM200"
        ekstrak = dict(KUNCI_EKSTRAK, loan_cur_close=e(200, "pinjaman akhir RM200"))
        h = FakeHaiku([ekstrak])
        ext = kira.extract_inputs(h, soalan, "kunci_kira_kira")
        self.assertNotIn("loan_cur_close", ext["inputs"])
        self.assertTrue(ext["ask"].startswith("Sebelum mengira kunci kira-kira berpaut, ada perkara yang perlu dijelaskan."), ext["ask"])
        self.assertIn("Pinjaman mesti dipecah kepada bahagian jatuh tempo dalam setahun dan bahagian selepas setahun", ext["ask"])
        self.assertEqual(ext["ask"].count("?"), 1)
        self.assertNotIn("\u2022", ext["ask"])
        self.assertEqual(ext["perlu"], ["Pinjaman mesti dipecah kepada bahagian jatuh tempo dalam setahun dan bahagian selepas setahun, dan saya tidak meneka pecahannya."])

    def test_pinjaman_akhir_bahagian_semasa_juga_perlu_bahagian_yang_jelas(self):
        soalan = "Kira kunci kira-kira dengan pinjaman akhir RM200"
        inputs, tambahan = self.sah({"loan_cur_close": e(200, "pinjaman akhir RM200")}, soalan)
        self.assertNotIn("loan_cur_close", inputs)
        self.assertEqual(tambahan, [kira.ASK_PINJAMAN])
        soalan = "Kira kunci kira-kira dengan pinjaman akhir dalam setahun RM200"
        inputs, tambahan = self.sah({"loan_cur_close": e(200, "pinjaman akhir dalam setahun RM200")}, soalan)
        self.assertEqual((inputs["loan_cur_close"], tambahan), (Decimal(200), []))

    def test_prompt_memuatkan_peraturan_pinjaman_hanya_bila_ada_medan_pinjaman(self):
        self.assertIn("Pinjaman dipecah dua", kira.extract_prompt("kunci_kira_kira"))
        self.assertIn("Pinjaman dipecah dua", kira.extract_prompt("ramalan"))
        self.assertNotIn("Pinjaman dipecah dua", kira.extract_prompt("penyata_untung_rugi_berpaut"))
        self.assertNotIn("Pinjaman dipecah dua", kira.extract_prompt("margin"))

    def test_pinjaman_dua_input_awal_masuk_resolve_berasingan(self):
        inputs, _ = self.sah(KUNCI_EKSTRAK, KUNCI_SOALAN)
        self.assertEqual((inputs["loan_open_cur"], inputs["loan_open_nc"]), (Decimal(500), Decimal(1500)))
        self.assertIsNone(kira.next_question("kunci_kira_kira", inputs))


class TestKunciKiraKiraImbang(Asas):
    def baris(self, res):
        return {r["key"]: r for sec in res["sections"] for r in sec["rows"]}

    def test_kunci_kira_kira_awal_dan_akhir_imbang(self):
        res = kira.compute("kunci_kira_kira", {k: Decimal(v) for k, v in KUNCI_NILAI.items()})
        self.assertTrue(res["ok"], res)
        baris = self.baris(res)
        self.assertEqual((baris["balance_open"]["value"], baris["balance_close"]["value"]), (0, 0))
        self.assertEqual(baris["assets_close"]["value"], baris["le_close"]["value"])  # aset sama dengan liabiliti tambah ekuiti
        self.assertEqual(baris["loan_close"]["value"], baris["loan_nc_close"]["value"] + baris["loan_cur_close"]["value"])

    def test_jawapan_memaparkan_semakan_imbangan_sifar_dan_bahagian_semasa_diandaikan_sifar(self):
        r, _ = self.jalankan(KUNCI_SOALAN, KUNCI_EKSTRAK)
        self.assertIn("| Semakan imbangan awal (beza aset dan liabiliti tambah ekuiti) | RM0.00 |", r["text"])
        self.assertIn("| Semakan imbangan akhir (beza) | RM0.00 |", r["text"])
        self.assertIn("(diandaikan sifar jika tidak dimasukkan) | RM0.00 (tidak dimasukkan, dikira RM0.00) |", r["text"])
        self.assertIn("| Pinjaman akhir, bahagian jatuh tempo selepas setahun | RM2,000.00 |", r["text"])  # baki: semua bukan semasa

    def test_bahagian_semasa_akhir_daripada_pengguna_mengubah_bakinya(self):
        soalan = KUNCI_SOALAN + " dan pinjaman akhir dalam setahun RM200"
        ekstrak = dict(KUNCI_EKSTRAK, loan_cur_close=e(200, "pinjaman akhir dalam setahun RM200"))
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertIn("| Pinjaman akhir, bahagian jatuh tempo selepas setahun | RM1,800.00 |", r["text"])
        self.assertIn("| Semakan imbangan akhir (beza) | RM0.00 |", r["text"])

    def test_kunci_kira_kira_awal_tidak_seimbang_dilapor_bukan_dibetulkan(self):
        r, _ = self.jalankan(KUNCI_SOALAN.replace("ekuiti awal RM8,500", "ekuiti awal RM9,999"), dict(KUNCI_EKSTRAK, equity_open=e(9999, "ekuiti awal RM9,999")))
        self.assertTrue(r["text"].startswith("Tidak dapat mengira kunci kira-kira berpaut"), r["text"])
        self.assertEqual(r["figures"], [])
        self.assertNotIn("RM9,999", r["text"])

    def test_angka_dalam_jawapan_sama_dengan_resolve_dan_tiada_angka_lain(self):
        r, _ = self.jalankan(KUNCI_SOALAN, KUNCI_EKSTRAK)
        resolved = format_spec.resolve("kunci_kira_kira", KUNCI_NILAI)
        self.assertEqual(sorted(f["value"] for f in r["figures"]), sorted(paparan_hasil(resolved)))
        for n in evidence.find_numbers(r["text"]):
            self.assertTrue(any(n in f["value"] for f in r["figures"]), n)


class TestRamalan(Asas):
    def soalan(self, n, perkataan="tempoh"):
        return (RAMALAN_SOALAN.replace("selama 3 tempoh", "selama %d %s" % (n, perkataan)),
                dict(RAMALAN_EKSTRAK, periods=e(n, "selama %d %s" % (n, perkataan))))

    def test_tiga_tempoh(self):
        r, _ = self.jalankan(*self.soalan(3))
        self.assertIn("| Perkara | Tempoh 1 | Tempoh 2 | Tempoh 3 | Perubahan peratus tempoh pertama ke terakhir |", r["text"])
        self.assertNotIn("Tempoh 4", r["text"])
        self.assertIn("| Hasil | RM11,000.00 | RM12,100.00 | RM13,310.00 | 21.0% |", r["text"])
        resolved = format_spec.resolve("ramalan", RAMALAN_NILAI)
        self.assertEqual(sorted(f["value"] for f in r["figures"]), sorted(paparan_hasil(resolved)))
        self.assertIn("Ramalan berasaskan andaian anda, bukan jangkaan", r["text"])

    def test_dua_belas_tempoh_had_atas(self):
        r, _ = self.jalankan(*self.soalan(12))
        self.assertEqual(L.MAX_FORECAST_PERIODS, 12)
        self.assertIn("Tempoh 12 |", r["text"])
        self.assertNotIn("Tempoh 13", r["text"])
        nilai = dict(RAMALAN_NILAI, periods=12)
        resolved = format_spec.resolve("ramalan", nilai)
        self.assertTrue(resolved["ok"], resolved)
        self.assertEqual(r["text"], style.strip_dashes(kira.NOTA + "\n\n" + render_chat.render("ramalan", nilai)))
        self.assertEqual(sorted(f["value"] for f in r["figures"]), sorted(paparan_hasil(resolved)))
        for n in evidence.find_numbers(r["text"]):
            self.assertTrue(any(n in f["value"] for f in r["figures"]), n)
        self.assertEqual(self.mesej(), 1)

    def test_tiga_belas_tempoh_ditolak_dengan_mesej_manusiawi(self):
        r, haiku = self.jalankan(*self.soalan(13))
        self.assertEqual(r["text"], "Tidak dapat mengira ramalan berbilang tempoh: bilangan tempoh mesti nombor bulat antara 1 dan 12.")
        self.assertEqual((r["figures"], len(haiku.calls), self.mesej()), ([], 1, 1))

    def test_tempoh_boleh_ditulis_dengan_unit_masa(self):
        soalan, ekstrak = self.soalan(3, "bulan")
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertIn("Tempoh 3", r["text"])

    def test_pertumbuhan_tiada_ditanya_bukan_diteka(self):
        ekstrak = {k: v for k, v in RAMALAN_EKSTRAK.items() if k != "growth_pct"}
        r, haiku = self.jalankan(RAMALAN_SOALAN, ekstrak)
        self.assertEqual(r["text"].count("•"), 1)
        self.assertIn("• Pertumbuhan hasil setiap tempoh (negatif jika turun), dalam peratus", r["text"])
        self.assertTrue(r["text"].endswith("Bolehkah anda beri semuanya?"))
        self.assertEqual((r["figures"], len(haiku.calls)), ([], 1))

    def test_peratus_andaian_tiada_ditanya(self):
        ekstrak = {k: v for k, v in RAMALAN_EKSTRAK.items() if k not in ("cogs_pct", "oca_pct", "payables_pct")}
        r, _ = self.jalankan(RAMALAN_SOALAN, ekstrak)
        for label in ("Kos barang dijual sebagai peratus hasil", "Aset semasa lain akhir sebagai peratus hasil", "Pemiutang akhir sebagai peratus kos barang dijual"):
            self.assertIn("• " + label, r["text"])
        self.assertEqual(r["text"].count("•"), 3)

    def test_pertumbuhan_negatif_hanya_dengan_tanda_tolak(self):
        soalan = RAMALAN_SOALAN.replace("pertumbuhan hasil 10%", "pertumbuhan hasil -5%")
        kad = {}
        inputs = kira.validate_extracted("ramalan", dict(RAMALAN_EKSTRAK, growth_pct=e(-5, "pertumbuhan hasil -5%")), soalan, kad, [])
        self.assertEqual(inputs["growth_pct"], Decimal(-5))
        inputs = kira.validate_extracted("ramalan", dict(RAMALAN_EKSTRAK, growth_pct=e(5, "pertumbuhan hasil -5%")), soalan, kad, [])
        self.assertNotIn("growth_pct", inputs)  # tanda tolak dalam soalan tetapi model tulis positif: tidak diteka

    def test_ramalan_pertumbuhan_negatif_menurun(self):
        res = format_spec.resolve("ramalan", dict(RAMALAN_NILAI, growth_pct=-10, periods=2))
        self.assertTrue(res["ok"], res)

    def test_ramalan_tidak_menyoal_input_yang_diterbitkan_kod(self):
        r, _ = self.jalankan("Kirakan ramalan berbilang tempoh selama 3 tempoh", {"periods": e(3, "selama 3 tempoh")})
        self.assertNotIn("• Hasil, dalam ringgit", r["text"])
        self.assertIn("• Hasil tempoh terkini (asas ramalan), dalam ringgit", r["text"])


class TestPenyataDanAliranTunai(Asas):
    def test_penyata_berpaut_menambah_untung_sebelum_cukai(self):
        from app.tests.test_kira import KES
        soalan, ekstrak, nilai = KES["penyata_untung_rugi_berpaut"]["lengkap"]
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertIn("Untung sebelum cukai", r["text"])
        self.assertIn("| Pendapatan lain | RM200.00 |", r["text"])
        self.assertEqual(sorted(f["value"] for f in r["figures"]), sorted(paparan_hasil(format_spec.resolve("penyata_untung_rugi_berpaut", nilai))))

    def test_aliran_tunai_mengambil_untung_bersih_daripada_penyata_tanpa_tanya_dua_kali(self):
        from app.tests.test_kira import KES
        soalan, ekstrak, nilai = KES["aliran_tunai"]["lengkap"]
        r, _ = self.jalankan(soalan, ekstrak)
        self.assertEqual(r["text"].count("| Susut nilai | RM500.00 |"), 1)  # susut nilai ialah satu input yang dirujuk daripada penyata, bukan ditanya dua kali
        res = kira.compute("aliran_tunai", {k: Decimal(v) for k, v in nilai.items()})
        self.assertTrue(res["ok"])


class TestLaluanBBerpaut(Asas):
    def test_hasil_kira_kunci_kira_kira_masuk_prompt_b_dan_satu_mesej_kuota(self):
        soalan = "Patutkah saya ubah pinjaman? " + KUNCI_SOALAN
        inputs = {k: Decimal(v) for k, v in KUNCI_NILAI.items()}
        angka = kira.figures(kira.compute("kunci_kira_kira", inputs))
        id_aset = [f["id"] for f in angka if f["context"] == "Jumlah aset akhir"][0]
        jawapan = {"data": [{"text": "Jumlah aset akhir anda ialah {%s}." % id_aset, "figures": [id_aset]}], "opinion": "Semak kemampuan bayaran pinjaman dahulu.",
                   "action": "Senaraikan baki pinjaman minggu ini.", "charts": [], "suggested_questions": ["Apa risiko utama kedai makan?"]}
        haiku, sonnet = FakeHaiku([KUNCI_EKSTRAK]), FakeHaiku([jawapan], tokens=(300, 150))
        r, _ = self.jalankan(soalan, None, sonnet=sonnet, haiku=haiku)
        self.assertTrue(r["ok"], r)
        self.assertEqual((r["model_used"], len(haiku.calls), len(sonnet.calls), self.mesej()), ("sonnet", 1, 1, 1))
        self.assertIn("Jumlah aset akhir anda ialah RM14,300.00", r["text"])
        self.assertIn("sudah dibuat oleh kod", sonnet.calls[0]["user"])
        self.assertIn("RM14,300.00", sonnet.calls[0]["user"])
        self.assertIn(style.strip_dashes(render_chat.render("kunci_kira_kira", KUNCI_NILAI)), r["text"])
        self.assertFalse(style.has_dash(r["text"]))

    def test_laluan_b_input_tiada_ditanya_tanpa_panggilan_sonnet(self):
        haiku, sonnet = FakeHaiku([{"cash_open": e(5000, "tunai awal RM5,000")}]), FakeHaiku(["tidak dipanggil"])
        r, _ = self.jalankan("Patutkah saya ubah pinjaman? Kira kunci kira-kira dengan tunai awal RM5,000", None, sonnet=sonnet, haiku=haiku)
        self.assertTrue(r["text"].startswith("Untuk mengira kunci kira-kira berpaut"))
        self.assertEqual((len(haiku.calls), len(sonnet.calls), self.mesej()), (1, 0, 1))


class TestToken(unittest.TestCase):
    def test_sembilan_topik_mudah_kekal_pada_had_asal(self):
        for topik in kira.TOPIK[:9]:
            self.assertEqual(kira._max_token(topik), L.MAX_TOKENS_EXTRACT, topik)

    def test_topik_banyak_input_dapat_had_lebih_besar_mengikut_bilangan_medan(self):
        for topik in BERPAUT:
            banyak = len(format_spec.input_fields(topik))
            self.assertEqual(kira._max_token(topik), max(L.MAX_TOKENS_EXTRACT, L.EXTRACT_TOKENS_BASE + L.EXTRACT_TOKENS_PER_FIELD * banyak), topik)
        self.assertEqual(max(len(format_spec.input_fields(t)) for t in BERPAUT), 24)
        self.assertGreater(kira._max_token("ramalan"), 1000)

    def test_panggilan_haiku_memakai_had_topik(self):
        haiku = FakeHaiku([{}])
        kira.extract_inputs(haiku, "Kira ramalan berbilang tempoh", "ramalan")
        self.assertEqual(haiku.calls[0]["max_tokens"], kira._max_token("ramalan"))
        haiku = FakeHaiku([{}])
        kira.extract_inputs(haiku, "Kira margin kasar", "margin")
        self.assertEqual(haiku.calls[0]["max_tokens"], L.MAX_TOKENS_EXTRACT)

    def test_ekstraksi_rosak_topik_berpaut_kos_dicatat_satu_mesej(self):
        db = DB()
        try:
            from app import auth
            user = auth.add_user(db, "c@contoh.my", SEKARANG)
            room = quota.start_room(db, user, "k", SEKARANG)
            r = channel.answer(db, user, room, RAMALAN_SOALAN, SEKARANG, RECORDS, FakeHaiku(["bukan json"]), HARGA)
            self.assertFalse(r["ok"])
            row = db.one("SELECT message_count, tokens_used, clarify_count FROM rooms WHERE id=?", (room,))
            self.assertEqual((row["message_count"], row["tokens_used"], row["clarify_count"]), (1, 180, 0))
        finally:
            db.close()


class TestLajurKiraanSoalanPenjelasan(unittest.TestCase):
    def test_pangkalan_baharu_ada_lajur_dan_lalai_sifar(self):
        db = DB()
        try:
            self.assertIn("clarify_count", {r["name"] for r in db.all("PRAGMA table_info(rooms)")})
            db.execute("INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-22T00:00:00')")
            db.execute("INSERT INTO rooms (id, user_id, title, created_at) VALUES ('r','u','t','2026-10-22T00:00:00')")
            self.assertEqual(db.one("SELECT clarify_count FROM rooms")["clarify_count"], 0)
        finally:
            db.close()

    def test_pangkalan_lama_dinaikkan_dan_data_kekal(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lama.db")
            lama = sqlite3.connect(path)
            lama.executescript("""
CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);
CREATE TABLE rooms (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL,
  created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','closed')),
  message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0, last_message_at TEXT);
INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');
INSERT INTO rooms (id, user_id, title, created_at, message_count) VALUES ('r','u','lama','2026-10-01T00:00:00', 3);""")
            lama.commit()
            lama.close()
            baru = DB(path)
            try:
                r = baru.one("SELECT title, message_count, clarify_count FROM rooms WHERE id='r'")
                self.assertEqual((sulit.decrypt(r["title"]), r["message_count"], r["clarify_count"]), ("lama", 3, 0))  # tajuk lama disulitkan semasa naik taraf (2026-12-23); isi kekal
            finally:
                baru.close()
            DB(path).close()  # dibuka kali kedua tidak pecah


if __name__ == "__main__":
    unittest.main()
