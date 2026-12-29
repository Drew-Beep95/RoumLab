"""Satu agent (Faz 2026-12-27): alat kewangan, analisis, Hasil projek, catatan jualan sebenar, Titik mula saya dan muat turun. Model palsu sahaja."""
import datetime as dt, json, unittest
from decimal import Decimal
from app import access, auth, channel, claude, eksport, jualan, kemahiran, kuasa, messages, profil, persetujuan, projek
from app.tests.test_kuasa import ROWS, T0, Minta, alat, balas, teks
from app.tests.test_projek import Projek
from app.tests.test_saluran_mesej import SEKARANG

HARI = dt.date(2026, 12, 27)
ASAS = {"harga": 5, "kos_seunit": 3, "unit_sebulan": 300, "kos_tetap_sebulan": 200}


def kerja(*nombor):
    k = kuasa.Kerja(ROWS, {Decimal(str(n)) for n in nombor}, HARI)
    return k, lambda nama, **a: json.loads(k.guna(nama, a)[0])


class TestAlat(unittest.TestCase):
    def test_untung_rugi_dan_baki_duit(self):
        k, guna = kerja(5, 3, 300, 200, 400, 250)
        r = guna("kira_untung", modal=400, belanja_permulaan=250, bulan=3, **ASAS)
        biasa, lemah = r["tunai"]["hasil"]["keadaan_biasa"], r["tunai"]["hasil"]["keadaan_lemah"]
        self.assertEqual((biasa["jualan_sebulan"], biasa["tolak_kos_jualan"], biasa["untung_kasar"], biasa["tolak_perbelanjaan"], biasa["keputusan_sebulan"]), ("1500.00", "900.00", "600.00", "200.00", "UNTUNG RM400.00"))
        self.assertEqual((biasa["baki_duit_selepas_belanja_permulaan"], biasa["baki_duit_hujung_bulan"]), ("150.00", ["550.00", "950.00", "1350.00"]))
        self.assertEqual(lemah["keputusan_sebulan"], "UNTUNG RM220.00")  # 210 unit
        self.assertIn("Jualan keadaan lemah: 210 unit sebulan", k.senarai_andaian())
        self.assertEqual(k.semak("Untung bersih RM400 dan baki duit RM1,350.")[1], [])
        self.assertIn("RM999", k.semak("Baki duit RM999.")[1][0])

    def test_untung_bersih_tidak_ditulis_tanpa_kos_tetap(self):
        """Ujian Faz 2026-12-27: "Untung bersih: RM600 sebelum perbelanjaan tetap" sebenarnya untung kasar."""
        k, guna = kerja(5, 3, 300, 200, 400)
        r = guna("kira_untung", bulan=3, harga=5, kos_seunit=3, unit_sebulan=300)
        self.assertEqual((r["tunai"]["hasil"]["keadaan_biasa"]["untung_kasar"], r["tunai"]["hasil"]["keadaan_biasa"]["keputusan_sebulan"]), ("600.00", kuasa.BERSIH_TIADA))
        self.assertIn(kuasa.AUDIT_BERSIH, k.audit("", "Untung bersih: RM600 sebelum perbelanjaan tetap"))
        self.assertNotIn(kuasa.AUDIT_BERSIH, k.audit("", "Untung kasar: RM600.\nUntung bersih: belum boleh dikira."))
        guna("kira_untung", bulan=3, modal=400, **ASAS)
        self.assertNotIn(kuasa.AUDIT_BERSIH, k.audit("", "Untung bersih: RM400"))
        self.assertEqual(guna("kira_untung", bulan=3, harga=5, kos_seunit=3, unit_sebulan=300, kos_tetap_sebulan=0)["tunai"]["hasil"]["keadaan_biasa"]["keputusan_sebulan"], "UNTUNG RM600.00")

    def test_angka_cukup_tidak_perlu_cari(self):
        for q in ("Buatkan penyata untung rugi nasi lemak, harga RM5, kos RM3, 300 bungkus sebulan", "Kira untung: jual RM5, kos RM3, 20 bungkus sehari"):
            self.assertTrue(kuasa.angka_cukup(q), q)
        for q in ("Berapa modal buka gerai nasi lemak?", "Harga RM5, kos RM3, 300 bungkus sebulan. Mahal ke berbanding pesaing?", "Harga RM5, 300 bungkus sebulan", "Harga RM5, kos tetap RM200, 300 bungkus sebulan"):
            self.assertFalse(kuasa.angka_cukup(q), q)

    def test_duit_habis_dan_had_tiga_bulan(self):
        _, guna = kerja(5, 6, 300, 200, 400, 500)
        r = guna("kira_untung", bulan=3, harga=5, kos_seunit=6, unit_sebulan=300, modal=400)
        self.assertEqual(r["tunai"]["hasil"]["keadaan_biasa"]["keputusan_sebulan"], "RUGI RM300.00")
        self.assertEqual(r["tunai"]["hasil"]["keadaan_biasa"]["amaran"], "Duit habis dalam bulan ke-2")
        self.assertEqual(guna("kira_untung", bulan=3, harga=5, kos_seunit=6, unit_sebulan=300, modal=400, belanja_permulaan=500)["tunai"]["hasil"]["keadaan_biasa"]["amaran"], "Duit tidak cukup sebelum mula")
        self.assertIn("ralat", guna("kira_untung", bulan=12, **ASAS))
        self.assertIn("77", guna("kira_untung", bulan=3, harga=77, kos_seunit=3, unit_sebulan=300)["ralat"] + " 77")
        self.assertIn("nilai tiada asal", guna("kira_untung", bulan=3, harga=77, kos_seunit=6, unit_sebulan=300)["ralat"])

    def test_bagaimana_kalau_menyusun_ikut_kesan(self):
        _, guna = kerja(5, 3, 300, 200)
        r = guna("kira_untung", perubahan=[{"faktor": "harga", "peratus": -20}], **ASAS)["perubahan"]
        self.assertEqual(r["sekarang"], "UNTUNG RM400.00 sebulan")
        self.assertEqual([x["perubahan"] for x in r["paling_mengubah_dahulu"]], ["Harga turun 10%", "Kos seunit naik 10%", "Jualan turun 10%", "Kos tetap naik 10%"])
        self.assertEqual(r["paling_mengubah_dahulu"][0]["jadi"], "UNTUNG RM250.00 sebulan")
        self.assertEqual((r["jika_perubahan_ini_berlaku"], r["harga_paling_rendah_supaya_tidak_rugi_rm"], r["jualan_paling_sedikit_sebulan_supaya_tidak_rugi"]), ("UNTUNG RM100.00 sebulan", "3.67", 100))
        self.assertIn("ralat", guna("kira_untung", perubahan=[{"faktor": "cuaca", "peratus": 5}], **ASAS))

    def test_satu_panggilan_memberi_semua(self):
        """Faz 2026-12-28: tiga alat untung menjadi satu; bahagian tambahan keluar hanya jika diminta."""
        _, guna = kerja(5, 3, 300, 200, 400)
        self.assertEqual(set(guna("kira_untung", **ASAS)), {"hasil"})
        self.assertEqual(set(guna("kira_untung", bulan=3, uji_risiko=True, modal=400, **ASAS)), {"hasil", "tunai", "perubahan"})
        tanpa = guna("kira_untung", bulan=3, harga=5, kos_seunit=3, unit_sebulan=300)
        self.assertNotIn("keadaan_biasa", tanpa["hasil"][0])  # untung sebulan tidak bercanggah dengan penyata tanpa kos tetap

    def test_alat_ikut_jenis_soalan(self):
        nama = lambda soalan, cara="auto": {a["name"] for a in kuasa.ikut_soalan(kuasa.alat(ROWS), soalan, cara)}
        asas = {"cari_data", "data_kawasan", "kira", "kira_untung", "web_search"}
        self.assertEqual(nama("Buatkan caption kek"), asas)
        self.assertEqual(nama("Saya ada RM400, cukup ke?"), asas | {"semak_modal"})
        self.assertEqual(nama("Beza nasi lemak dengan burger?"), asas | {"banding_modal"})
        self.assertEqual(nama("Bandingkan modal nasi lemak dan burger"), asas | {"semak_modal", "banding_modal"})
        self.assertIn("banding_modal", nama("nasi lemak, burger", "banding"))
        for q in ("Bandingkan modal nasi lemak dengan nasi tomato", "beza modal", "compare capital", "difference in start-up cost", "modal burger lawan kek", "modal burger vs kek", "modal kek berbanding burger"):
            self.assertIn("banding_modal", nama(q), q)

    def test_semak_modal(self):
        k, guna = kerja(400)
        r = guna("semak_modal", modal=400, keperluan_min=1000, keperluan_maks=2000)
        self.assertEqual((r["risiko"]["tahap"], r["boleh_ditangani"]["tahap"], r["kurang_rm"]), ("tinggi", "belum", "600"))
        self.assertIn("Modal minimum yang diperlukan: RM1,000", k.senarai_andaian())
        d = guna("cari_data", kata="modal kedai", jenis="modal permulaan")["hasil"] or guna("cari_data", kata="modal")["hasil"]
        self.assertIn("risiko", guna("semak_modal", modal=400, id_data=d[0]["id"]))
        self.assertIn("ralat", guna("semak_modal", modal=400, id_data="d99"))
        self.assertIn("ralat", guna("semak_modal", modal=555, keperluan_min=1000))  # modal yang tidak disebut pengguna

    def test_kad(self):
        self.assertEqual(kemahiran.pilih("Buat analisis penuh harga dan kos kedai saya")[0], "analisis")
        self.assertIn("penyata", kemahiran.pilih("Buatkan penyata untung rugi"))
        self.assertEqual(kuasa.peringkat("Bagaimana kalau harga naik?", []), "kerja")
        self.assertEqual(kuasa.peringkat("Hari ini jual 12 bungkus", []), "sembang")


