"""Langkah kerja agent (Faz 2026-12-24): apa yang disorok, apa yang mesti kekal dalam ruangan, dan muat turun data saya."""
import json
from app import answer_a, api, auth, kerja, messages, persetujuan, projek, laporan, profil
from app.tests.fakes import FakeHaiku, good_reply
from app.tests.test_catatan import Memori, QJ
from app.tests.test_saluran_mesej import SEKARANG

ANGKA = {"id": "f1", "value": "RM1,000", "source": "Media, contoh.my", "source_url": "https://contoh.my", "data_year_month": "2025-02", "status": "sourced", "status_label": "Bersumber",
         "record_id": "r", "version": 1, "context": "Modal permulaan gerai"}


def butir(r, k):
    return [b for b in r["work"] if b["k"] == k]


class TestSorok(Memori):
    def test_langkah_sebenar_disimpan_disulitkan_dan_sama_selepas_muat_semula(self):
        r = self.tanya(QJ)
        ayat = [b["t"] for b in butir(r, "langkah")]
        self.assertEqual(ayat, [kerja.FAHAM, kerja.KAWASAN, kerja.CARI, kerja.TULIS, kerja.SEMAK])
        self.assertIn("data khusus Johor: tiada data", r["text"])  # pengguna sebut Johor: kekal dalam ruangan
        self.assertEqual(self.senarai()[-1]["work"], r["work"])
        self.assertIsNone(self.senarai()[0]["work"])
        self.assertNotIn("Johor", self.db.one("SELECT work FROM messages WHERE work IS NOT NULL")["work"])
        self.assertEqual(self.panggil("GET", "/api/rooms/" + self.room)[1]["messages"][-1]["work"], r["work"])

    def test_jurang_yang_ditanya_kekal_dan_yang_lain_disorok(self):
        data = {"figures": [ANGKA], "gaps": ["Sewa kedai bandar", "Gaji pembantu"], "industries": ["fnb"], "near_label": None, "question": "Berapa modal dan sewa gerai?"}
        self.assertEqual(kerja.tiada_ditanya(data, [ANGKA]), ["Sewa kedai bandar"])
        def ditanya(q, jurang, dipetik=()):
            return kerja.tiada_ditanya(dict(data, question=q, gaps=[jurang]), list(dipetik)) == [jurang]
        self.assertTrue(ditanya("Berapa kos gas food truck saya?", "Kos gas LPG dan bahan api penjana bulanan khusus trak makanan"))
        self.assertTrue(ditanya("Berapa sewa tapak?", "Sewa tapak taman food truck", [dict(ANGKA, context="Kadar minimum sewa tapak penjaja")]))
        self.assertTrue(ditanya("Berapa upah pembantu?", "Gaji tukang masak"))
        self.assertTrue(ditanya("Berapa modal gerai?", "Modal permulaan kiosk", [dict(ANGKA, context="Harga jualan")]))
        self.assertFalse(ditanya("Berapa modal gerai?", "Modal permulaan kiosk", [ANGKA]))
        self.assertFalse(ditanya("Berapa modal gerai di Selangor?", "Komisen GrabFood di Selangor", [ANGKA]))
        teks = answer_a.render({"data": good_reply()["data"], "opinion": None, "action": None}, dict(data, figures=[ANGKA]))[0]
        self.assertIn("Tiada data untuk: Sewa kedai bandar.", teks)
        self.assertNotIn("Gaji", teks)
        self.assertIn("Gaji pembantu", answer_a.render({"data": good_reply()["data"], "opinion": None, "action": None}, {k: v for k, v in data.items() if k != "question"})[0])

    def test_tiada_jurang_hilang_dan_angka_lama_membawa_sumber(self):
        from app.orchestrator import Route
        from app.pilih_lokasi import pilih_lokasi
        lama = dict(ANGKA, id="f2", status="stale", status_label="Lapuk", item="Sewa 2019", value="RM500")
        data = {"figures": [ANGKA, lama], "gaps": ["Jurang %d" % i for i in range(13)], "industries": ["fnb"], "question": "modal"}
        w = kerja.bina(Route("A"), pilih_lokasi("modal", None, None, None), False, data, [ANGKA], 2)
        self.assertEqual(kerja.bilangan_tiada(w), 13)
        self.assertEqual([(b["item"], b["f"]["value"], b["f"]["source"], b["f"]["status_label"]) for b in w if b["k"] == "lama"], [("Sewa 2019", "RM500", "Media, contoh.my", "Lapuk")])
        tertulis = "Tiada data untuk: Jurang 11; Jurang 12."  # yang tertulis dalam jawapan sahaja dikecualikan; "Jurang 1" tetap masuk panel
        w2 = kerja.bina(Route("A"), pilih_lokasi("modal", None, None, None), False, data, [ANGKA], 0, teks=tertulis)
        self.assertEqual(kerja.bilangan_tiada(w2), 11)
        self.assertIn("Jurang 1", [b["a"][0] for b in w2 if b["k"] == "tiada"])
        self.assertIn({"k": "langkah", "t": kerja.BUANG, "a": [2]}, w)
        self.assertEqual([b for b in kerja.bina(Route("A"), pilih_lokasi("modal", None, None, None), False, data, [ANGKA, lama], 0) if b["k"] == "lama"], [])

    def test_permintaan_ingat_masih_dijawab_dalam_ruangan(self):
        self.izin()
        self.assertIn("Saya catat ini", self.tanya("Ingat, jawab pendek. " + QJ)["text"])

    def test_hasil_dan_laporan_membawa_data_yang_tiada(self):
        w = [kerja.langkah(kerja.TULIS), {"k": "tiada", "t": "{0}", "a": ["Gaji pembantu"]}, {"k": "catatan", "label": "Status", "v": "x"}]
        messages.save_message(self.db, self.a, self.room, "user", "soalan", SEKARANG)
        mid = messages.save_message(self.db, self.a, self.room, "assistant", "jawapan", SEKARANG, model="haiku", work=w)
        pid = projek.cipta(self.db, self.a, "P", SEKARANG)
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        self.assertEqual(projek.hasil(self.db, self.a, hid)["work"], w[:2])  # catatan memori tidak disalin, supaya ia tidak kekal selepas dipadam
        lid = laporan.cipta(self.db, self.a, pid, "L", [hid], "", SEKARANG)
        self.assertEqual(laporan.buka(self.db, self.a, lid)["blocks"][0]["missing"], [w[1]])


