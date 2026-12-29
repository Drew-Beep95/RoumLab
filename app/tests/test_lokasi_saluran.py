"""Sambungan lokasi ke saluran soalan (dibina 2026-12-22; dokumen 2 bahagian 4.4 dan dokumen 8 bahagian 3.1)."""
import os, unittest
from unittest import mock
from app import kerja, flow, gate, messages, persetujuan, pilih_lokasi, profil, sulit
from app.tests.fakes import FakeHaiku, good_reply
from app.tests.test_saluran_mesej import Asas, HARGA, SEKARANG

ALIRAN = "nak buka kedai makan katering"  # aliran F&B: cara jual disebut, negeri tidak disebut
UMUM = "Jawapan ini umum untuk seluruh Malaysia"


class Lokasi(Asas):
    def ruangan(self):
        return messages.get_room_context(self.db, self.a, self.room)["location"]

    def jawapan(self):
        return self.senarai()[-1]

    def tanya_aliran(self, q=ALIRAN):
        haiku = FakeHaiku([good_reply()])
        r = self.tanya(q, haiku)
        self.assertTrue(r["ok"], r)
        return r, haiku.calls[0]["user"]


class TestTempatDalamSoalan(Lokasi):
    def test_negeri_dalam_soalan_dipakai_oleh_data_aliran(self):
        r, prompt = self.tanya_aliran(ALIRAN + " di Johor")
        self.assertIn("(Johor)", prompt)  # baris negeri Johor daripada KB
        self.assertNotIn(UMUM, r["text"])
        j = self.jawapan()
        self.assertEqual((j["location_state"], j["location_district"], j["location_source"]), ("Johor", None, "question"))
        self.assertEqual(self.ruangan(), ("Johor", None))  # kekal dalam ruangan untuk soalan susulan

    def test_lokasi_hanya_pada_mesej_jawapan(self):
        self.tanya_aliran(ALIRAN + " di Johor")
        pengguna = self.senarai()[0]
        self.assertEqual((pengguna["role"], pengguna["location_state"], pengguna["location_source"]), ("user", None, None))

    def test_alias_kl_dipadankan_dengan_nama_negeri_kb(self):
        r, prompt = self.tanya_aliran(ALIRAN + " di KL")
        self.assertIn("(KL)", prompt)  # KB menamakan negeri ini KL, DOSM menamakannya W.P. Kuala Lumpur
        self.assertEqual(self.jawapan()["location_state"], "W.P. Kuala Lumpur")
        self.assertNotIn("W.P. Kuala Lumpur, W.P. Kuala Lumpur", r["text"])
        self.assertNotIn("tiada data", r["text"].split("\n\n")[-1])  # negeri dan daerah sama: tiada nota daerah yang mengelirukan

    def test_pulau_pinang_dipadankan_dengan_penang(self):
        _, prompt = self.tanya_aliran(ALIRAN + " di Pulau Pinang")
        self.assertIn("(Penang)", prompt)

    def test_daerah_dalam_soalan_data_peringkat_negeri_dan_daerah_tiada_data(self):
        r, prompt = self.tanya_aliran(ALIRAN + " di Petaling")
        self.assertIn("(Selangor)", prompt)
        self.assertIn("Data kawasan setakat peringkat negeri (Selangor); data khusus Petaling: tiada data.", r["text"])
        j = self.jawapan()
        self.assertEqual((j["location_state"], j["location_district"]), ("Selangor", "Petaling"))
        self.assertEqual(self.ruangan(), ("Selangor", "Petaling"))

    def test_negeri_tanpa_baris_dalam_kb_tidak_meminjam_jadual_negeri_lain(self):
        r, prompt = self.tanya_aliran(ALIRAN + " di Kedah")
        self.assertNotIn("(Kedah)", prompt)  # tiada jadual negeri lain dilabel Kedah
        self.assertIn("Data dalam jawapan ini untuk seluruh Malaysia; data khusus Kedah: tiada data.", r["text"])
        j = self.jawapan()
        self.assertEqual((j["location_state"], j["location_source"]), (None, "none"))  # tiada lokasi dipakai oleh jawapan
        self.assertEqual(self.ruangan(), ("Kedah", None))  # tetapi itu niat pengguna, jadi kekal untuk soalan susulan

    def test_industri_tanpa_data_negeri_menyatakan_data_kawasan_tiada(self):
        r = self.tanya("Berapa modal buka pusat tuisyen di Selangor?")
        self.assertTrue(r["ok"], r)
        self.assertIn("Data dalam jawapan ini untuk seluruh Malaysia; data khusus Selangor: tiada data.", r["text"])
        self.assertEqual((self.jawapan()["location_state"], self.jawapan()["location_source"]), (None, "none"))
        self.assertEqual(self.ruangan(), ("Selangor", None))

    def test_beberapa_tempat_jawapan_umum_dan_ruangan_tidak_berubah(self):
        r, prompt = self.tanya_aliran(ALIRAN + " di Johor dan Perak")
        self.assertNotIn("(Johor)", prompt)
        self.assertNotIn("(Perak)", prompt)
        self.assertIn("Anda menyebut beberapa tempat; jawapan ini untuk seluruh Malaysia", r["text"])
        self.assertEqual(self.ruangan(), (None, None))

    def test_tiada_lokasi_jawapan_umum_dan_negeri_ditanya_sekali(self):
        r, _ = self.tanya_aliran()
        self.assertIn(UMUM, r["text"])
        self.assertEqual(r["text"].count("Di negeri mana"), 1)
        self.assertEqual((self.jawapan()["location_state"], self.jawapan()["location_source"]), (None, "none"))
        self.assertEqual(self.ruangan(), (None, None))
        r2, _ = self.tanya_aliran()  # tidak dijawab: tidak diulang
        self.assertNotIn("Di negeri mana", r2["text"])

    def test_jawapan_negeri_dalam_mesej_seterusnya_dipakai_dan_kekal(self):
        self.tanya_aliran()  # ditanya negeri
        r, prompt = self.tanya_aliran(ALIRAN + " Kelantan")
        self.assertIn("(Kelantan)", prompt)
        self.assertNotIn("Di negeri mana", r["text"])
        self.assertEqual(self.ruangan(), ("Kelantan", None))

    def test_bukan_aliran_tanpa_tempat_juga_ditanya_sekali(self):
        r = self.tanya()
        self.assertEqual(r["text"].count("Di negeri mana"), 1)
        self.assertNotIn("Di negeri mana", self.tanya()["text"])

    def test_lokasi_dari_profil_tidak_ditanya(self):
        profil.save_profile(self.db, self.a, state="Selangor")
        r, _ = self.tanya_aliran()
        self.assertNotIn("Di negeri mana", r["text"])


