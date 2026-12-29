"""Ujian enjin simulasi (dokumen 2 bahagian 4.13b)."""
import unittest
from app import simulasi as s


class Simulasi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = s.tetapan()

    def test_benih_sama_hasil_sama(self):
        self.assertEqual(s.jalankan(self.p, 200, 5), s.jalankan(self.p, 200, 5))
        self.assertNotEqual(s.jalankan(self.p, 200, 5), s.jalankan(self.p, 200, 999))

    def test_rawak_tetap(self):
        # Nilai rujukan Mulberry32; salinan dalam bahasa lain mesti memberi turutan yang sama.
        r = s.Rawak(1)
        u = [r.u() for _ in range(20000)]
        self.assertAlmostEqual(u[0], 0.6270739405881613, places=15)
        self.assertAlmostEqual(sum(u) / len(u), 0.5, delta=0.01)
        self.assertTrue(all(0 <= x < 1 for x in u))

    def test_akaun_tanpa_rawak(self):
        """Kira dengan tangan: tiada hujan, tiada rosak, permintaan tetap 0, jadi hanya kos yang keluar."""
        p = dict(self.p, pelanggan=0, rosak=0, berhenti=0, modal=1000000, belanja=10)
        x = s.satu(p, 1)
        buka = sum(1 for h in range(s.HARI) if h % 7 < p["hari_minggu"])
        self.assertEqual(x["baki"], round(1000000 - p["mula"] - 3 * p["bulanan"] - buka * p["sehari"] - 90 * 10, 2))
        self.assertEqual((x["tamat"], x["sebab"]), (90, ""))

    def test_arah_yang_munasabah(self):
        def t(**u):
            return s.jalankan(dict(self.p, berhenti=0, modal=100000, **u), 300)["tengah"]
        self.assertGreater(t(pelanggan=60), t(pelanggan=20))
        self.assertGreater(t(ulang=36), t(ulang=7))
        self.assertGreater(t(hujan=30), t(hujan=60))
        self.assertGreater(t(bahan=3), t(bahan=5))

    def test_kadar_hujan_padan_sumber(self):
        basah = n = 0
        for b in range(300):
            for h in s.satu(dict(self.p, berhenti=0, modal=1e6), b, True)["jejak"]:
                basah += h[1] > 0
                n += 1
        self.assertAlmostEqual(basah / n, 0.542, delta=0.02)

    def test_garis_berhenti_dan_habis(self):
        p = dict(self.p, pelanggan=2)
        a = s.satu(dict(p, berhenti=0.3), 3)
        b = s.satu(dict(p, berhenti=0), 3)
        self.assertEqual((a["sebab"], b["sebab"]), ("garis", "habis"))
        self.assertLess(a["tamat"], b["tamat"])
        self.assertGreater(a["baki"], b["baki"])

    def test_duit_tambahan_dikira_sebagai_kos(self):
        x = s.satu(dict(s.tetapan("din"), pelanggan=1), 3)
        self.assertEqual(x["tambah"], 5000)
        self.assertLess(x["baki"], 0)  # 5000 itu ditolak semula, jadi ia tidak nampak seperti untung

    def test_bilangan_pengakhiran(self):
        r = s.jalankan(self.p, 300)
        self.assertLessEqual(r["habis"] + r["garis"], 300)
        self.assertLessEqual(r["teruk"], r["tengah"])
        self.assertLessEqual(r["tengah"], r["baik"])

    def test_perkara_paling_menentukan(self):
        x = s.paling_menentukan(self.p, "tetap", 100)
        self.assertEqual(sorted(i["kunci"] for i in x), ["bahan", "bulanan", "hujan", "pelanggan", "sehari", "ulang"])
        self.assertEqual([i["beza"] for i in x], sorted((i["beza"] for i in x), reverse=True))
        self.assertTrue(all(i["ujian"] for i in x))

    def test_yuran_paling_menentukan_di_acara(self):
        """Audit 2026-12-25: tanpa yuran dalam senarai, halaman menamakan pelanggan dan itu silap bagi acara."""
        for w in s.PENIAGA:
            self.assertEqual(s.paling_menentukan(s.tetapan(w, "acara"), "acara", 200)[0]["kunci"], "sehari", w)

    def test_garis_berhenti_tidak_menukar_susunan(self):
        p = dict(self.p, bahan=6)
        a = [i["kunci"] for i in s.paling_menentukan(p, "tetap", 200)]
        b = [i["kunci"] for i in s.paling_menentukan(dict(p, berhenti=0), "tetap", 200)]
        self.assertEqual(a, b)

    def test_setiap_angka_ada_status(self):
        sah = {"Bersumber", "Anggaran", "Lapuk", "Andaian", "Tiada data"}
        for k, v in s.kos().items():
            self.assertIn(v["status"], sah, k)
            self.assertTrue(v["sumber"] and v["tarikh"], k)
        for k, v in s.SUIS.items():
            self.assertIn(v["status"], sah, k)
            if v["status"] in ("Bersumber", "Anggaran"):
                self.assertTrue(v.get("sumber"), k)
        for k, v in s.TETAP.items():
            self.assertIn(v[2], sah, k)
            if v[2] in ("Bersumber", "Anggaran"):
                self.assertTrue(v[3], k)

    def test_bahan_naik_dan_rosak_mengurangkan_baki(self):
        p = dict(self.p, berhenti=0, modal=100000, rosak=0, peluang_bahan_naik=0)
        asal = s.jalankan(p, 300)["tengah"]
        self.assertLess(s.jalankan(dict(p, peluang_bahan_naik=1), 300)["tengah"], asal)
        self.assertLess(s.jalankan(dict(p, rosak=0.05), 300)["tengah"], asal)

    def test_hari_tutup_tidak_kehilangan_pelanggan_ulang(self):
        """Semua pembeli kembali dan tiada hujan: buka sehari seminggu, jualan mesti bertambah setiap minggu (30, 60, 90 ...)."""
        p = dict(self.p, hari_minggu=1, ulang=100, rosak=0, waktu_niaga=0, berhenti=0, modal=1e6, sebaran=0, belajar=1, lebih=9)
        jual = [h[2] for h in s.satu(p, 1, True)["jejak"] if h[3]]
        self.assertGreater(jual[-1], jual[0] * 8)

    def test_hujan_hanya_ditanda_bila_buka(self):
        for h in s.satu(dict(s.tetapan("siti"), berhenti=0, modal=1e6), 2, True)["jejak"]:
            self.assertFalse(h[1] == 2 and not h[3])

    def test_panik_dan_lekat_mati_tidak_mengubah_apa(self):
        p = dict(self.p, panik=0, lekat=0)
        self.assertEqual(s.satu(p, 4), s.satu(dict(p, tambah=9999, hari_teruk=1, tempoh_murah=50), 4))

    def test_panik_memotong_harga_selama_tempohnya(self):
        """Pelanggan tiada langsung lawan jangkaan 30: panik pada hari buka ketiga, dan harga dipotong tidak mencipta duit."""
        p = dict(self.p, pelanggan=0.001, harap=30000, belajar=0, rosak=0, berhenti=0, modal=1e6, panik=20)
        self.assertGreaterEqual(s.satu(p, 1)["panik"], 4)
        self.assertEqual(s.satu(dict(p, panik=0), 1)["panik"], 0)

    def test_harga_dipotong_tepat_dalam_tempoh(self):
        """Pelanggan tidak peka harga dan stok sentiasa cukup: beza hasil dengan dan tanpa panik ialah tepat 20% harga bagi hidangan yang dijual semasa murah."""
        p = dict(self.p, harap=5, belajar=0, rosak=0, berhenti=0, modal=1e6, peka=0, panik=20)
        a, b = s.satu(p, 1, True)["jejak"], s.satu(dict(p, panik=0), 1, True)["jejak"]
        beza = [round(y[0] - x[0], 2) for x, y in zip(a, b)]
        murah = [i for i in range(1, len(beza)) if beza[i] > beza[i - 1]]
        for i in murah:
            self.assertAlmostEqual(beza[i] - beza[i - 1], a[i][2] * p["harga"] * .2, 1)
        rehat = next(n for n, (x, y) in enumerate(zip(murah, murah[1:])) if y - x > 3)  # tiga hari buka pada harga asal sebelum panik semula
        self.assertIn(murah[rehat] - murah[0], (12, 13))

    def test_jejak_menerangkan_setiap_ringgit(self):
        """Catatan harian mesti cukup untuk menerangkan ke mana duit pergi: modal, tolak dan campur setiap baris, sama dengan tunai hari itu."""
        for nama, tempat in (("ani", "tetap"), ("man", "acara"), ("din", "acara")):
            p = dict(s.tetapan(nama, tempat), rosak=0.03, lekat=0)
            for b in range(1, 40):
                tunai = p["modal"] - p["mula"]
                for h, (t, _, jual, buka, mahu, sedia, kos_masak, hasil, baiki) in enumerate(s.satu(p, b, True)["jejak"]):
                    tunai += hasil - kos_masak - baiki - p["belanja"] - (p["sehari"] if buka else 0) - (p["bulanan"] if h % 30 == 0 else 0)
                    self.assertAlmostEqual(tunai, t, 0)
                    self.assertEqual(jual, min(mahu, sedia))

    def test_panik_merugikan_bila_pelanggan_tidak_peka_harga(self):
        p = dict(s.tetapan("man"), modal=1e6, peka=0.5, panik=30)
        self.assertGreater({x["kunci"]: x["kos"] for x in s.kos_perasaan(p, 400)}["panik"], 0)

    def test_sukar_berhenti_menambah_rugi_bila_bisnes_rugi(self):
        p = dict(self.p, pelanggan=8, lekat=3)
        x = s.satu(p, 2)
        self.assertEqual(x["tambah"], 7500)
        self.assertGreater({i["kunci"]: i["kos"] for i in s.kos_perasaan(p, 200)}["lekat"], 0)

    def test_tenang_tiada_kos(self):
        self.assertEqual([x["kos"] for x in s.kos_perasaan(dict(self.p, harap=1.0), 50)], [0, 0, 0])

    def test_pelanggan_perlu_ialah_sempadan(self):
        """Tepat di sempadan: bilangan itu mencukupi, kurang satu tidak. Harga di bawah kos bahan: tiada bilangan yang mencukupi."""
        n = s.pelanggan_perlu(self.p, 100)
        b = dict(self.p, berhenti=0, modal=1e6)
        self.assertGreaterEqual(s.jalankan(dict(b, pelanggan=n), 100)["tengah"], 1e6)
        self.assertLess(s.jalankan(dict(b, pelanggan=n - 1), 100)["tengah"], 1e6)
        self.assertIsNone(s.pelanggan_perlu(dict(self.p, harga=4, bahan=6), 20))

    def test_cermin_ramalan(self):
        x = s.cermin([2500, 2400, 2000, 2200], [1800, 1700, 1900, 1600])
        self.assertEqual((x["nisbah"], x["minggu"], x["cukup"]), (1.3, 4, True))
        self.assertEqual(x["beza"], [39, 41, 5, 38])
        self.assertIsNone(s.cermin([100], [90])["nisbah"])
        self.assertFalse(s.cermin([1, 1], [1, 1])["cukup"])
        for a, b in (([1], [1, 2]), ([0, 1], [1, 1]), ([1, 1], [1, -5]), ([1, "2"], [1, 1])):
            with self.assertRaises(ValueError):
                s.cermin(a, b)

    def test_input_tidak_sah_ditolak(self):
        for u in ({"harga": 0}, {"modal": -1}, {"harga": float("nan")}, {"entah": 1}, {"harga": "12"}, {"hari_minggu": 9}, {"ulang": 101}, {"hujan": 120}, {"berhenti": 2}, {"belajar": 50}, {"basah_basah": 1}, {"peka": 1000},
                  {"hari_minggu": 2.5}, {"panik": 95}, {"lekat": 1.5}):
            with self.assertRaises(ValueError):
                s.tetapan(**u)
        with self.assertRaises(ValueError):
            s.tetapan("siapa")

    def test_belum_disambung(self):
        """Faz belum setuju ia masuk web app; tiada modul lain memanggilnya."""
        import glob
        import os
        for f in glob.glob(os.path.join(os.path.dirname(s.__file__), "*.py")):
            if not f.endswith("simulasi.py"):
                self.assertNotIn("simulasi", open(f, encoding="utf-8").read().replace("disimulasikan", ""), f)


if __name__ == "__main__":
    unittest.main()