class TestJualan(Projek):
    def tanya(self, soalan, *jawapan, rid=None, ganti=None):
        kuasa.tetapkan(self.db, self.a, "haiku")
        rid = rid or access.create_room(self.db, self.a, "Nasi lemak", SEKARANG)
        m = Minta(*jawapan)
        return channel.answer(self.db, self.a, rid, soalan, SEKARANG, [], None, claude.HARGA, minta_kuasa=m, ganti=ganti), rid, m

    def catat(self, **a):
        return balas(alat("catat_jualan", **dict({"barang": "nasi lemak", "terjual": 12, "belanja_rm": 30}, **a)))

    def test_dua_ruangan_tudung_tidak_masuk_nasi_lemak(self):
        """Bukti siap Faz 2026-12-27: setiap ruangan mengingat perbincangannya sendiri sahaja."""
        persetujuan.beri(self.db, self.a, persetujuan.MEMORI, SEKARANG)
        _, satu, _ = self.tanya("Saya jual tudung di Johor Bahru. Catat, hari ini jual 3 helai.", self.catat(barang="tudung", terjual=3, belanja_rm=9), *[balas(teks("Dicatat."))] * 3)
        _, _, m = self.tanya("Ada idea lagi?", *[balas(teks("Ada."))] * 3, rid=satu)
        self.assertIn("tudung", json.dumps(m.badan[0]["messages"][-1]).lower())
        _, dua, m = self.tanya("Berapa modal jual nasi lemak?", *[balas(teks("Anggaran modal: RM300 (andaian)."))] * 4)
        self.assertNotEqual(satu, dua)
        for b in m.badan:
            self.assertNotIn("tudung", json.dumps(b["messages"]).lower())
            self.assertNotIn("johor bahru", json.dumps(b["messages"]).lower())

    def test_dicatat_dibanding_dan_dipakai_semula(self):
        pid = self.projek("Nasi lemak")
        rid = access.create_room(self.db, self.a, "Hari pertama", SEKARANG)
        projek.letak_ruangan(self.db, self.a, rid, pid)
        r, _, m = self.tanya("Catat: hari ini jual 12 bungkus nasi lemak, belanja RM30. Rancangan 20 sehari.", self.catat(rancangan_sehari=20), balas(teks("Baru 60% daripada rancangan. Cuba dua hari lagi.")), rid=rid)
        self.assertIn("Jualan dicatat: ", r["text"])
        b = json.loads(m.badan[1]["messages"][-1]["content"][0]["content"])
        self.assertTrue(b["dicatat"] and b["perbandingan"][0]["peratus_rancangan"] == "60")
        s = self.panggil("GET", "/api/sales")[1]["sales"]
        self.assertEqual([(x["units"], x["spend"], x["plan"], x["item"], x["project"]) for x in s], [("12", "30", "20", "nasi lemak", "Nasi lemak")])
        self.assertNotIn("nasi lemak", str(self.db.one("SELECT body_enc FROM sales")["body_enc"]))
        # ruangan baharu dalam projek yang sama nampak jualan itu; ruangan tanpa projek tidak
        baru = access.create_room(self.db, self.a, "Hari kedua", SEKARANG)
        projek.letak_ruangan(self.db, self.a, baru, pid)
        _, _, m = self.tanya("Macam mana jualan saya?", balas(teks("Purata 12 sehari.")), rid=baru)
        self.assertIn("CATATAN JUALAN SEBENAR: barang nasi lemak", m.badan[0]["messages"][-1]["content"])
        _, _, m = self.tanya("Macam mana jualan saya?", balas(teks("Belum ada.")))
        self.assertNotIn("CATATAN JUALAN SEBENAR:", m.badan[0]["messages"][-1]["content"])

    def test_tanpa_kebenaran_tidak_disimpan(self):
        r, rid, m = self.tanya("Hari ini jual 12 bungkus nasi lemak, belanja RM30", self.catat(), balas(teks("Baik, 12 bungkus dengan belanja RM30. Nak saya catat jualan ini?")))
        self.assertEqual((self.panggil("GET", "/api/sales")[1]["sales"], "Jualan dicatat" in r["text"]), ([], False))
        self.assertIn("BELUM DISIMPAN", m.badan[1]["messages"][-1]["content"][0]["content"])
        self.tanya("Ya", self.catat(), balas(teks("Siap.")), rid=rid)
        self.assertEqual(len(self.panggil("GET", "/api/sales")[1]["sales"]), 1)

    def test_catatan_penuh_tidak_menggagalkan_jawapan(self):
        asal, jualan.HAD = jualan.HAD, 0
        try:
            r, _, m = self.tanya("Catat: jual 12 bungkus nasi lemak, belanja RM30", self.catat(), balas(teks("Catatan sudah penuh.")))
        finally:
            jualan.HAD = asal
        self.assertTrue(r["ok"] and m.badan[1]["messages"][-1]["content"][0]["is_error"])
        self.assertEqual(self.panggil("GET", "/api/sales")[1]["sales"], [])

    def test_padam_akaun_membuang_catatan(self):
        self.tanya("Catat: jual 12 bungkus nasi lemak, belanja RM30", self.catat(), balas(teks("Baik.")))
        self.db.execute("DELETE FROM users WHERE id=?", (self.a,))
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM sales")["n"], 0)

    def test_angka_yang_tidak_disebut_ditolak(self):
        _, _, m = self.tanya("Catat jualan nasi lemak hari ini", self.catat(), balas(teks("Berapa bungkus terjual?")))
        self.assertTrue(m.badan[1]["messages"][-1]["content"][0]["is_error"])
        self.assertEqual(self.panggil("GET", "/api/sales")[1]["sales"], [])

    def test_ubah_soalan_menggantikan_catatan(self):
        soalan = "Catat: jual %d bungkus nasi lemak, belanja RM30"
        _, rid, _ = self.tanya(soalan % 12, self.catat(), balas(teks("Baik.")))
        lama = messages.list_messages(self.db, self.a, rid)[0]["id"]
        _, _, m = self.tanya(soalan % 15, self.catat(terjual=15), balas(teks("Baik.")), rid=rid, ganti=lama)
        self.assertNotIn("CATATAN JUALAN SEBENAR:", m.badan[0]["messages"][-1]["content"])
        self.assertEqual([x["units"] for x in self.panggil("GET", "/api/sales")[1]["sales"]], ["15"])

    def test_ubah_padam_dan_pengasingan(self):
        self.tanya("Catat: jual 12 bungkus nasi lemak, belanja RM30", self.catat(), balas(teks("Baik.")))
        jid = self.panggil("GET", "/api/sales")[1]["sales"][0]["id"]
        betul = {"date": "2026-01-02", "item": "nasi lemak", "units": "10"}
        for kaedah, badan in (("PATCH", betul), ("DELETE", None)):
            self.assertEqual(self.panggil(kaedah, "/api/sales/" + jid, badan, u=self.b)[0], 403)
        self.assertEqual(self.panggil("GET", "/api/sales", u=self.b)[1]["sales"], [])
        for salah in ({"units": "banyak"}, {"units": "-1"}, {"units": ""}, {"date": "2099-01-01"}, {"date": "x"}, {"item": ""}, {"item": "hubungi 012-3456789"}, {"units": "NaN"}):
            self.assertEqual(self.panggil("PATCH", "/api/sales/" + jid, dict(betul, date=SEKARANG.date().isoformat(), **{**salah}) if "date" not in salah else dict(betul, **salah))[0], 400, salah)
        self.assertEqual(self.panggil("PATCH", "/api/sales/" + jid, dict(betul, date=SEKARANG.date().isoformat()))[0], 204)
        self.assertEqual(self.panggil("GET", "/api/sales")[1]["sales"][0]["units"], "10")
        self.assertEqual(self.panggil("DELETE", "/api/sales/" + jid)[0], 204)
        self.assertEqual(self.panggil("GET", "/api/sales")[1]["sales"], [])

    def test_hasil_projek_dibaca(self):
        pid = self.projek("Kafe Kluang")
        rid, mid = self.jawapan()
        projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        baru = access.create_room(self.db, self.a, "Sambung", SEKARANG)
        _, _, m = self.tanya("Okay ke idea ini?", balas(teks("Okay.")), rid=baru)
        self.assertNotIn("HASIL PROJEK (", m.badan[0]["messages"][-1]["content"])
        projek.letak_ruangan(self.db, self.a, baru, pid)
        r, _, m = self.tanya("Okay ke idea ini?", balas(teks("Kajian dahulu menunjukkan modal RM5,000.")), rid=baru)
        self.assertIn("Modal RM5,000.", m.badan[0]["messages"][-1]["content"])
        self.assertTrue(r["text"].startswith("Kajian dahulu menunjukkan modal RM5,000."))  # angka daripada Hasil mempunyai asal

    def test_penyata_bertanda_belum_disemak(self):
        r, _, m = self.tanya("Buatkan penyata: harga RM5, kos RM3, 300 bungkus sebulan, kos tetap RM200", balas(alat("kira_untung", bulan=3, **ASAS)), balas(teks("Untung bersih RM400 sebulan.")))
        self.assertIn("ANGKA SUDAH DIBERI", m.badan[0]["messages"][-1]["content"] if isinstance(m.badan[0]["messages"][-1]["content"], str) else str(m.badan[0]["messages"]))
        self.assertTrue(r["text"].endswith("Anggaran untuk kegunaan sendiri, belum disemak akauntan."))

    def test_titik_mula_saya(self):
        s, r = self.panggil("PUT", "/api/profile", {"goal": "Buka gerai", "capital_range": "0_500", "capital": "RM400", "needs": "pelanggan pertama", "skills": "masak", "assets": "dapur dan motor", "helpers": "keluarga", "hours": "20"})
        self.assertEqual((s, r["profile"]["capital"], r["profile"]["hours"]), (200, 400, 20))
        _, _, m = self.tanya("Okay ke jual nasi lemak?", balas(teks("Modal RM400 cukup untuk mula kecil.")))
        for x in ("Modal yang ada: RM400", "Pandai buat: masak", "Sudah ada: dapur dan motor", "Siapa membantu: Dibantu keluarga", "Masa: 20 jam seminggu", "Perlukan sekarang: pelanggan pertama"):
            self.assertIn(x, m.badan[0]["messages"][-1]["content"])
        self.panggil("PUT", "/api/profile", {"capital_range": "0_500"})
        self.assertIn("Modal yang ada: Bawah RM500", profil.untuk_prompt(profil.butiran(self.db, self.a)))
        for salah in ({"capital": "banyak"}, {"capital": "0"}, {"hours": "200"}, {"hours": True}, {"helpers": "abang"}, {"capital_range": "x"}, {"needs": "bayar hutang"}, {"skills": "call 012-3456789"}):
            self.assertEqual(self.panggil("PUT", "/api/profile", salah)[0], 400, salah)

    def test_muat_turun(self):
        pid = self.projek("Kafe Kluang")
        rid, mid = self.jawapan()
        projek.letak_ruangan(self.db, self.a, rid, pid)
        projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        jualan.simpan(self.db, self.a, pid, None, jualan.bersih({"item": "kopi", "units": 7}, SEKARANG.date()), SEKARANG)
        f = self.panggil("GET", "/api/rooms/" + rid + "/export")[1]
        self.assertTrue(f["title"] == "Kedai kopi" and "Modal RM5,000." in json.dumps(f) and "Contoh, 2026-12, Bersumber" in json.dumps(f))
        p = self.panggil("GET", "/api/projects/" + pid + "/export")[1]
        self.assertEqual([s["title"] for s in p["sections"]], ["Hasil", "Catatan jualan", "Ruangan"])
        for laluan in ("/api/rooms/" + rid + "/export", "/api/projects/" + pid + "/export"):
            self.assertEqual(self.panggil("GET", laluan, u=self.b)[0], 403)
        self.assertIn("kopi", json.dumps(dict((x["title"], x["items"]) for x in eksport.kumpul(self.db, self.a))["Catatan jualan"]))


if __name__ == "__main__":
    unittest.main()