class TestLokasiRuangan(Lokasi):
    def test_lokasi_ruangan_kekal_untuk_soalan_susulan_sehingga_pengguna_menyebut_tempat_lain(self):
        self.tanya_aliran(ALIRAN + " di Johor")
        r, prompt = self.tanya_aliran()  # susulan tanpa tempat
        self.assertIn("(Johor)", prompt)
        self.assertEqual(self.jawapan()["location_source"], "room")
        self.assertNotIn("Lokasi yang dipakai", r["text"])  # pengguna sendiri memilih tempat itu dalam ruangan ini
        self.tanya_aliran(ALIRAN + " di Perak")  # tukar tempat
        self.assertEqual(self.ruangan(), ("Perak", None))
        _, prompt = self.tanya_aliran()
        self.assertIn("(Perak)", prompt)

    def test_penolakan_tidak_menukar_lokasi_ruangan(self):
        r = self.tanya("Saya nak labur RM10,000 di Johor. Patutkah saya?")
        self.assertFalse(r["ok"])
        self.assertEqual(self.ruangan(), (None, None))

    def test_lokasi_ruangan_tersilap_diabaikan(self):
        messages.set_room_context(self.db, self.a, self.room, location=("Planet Marikh", None))
        r, _ = self.tanya_aliran()
        self.assertIn(UMUM, r["text"])


