"""Sekatan data peribadi (Faz 2026-12-27): corak yang sama dalam telefon dan pelayan, dan soalan biasa tidak tersekat."""
import glob, json, os, re, shutil, subprocess, unittest
from app import bank_soalan, safety, sensitif
from app.tests.test_rules import ROOT, read

KENA = (("WhatsApp saya 012-3456789", ["telefon"], "WhatsApp saya [nombor telefon]"),
        ("telefon +60 12-345 6789, emel ali@contoh.my", ["emel", "telefon"], "telefon [nombor telefon], emel [emel]"),
        ("IC 900101-14-5678", ["ic"], "IC [nombor IC]"),
        ("akaun Maybank 164012345678", ["akaun"], "akaun Maybank [nombor akaun]"),
        ("akaun CIMB saya 7012345678 modal RM500", ["akaun"], "akaun CIMB saya [nombor akaun] modal RM500"),
        ("8001234567 maybank", ["akaun"], "[nombor akaun] maybank"),
        ("kad 4111 1111 1111 1111", ["kad"], "kad [nombor kad]"), ("kad 4111111111111111", ["kad"], "kad [nombor kad]"),
        ("No 12, Jalan Mawar 3, Taman Indah, 41000 Klang nak jual kek", ["alamat"], "[nombor rumah], Jalan Mawar 3, Taman Indah, 41000 Klang nak jual kek"),
        ("tinggal di 12A, Jalan Tun Razak", ["alamat"], "tinggal di [nombor rumah], Jalan Tun Razak"))
TIDAK = ("ada 3 jalan untuk mula", "modal RM12,000 kos 0.30", "akaun Shopee saya ada 12000 follower", "jual 1000 unit sebulan harga RM 100000", "barcode 9551234567890", "tahun 2024 2025 2026",
         "buka akaun bank modal RM 100000000", "nasi lemak no 1 di Penang", "akaun saya buka 31-12-2026", "Saya nak buka kedai di Jalan Alor", "sewa RM3000 di Taman Melawati 53100")


class TestSensitif(unittest.TestCase):
    def test_setiap_jenis_dikesan_dan_disorok(self):
        for q, jenis, jadi in KENA:
            self.assertEqual((sensitif.kesan(q), sensitif.sorok(q)), (jenis, jadi))
            self.assertEqual(sensitif.kesan(jadi), [], jadi)  # selepas Sorok, butang hantar mesti hidup semula
            self.assertEqual(safety.check_input(q).code, "pii")

    def test_soalan_biasa_tidak_tersekat(self):
        self.assertGreater(len(bank_soalan.semua()), 2700)
        for q in TIDAK + tuple(bank_soalan.semua()):
            self.assertEqual(sensitif.kesan(q), [], q)

    def test_salinan_telefon_sama_dengan_pelayan(self):
        self.assertEqual(read("web", "src", "sensitif.json"), sensitif.fail_web(), "jalankan: python3 -m app.sensitif --tulis")

    @unittest.skipUnless(shutil.which("node"), "node tiada")
    def test_javascript_memberi_hasil_yang_sama(self):
        teks = [x[0] for x in KENA] + list(TIDAK)
        fungsi = re.search(r"function semak\(teks\) \{.*?\n\}", read("web", "src", "sensitif.js"), re.S).group(0)  # kod telefon yang sebenar
        js = "const CORAK=JSON.parse(process.argv[1]).map(s=>({...s,re:new RegExp(s.corak,'gi')}));%s;console.log(JSON.stringify(JSON.parse(process.argv[2]).map(semak)))" % fungsi
        out = json.loads(subprocess.run(["node", "-e", js, sensitif.fail_web(), json.dumps(teks)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [[sensitif.kesan(t), sensitif.sorok(t)] for t in teks])

    def test_setiap_kotak_teks_bebas_disemak(self):
        """Medan baharu mesti memakai `semak`, atau berada dalam senarai yang dikecualikan di sini."""
        kecuali = {"emel", "kata", "kod", "ssm_number", "capital", "hours", "date", "units", "plan", "sales", "spend"}
        for p in glob.glob(os.path.join(ROOT, "web", "src", "skrin", "*.jsx")):
            t = open(p, encoding="utf-8").read()
            self.assertNotIn("<textarea", t, p)
            for m in re.findall(r"<Medan .*", t):
                nama = re.search(r'name="(\w+)"', m).group(1)
                self.assertTrue(nama in kecuali or " semak" in m, "%s: %s" % (os.path.basename(p), nama))
