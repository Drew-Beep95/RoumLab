"""Misi bilik kerja (Faz setuju 2026-12-25): kod mencadang daripada data sebenar, Faz memutuskan, dan tiada misi bermula sendiri."""
import datetime as dt, threading, unittest
from app import build_command_room, evidence, kbdata, misi, pantau
from app.kb import INDUSTRY_NAMES, KUMPULAN_NAMES
from app.tests.test_bilik_kerja import Asas, SEKARANG


class TestMisi(Asas):
    def admin(self, method, path, body=None, status=200):
        r = self.app.admin(method, path, body)
        self.assertEqual(r[0], status, r)
        return r[1]

    def senarai(self):
        return self.admin("GET", "/api/admin/misi")

    def cari(self, awalan):
        return [c for c in self.senarai()["cadangan"] if c["kunci"].startswith(awalan)]

    def test_cadangan_sama_dengan_data_sebenar(self):
        rows = kbdata.terkini(kbdata.load_rows())
        kosong = {i for i in {**KUMPULAN_NAMES, **INDUSTRY_NAMES} if i not in {r["industri"] for r in rows}}
        self.assertEqual({c["industri"] for c in self.cari("kosong:")}, kosong)
        self.assertEqual(sum(int(c["bukti"].split()[0]) for c in self.cari("lapuk:")), sum(r["status"] == "Lapuk" for r in rows))
        for c in self.senarai()["cadangan"]:
            for k in ("tajuk", "bukti", "pemegang", "siap", "risiko", "undur"):
                self.assertTrue(c[k], (k, c))
            self.assertIn(c["aras"], (2, 3))

    def test_soalan_tanpa_data_tak_kena_dan_keselamatan_jadi_cadangan(self):
        for _ in range(3):
            pantau.catat_soalan(self.db, "berapa modal bengkel motor rahsia-faz", {"ok": False, "code": "no_data"}, SEKARANG)
            pantau.catat_keselamatan(self.db, pantau.ADMIN_GAGAL, SEKARANG)
        u = self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.bilik.tandakan(u["id"], "tak_kena", "")
        c = self.senarai()["cadangan"]
        self.assertEqual([x["kunci"].split(":")[0] for x in c[:3]], ["amaran", "tak_kena", "tiada"])
        self.assertEqual((c[0]["aras"], c[2]["bukti"].split()[0]), (3, "3"))
        self.assertNotIn("rahsia-faz", str(c))  # topik sahaja, bukan teks soalan

    def test_tiada_misi_tanpa_setuju_faz(self):
        self.assertEqual(self.senarai()["misi"], [])
        self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.assertEqual(self.senarai()["misi"], [])
        kunci = self.cari("kosong:")[0]["kunci"]
        for salah in ({"kunci": kunci}, {"kunci": kunci, "setuju": "ya"}, {"kunci": "kosong:fnb", "setuju": True}, {"kunci": "", "setuju": True}):
            self.admin("POST", "/api/admin/misi/putuskan", salah, 400)
        self.assertEqual(self.senarai()["misi"], [])
        self.admin("POST", "/api/admin/misi/putuskan", {"kunci": kunci, "setuju": True})
        s = self.senarai()
        self.assertEqual([m["status"] for m in s["misi"]], ["berjalan"])
        self.assertNotIn(kunci, [c["kunci"] for c in s["cadangan"]])
        self.admin("POST", "/api/admin/misi/putuskan", {"kunci": kunci, "setuju": True}, 400)  # tekan dua kali tidak membuat dua misi
        a = s["misi"][0]["arahan"]
        for x in ("Faz sudah setuju", "Bukti siap:", "Risiko:", "Boleh diundur:", "tiada scraping", "tiada wang tanpa Faz", "habis bajet"):
            self.assertIn(x, a)

    def test_tolak_disorok_30_hari(self):
        kunci = self.cari("kosong:")[0]["kunci"]
        self.admin("POST", "/api/admin/misi/putuskan", {"kunci": kunci, "setuju": False})
        self.assertEqual((self.senarai()["misi"], self.cari(kunci)), ([], []))
        nanti = self.app.misi.senarai(SEKARANG + dt.timedelta(days=misi.SOROK_HARI + 1))["cadangan"]
        self.assertIn(kunci, [c["kunci"] for c in nanti])

    def test_dua_tekanan_serentak_satu_misi(self):
        kunci, hasil = self.cari("kosong:")[0]["kunci"], []
        def tekan(setuju):
            hasil.append(self.app.admin("POST", "/api/admin/misi/putuskan", {"kunci": kunci, "setuju": setuju})[0])
        def taip():
            hasil.append(self.app.admin("POST", "/api/admin/misi", {"matlamat": "Matlamat sama"})[0])
        benang = [threading.Thread(target=tekan, args=(i % 2 == 0,)) for i in range(8)] + [threading.Thread(target=taip) for _ in range(6)]
        [b.start() for b in benang], [b.join() for b in benang]
        self.assertEqual((hasil.count(200), hasil.count(400)), (2, 12))

    def test_tak_kena_yang_sudah_dibaiki_tidak_dicadang_semula(self):
        def tanda(q, masa):
            self.bilik.tandakan(self.bilik.tanya(None, q, masa)["id"], "tak_kena", "")
        tanda("Berapa modal kedai makan?", SEKARANG)
        m = self.app.misi.putuskan("tak_kena", True, SEKARANG)
        tanda("Berapa sewa kedai makan?", SEKARANG)
        self.assertEqual(self.cari("tak_kena"), [])  # satu misi sahaja walaupun bilangan bertambah
        self.app.misi.tukar(m["id"], "siap", "", SEKARANG + dt.timedelta(minutes=1))
        nanti = SEKARANG + dt.timedelta(days=9)
        ada = lambda: [c["bukti"] for c in self.app.misi.senarai(nanti)["cadangan"] if c["kunci"] == "tak_kena"]
        self.assertEqual(ada(), [])
        tanda("Berapa modal butik?", nanti)
        self.assertEqual(ada(), ["1 jawapan ujian ditanda Tak kena."])

    def test_matlamat_berisiko_naik_aras_3(self):
        m = self.admin("POST", "/api/admin/misi", {"matlamat": "Deploy kepada pengguna"})
        self.assertEqual(m["aras"], 3)
        self.assertIn("deploy", m["risiko"])

    def test_matlamat_dan_status(self):
        for x in ("", "  ", "a" * 301):
            self.admin("POST", "/api/admin/misi", {"matlamat": x}, 400)
        m = self.admin("POST", "/api/admin/misi", {"matlamat": "Kaji bengkel motor, hubungi 012-3456789"})
        self.assertNotIn("3456789", str(self.senarai()))
        ubah = lambda s, n="", kod=200: self.admin("POST", "/api/admin/misi/status", {"id": m["id"], "status": s, "nota": n}, kod)
        ubah("ditolak", kod=400)
        ubah("tersekat", kod=400)  # tersekat mesti ada sebab
        self.assertEqual(ubah("tersekat", "Tiada sumber rasmi")["nota"], "Tiada sumber rasmi")
        self.assertEqual(ubah("habis_bajet")["status"], "habis_bajet")
        self.assertEqual(ubah("siap")["nota"], "")
        self.admin("POST", "/api/admin/misi/status", {"id": "tiada", "status": "siap", "nota": ""}, 400)

    def test_disulitkan_dan_kekal_bila_ujian_dipadam(self):
        self.admin("POST", "/api/admin/misi", {"matlamat": "Matlamat rahsia syarikat"})
        self.assertNotIn("rahsia", str([tuple(r) for r in self.uji_db.all("SELECT * FROM misi")]))
        self.admin("POST", "/api/admin/uji/padam", {"semua": True})
        self.assertEqual(len(self.senarai()["misi"]), 1)
        self.assertEqual(self.db.all("SELECT name FROM sqlite_master WHERE name='misi'"), [])  # bukan dalam pangkalan pengguna