class TestProfilDanIngatan(Lokasi):
    def test_profil_dipakai_dan_dinyatakan_dengan_sumbernya(self):
        profil.save_profile(self.db, self.a, state="Selangor", district="Petaling")
        r, prompt = self.tanya_aliran()
        self.assertIn("(Selangor)", prompt)
        self.assertIn("Lokasi yang dipakai: Petaling, Selangor (daripada profil anda). Sebut tempat lain dalam soalan untuk menukarnya.", r["text"])
        self.assertIn("data khusus Petaling: tiada data", r["text"])
        j = self.jawapan()
        self.assertEqual((j["location_state"], j["location_district"], j["location_source"]), ("Selangor", "Petaling", "profile"))
        self.assertEqual(self.ruangan(), (None, None))  # profil hanya cadangan lalai, bukan pilihan pengguna dalam ruangan

    def test_kawasan_ruangan_lain_tidak_dibawa(self):
        persetujuan.beri(self.db, self.a, persetujuan.MEMORI, SEKARANG)
        pilih_lokasi.ingat_lokasi(self.db, self.a, "Johor")
        r, prompt = self.tanya_aliran()
        self.assertNotIn("(Johor)", prompt)
        self.assertNotIn("kawasan terakhir", r["text"])

    def test_profil_didahulukan_daripada_ingatan(self):
        profil.save_profile(self.db, self.a, state="Perak")
        persetujuan.beri(self.db, self.a, persetujuan.MEMORI, SEKARANG)
        pilih_lokasi.ingat_lokasi(self.db, self.a, "Johor")
        _, prompt = self.tanya_aliran()
        self.assertIn("(Perak)", prompt)
        self.assertNotIn("(Johor)", prompt)

    def test_tempat_dalam_soalan_mengatasi_profil(self):
        profil.save_profile(self.db, self.a, state="Perak")
        _, prompt = self.tanya_aliran(ALIRAN + " di Sabah")
        self.assertIn("(Sabah)", prompt)
        self.assertEqual(self.jawapan()["location_source"], "question")

    def test_profil_dan_ingatan_lalai_tidak_dibebel_pada_jawapan_bukan_aliran(self):
        profil.save_profile(self.db, self.a, state="Selangor", district="Petaling")
        r = self.tanya("Berapa modal buka pusat tuisyen?")
        self.assertTrue(r["ok"], r)
        self.assertNotIn("tiada data", r["text"])  # tiada apa yang dipakai senyap, jadi tiada apa untuk dinyatakan
        self.assertNotIn("Petaling", r["text"])
        self.assertEqual(self.jawapan()["location_source"], "none")

    def test_negeri_profil_tanpa_baris_kb_dinyatakan_tiada_data(self):
        profil.save_profile(self.db, self.a, state="Kedah")
        r, prompt = self.tanya_aliran()
        self.assertNotIn("(Kedah)", prompt)
        self.assertNotIn("Kedah", r["text"])  # cadangan lalai yang tidak dipakai: dinyatakan dalam langkah kerja (Faz 2026-12-24)
        self.assertIn({"k": "kawasan", "t": kerja.TIADA_KAWASAN, "a": ["Kedah"]}, r["work"])

    def test_profil_tersilap_tidak_menjatuhkan_soalan(self):
        profil.save_profile(self.db, self.a, state="Planet Marikh", district="Bulan")
        r, _ = self.tanya_aliran()
        self.assertIn(UMUM, r["text"])

    def test_daerah_profil_tersilap_negeri_yang_sah_masih_dipakai(self):
        profil.save_profile(self.db, self.a, state="Selangor", district="Petalng")
        _, prompt = self.tanya_aliran()
        self.assertIn("(Selangor)", prompt)
        self.assertEqual((self.jawapan()["location_state"], self.jawapan()["location_district"]), ("Selangor", None))

    def test_profil_pengguna_lain_tidak_dipakai(self):
        profil.save_profile(self.db, self.b, state="Perak")
        r, prompt = self.tanya_aliran()
        self.assertNotIn("(Perak)", prompt)
        self.assertIn(UMUM, r["text"])