class TestMuatTurun(Memori):
    KATA = "kata laluan ujian yang panjang"

    def setUp(self):
        super().setUp()
        for u in (self.a, self.b):
            self.db.execute("UPDATE users SET password_hash=?, totp_secret_enc='RAHSIA2FA' WHERE id=?", (auth.hash_password(self.KATA), u))

    def test_semua_data_sendiri_sahaja_dan_tanpa_rahsia(self):
        self.izin()
        profil.simpan_butiran(self.db, self.a, {"purpose": "sudah", "product": "kuih lapis", "ssm_number": "202301012345"})
        self.tanya("Saya jual kerepek. Modal saya RM5000. " + QJ)
        mid = self.senarai()[-1]["id"]
        pid = projek.cipta(self.db, self.a, "Projek raya", SEKARANG)
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        laporan.cipta(self.db, self.a, pid, "Laporan raya", [hid], "lokasi gerai", SEKARANG)
        projek.cipta(self.db, self.b, "Milik B", SEKARANG)
        s, r = self.panggil("POST", "/api/account/export", {"password": self.KATA})
        self.assertEqual(s, 200, r)
        teks = json.dumps(r, ensure_ascii=False)
        for ada in ("a@contoh.my", "kuih lapis", "202301012345", "Johor", "Projek raya", "Laporan raya", "lokasi gerai", "Modal permulaan gerai pasar malam", "RM5000", "Memori agent"):
            self.assertIn(ada, teks)
        for tiada in ("Milik B", "b@contoh.my", "RAHSIA2FA", "scrypt", self.a):
            self.assertNotIn(tiada, teks)

    def test_kata_laluan_wajib_dan_cubaan_dihadkan(self):
        self.assertEqual(self.panggil("POST", "/api/account/export", {})[0], 400)
        self.assertEqual(self.app.handle("POST", "/api/account/export", {"password": self.KATA}, None)[0], 401)
        for _ in range(auth.LOGIN_ATTEMPTS_PER_EMAIL):
            s = self.panggil("POST", "/api/account/export", {"password": "salah"})[0]
        self.assertEqual(self.panggil("POST", "/api/account/export", {"password": self.KATA})[0], 429)

    def test_liputan_dikira_daripada_data(self):
        r = self.panggil("GET", "/api/coverage")[1]["industries"]
        self.assertEqual(len(r), 10)
        self.assertEqual([i["name"] for i in r if i["costs"]][:2], ["Makanan dan minuman", "Fesyen"])
        self.assertFalse(all(i["costs"] for i in r))


class TestBarisJurang(Memori):
    def test_baris_jurang_tidak_dibuang_oleh_semakan_salinan(self):
        from app import validation
        nama = "Fi lesen food truck semasa pihak berkuasa tempatan di Selangor iaitu MBPJ, MBSA, MBSJ dan MPKJ"
        baris = "Tiada data untuk: %s." % nama
        teks = "Modal gerai RM1,000.\n" + baris
        self.assertIn(baris, validation.check(teks, [], [nama], lindung=[baris]).text)
        self.assertNotIn(baris, validation.check(teks, [], [nama]).text)