LAPORAN = """**Kod misi:** %s
**Salah:** Baris sewa lama dipakai.
**Diubah:** kb-data/fnb/fnb-sewa.csv
baris kedua
Bukti: 1401 ujian lulus
Status: %s."""


class TestPembetulan(Asas):
    def hantar(self, laluan, body, status=200):
        r = self.app.admin("POST", "/api/admin/misi" + laluan, body)
        self.assertEqual(r[0], status, r)
        return r[1]

    def buka(self, **k):
        return self.hantar("/betulkan", dict({"tentang": "bilik", "teks": "Butang ini susah nampak"}, **k))

    def lapor(self, m, hasil="siap", status=200):
        return self.hantar("/laporan", {"id": m["id"], "teks": LAPORAN % (m["id"][:8].upper(), hasil)}, status)

    def test_dari_ujian_sampai_terima(self):
        u = self.bilik.tanya(None, "Berapa sewa cafe kecil di Selangor?", SEKARANG)
        m = self.buka(tentang="data", teks="Sewa ini terlalu rendah", ujian_id=u["id"])
        self.assertEqual((m["status"], m["pemegang"]), ("berjalan", "Marketing dan Research"))
        for x in ("Sewa ini terlalu rendah", "Berapa sewa cafe kecil di Selangor?", "Angka yang ditemui", "bukan jawapan agent", "data setakat", "penyemak bebas", "Kod misi: " + m["id"][:8].upper()):
            self.assertIn(x, m["arahan"])
        ditanda = self.bilik.senarai("tak_kena")[0]
        self.assertEqual((ditanda["id"], ditanda["nota"]), (u["id"], "Sewa ini terlalu rendah"))
        self.assertNotIn("tak_kena", [c["kunci"] for c in self.app.misi.senarai(SEKARANG)["cadangan"]])  # tidak dicadang dua kali
        self.hantar("/betulkan", {"tentang": "data", "teks": "lagi", "ujian_id": u["id"]}, 400)
        self.hantar("/nilai", {"id": m["id"], "terima": True, "sebab": "", "pusingan": 0}, 400)  # tiada laporan, tiada terima
        r = self.lapor(m)
        self.assertEqual((r["status"], r["laporan"][0]["Diubah"]), ("semakan", "kb-data/fnb/fnb-sewa.csv\nbaris kedua"))
        self.lapor(m, status=400)
        self.hantar("/nilai", {"id": m["id"], "terima": False, "sebab": " ", "pusingan": 1}, 400)
        self.hantar("/nilai", {"id": m["id"], "terima": "ya", "sebab": "", "pusingan": 1}, 400)
        self.hantar("/nilai", {"id": m["id"], "terima": True, "sebab": "", "pusingan": 0}, 400)  # laporan yang belum dibaca
        r = self.hantar("/nilai", {"id": m["id"], "terima": False, "sebab": "Masih salah negeri", "pusingan": 1})
        self.assertEqual(r["status"], "berjalan")
        self.assertIn('Sebab Faz: "Masih salah negeri"', r["arahan"])
        self.lapor(m, status=400)  # laporan yang sama dengan yang baru ditolak
        self.assertIn("Masih salah negeri", self.lapor(m, "tersekat")["arahan"])
        self.lapor(m)
        r = self.hantar("/nilai", {"id": m["id"], "terima": True, "sebab": "", "pusingan": 3})
        self.assertEqual((r["status"], len(r["laporan"])), ("siap", 3))
        self.bilik.padam()
        self.assertEqual(self.app.misi.senarai(SEKARANG)["misi"][0]["ujian"]["soalan"], "Berapa sewa cafe kecil di Selangor?")
        self.assertNotIn("Sewa ini", str([tuple(x) for x in self.uji_db.all("SELECT * FROM misi")]))

    def test_laporan_ditolak(self):
        m, n = self.buka(), self.buka(teks="Lain")
        kod = m["id"][:8].upper()
        for teks in ("", "Siap semua", LAPORAN % (n["id"][:8].upper(), "siap"), LAPORAN % (kod, "mungkin"), (LAPORAN % (kod, "siap")).replace("Bukti: 1401 ujian lulus", ""), "a" * 6001):
            self.hantar("/laporan", {"id": m["id"], "teks": teks}, 400)
        self.assertEqual({x["status"] for x in self.app.misi.senarai(SEKARANG)["misi"]}, {"berjalan"})
        self.assertEqual(self.lapor(m, "tersekat")["nota"], "Baris sewa lama dipakai.")
        self.assertEqual(self.lapor(m, "habis bajet")["status"], "habis_bajet")

    def test_isi_laporan_dan_nota_lama_tidak_diubah(self):
        u = self.bilik.tanya(None, "Berapa modal kedai makan?", SEKARANG)
        self.bilik.tandakan(u["id"], "bagus", "Nota lama")
        m = self.buka(ujian_id=u["id"], teks="Teks baharu")
        self.assertEqual((self.bilik.satu(u["id"])["tanda"], self.bilik.satu(u["id"])["nota"]), ("tak_kena", "Nota lama"))
        teks = "## Kod misi: `%s`\n- **Salah**: a < b\nDiubah: `test_*.py`\nBukti: kos > 100 <b>x</b> %s\n**Status:** **siap**" % (m["id"][:8], "sk-" + "ant-" + "x" * 25)  # kunci palsu
        l = self.hantar("/laporan", {"id": m["id"], "teks": teks})["laporan"][0]
        self.assertEqual((l["Salah"], l["Diubah"]), ("a < b", "`test_*.py`"))
        self.assertTrue(l["Bukti"].startswith("kos > 100 <b>x</b>"))
        self.assertNotIn("sk-ant", l["Bukti"])

    def test_misi_dan_kos_serentak_tidak_tersangkut(self):
        def jawab(db, uid, rid, q, now):
            db.execute("INSERT INTO daily_costs (date, model, input_tokens) VALUES ('2026-12-25', ?, 1)", (q,))
            return {"ok": True, "text": "x"}
        self.bilik.jawab = jawab
        benang = [threading.Thread(target=self.bilik.tanya, args=(None, "soalan %d" % i, SEKARANG), daemon=True) for i in range(15)] + [
            threading.Thread(target=self.app.admin, args=("POST", "/api/admin/misi/putuskan", {"kunci": "tiada", "setuju": True}), daemon=True) for _ in range(60)]
        [b.start() for b in benang], [b.join(20) for b in benang]
        self.assertFalse(any(b.is_alive() for b in benang))

    def test_tiada_jalan_pintas_ke_siap(self):
        m, biasa = self.buka(), self.hantar("", {"matlamat": "Kaji kraf"})
        self.hantar("/status", {"id": m["id"], "status": "siap", "nota": ""}, 400)
        self.hantar("/status", {"id": biasa["id"], "status": "semakan", "nota": ""}, 400)
        self.lapor(biasa, status=400)
        self.hantar("/betulkan", {"tentang": "bilik", "teks": "Butang ini susah nampak"}, 400)
        for salah in ({"tentang": "lain"}, {"teks": " "}, {"teks": "a" * 501}, {"ujian_id": "tiada"}):
            self.hantar("/betulkan", dict({"tentang": "bilik", "teks": "x"}, **salah), 400)
        self.hantar("/batal", {"id": m["id"]})
        self.hantar("/batal", {"id": m["id"]}, 400)
        self.assertEqual([x["id"] for x in self.app.misi.senarai(SEKARANG)["misi"]], [biasa["id"]])
        self.assertEqual(self.buka(teks="Deploy terus")["aras"], 3)