class TestAtomik(Asas):
    def test_lokasi_ruangan_dan_mesej_dalam_satu_transaksi(self):
        gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 10, 5)], HARGA,
                    message={"question": "q", "text": "j", "model": "haiku", "location": ("Johor", None), "location_source": "question",
                             "room_location": ("Johor", None)})
        self.assertEqual(messages.get_room_context(self.db, self.a, self.room)["location"], ("Johor", None))
        self.assertEqual(messages.list_messages(self.db, self.a, self.room)[1]["location_source"], "question")

    def test_settle_gagal_tiada_lokasi_ruangan_separuh_jalan(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV, None)
            with self.assertRaises(sulit.SulitError):
                gate.settle(self.db, self.a, self.room, SEKARANG, [("haiku", 10, 5)], HARGA,
                            message={"question": "q", "text": "j", "model": "haiku", "room_location": ("Johor", None)})
        self.assertEqual(messages.get_room_context(self.db, self.a, self.room)["location"], (None, None))

    def test_tanpa_kunci_mesej_pengguna_dapat_ralat_dan_lokasi_ruangan_tidak_berubah(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV, None)
            r = self.tanya(ALIRAN + " di Johor")
        self.assertFalse(r["ok"])
        self.assertEqual(messages.get_room_context(self.db, self.a, self.room)["location"], (None, None))
        self.assertEqual(self.kaunter(), (1, 180))  # kos dan kuota tetap dicatat


class TestUnitLokasi(unittest.TestCase):
    def test_tapis_sah(self):
        T = pilih_lokasi.tapis_sah
        self.assertEqual(T(("Selangor", "Petaling")), ("Selangor", "Petaling"))
        self.assertEqual(T(("Selangor", None)), ("Selangor", None))
        self.assertEqual(T(("Selangor", "Petalng")), ("Selangor", None))
        self.assertEqual(T(("Planet Marikh", "Bulan")), None)
        self.assertEqual(T(("Johor", "Petaling")), ("Johor", None))  # daerah bukan milik negeri itu
        for kosong in (None, (None, None), ("", None), ()):
            self.assertIsNone(T(kosong))

    def test_teks_jawapan_kes_utama(self):
        P = pilih_lokasi
        tiada = P.pilih_lokasi("modal?")
        self.assertEqual(P.teks_jawapan(tiada, False, False), "")
        self.assertIn("seluruh Malaysia", P.teks_jawapan(tiada, False, True))
        soalan = P.pilih_lokasi("kedai di Kuching")
        self.assertEqual(P.teks_jawapan(soalan, False, False), "Data dalam jawapan ini untuk seluruh Malaysia; data khusus Kuching, Sarawak: tiada data.")
        profil_ = P.pilih_lokasi("modal?", profil=("Johor", None))
        self.assertEqual(P.teks_jawapan(profil_, False, False), "")
        self.assertIn("data khusus Johor: tiada data", P.teks_jawapan(profil_, False, True))
        self.assertIn("Lokasi yang dipakai: Johor (daripada profil anda)", P.teks_jawapan(profil_, True, True))
        banyak = P.pilih_lokasi("bandingkan Kuching dan Johor Bahru")
        self.assertIn("beberapa tempat", P.teks_jawapan(banyak, False, True))
        for h in (tiada, soalan, profil_, banyak):
            for a in (False, True):
                for b in (False, True):
                    t = P.teks_jawapan(h, b, a)
                    self.assertNotIn("?", t)  # Marketing Tools tidak bertanya lokasi
                    self.assertNotIn("\u2014", t)
                    self.assertNotIn("\u2013", t)

    def test_negeri_kb(self):
        states = [{"name": n} for n in ("Selangor", "KL", "Johor", "Penang")]
        self.assertEqual(flow.negeri_kb("W.P. Kuala Lumpur", states), "KL")
        self.assertEqual(flow.negeri_kb("Pulau Pinang", states), "Penang")
        self.assertEqual(flow.negeri_kb("Penang", states), "Penang")
        self.assertEqual(flow.negeri_kb("Selangor", states), "Selangor")
        self.assertIsNone(flow.negeri_kb("Kedah", states))
        self.assertIsNone(flow.negeri_kb("W.P. Putrajaya", states))
        self.assertIsNone(flow.negeri_kb(None, states))


if __name__ == "__main__":
    unittest.main()