class TestLaluanPeta(Asas):
    def test_hasil_dan_kawasan_pratonton(self):
        for q, hasil, kawasan in (("Berapa sewa cafe kecil di Selangor?", "data", "Selangor"), ("Berapa modal bengkel motor?", "tiada", ""), ("Buat caption kedai kek", "kerja", ""), ("Nasihat pelaburan saham", "ditolak", "")):
            r = self.bilik.tanya(None, q, SEKARANG)
            self.assertEqual((r["hasil"], r.get("kawasan", "")), (hasil, kawasan), q)

    def test_baris_yang_dipakai_dikenal_oleh_peta(self):
        rows = kbdata.terkini(kbdata.load_rows())
        ids = [evidence.row_ref(r)[0] for r in rows]
        self.assertEqual(len(set(ids)), len(ids))
        dipakai = [f["record_id"] for f in self.bilik.tanya(None, "Berapa sewa cafe kecil di Selangor?", SEKARANG)["figures"] if f["record_id"].startswith("row-")]
        self.assertTrue(dipakai and set(dipakai) <= set(ids))

    def test_setiap_industri_ada_dalam_skrin_data(self):
        html = build_command_room.html_string()
        for nama in KUMPULAN_NAMES.values():
            self.assertIn(nama, html)


if __name__ == "__main__":
    unittest.main()
