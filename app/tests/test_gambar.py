"""Lampiran gambar (`app/gambar.py`, Faz 2026-12-27). Gambar palsu, tiada rangkaian."""
import base64, json, unittest
from app import access, api, gambar, kuasa, messages, server
from app.tests import test_kuasa as tk

SOF = b"\xff\xc0\x00\x0b\x08\x03\xe8\x02\xee\x01\x01\x11\x00"  # tinggi 1000, lebar 750
EXIF = b"\xff\xe1\x00\x12Exif\x00\x00GPS-RAHSIA"
KOMEN = b"\xff\xfe\x00\x08RAHSIA"
IMBAS = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00" + b"\x12\x34\xff\x00\x56" + b"\xff\xd9"
JPEG = b"\xff\xd8" + b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + EXIF + KOMEN + SOF + IMBAS
B64 = base64.b64encode(JPEG).decode()
CATAT = tk.alat("catat_gambar", huraian="Menu bertulis tangan untuk gerai.", butir=[{"perkara": "Nasi ayam", "tulisan": "RM7.77"}, {"perkara": "Hubungi", "tulisan": "012-3456789"}, {"perkara": "Tiada teks lain", "tulisan": "-"}, {"perkara": "Tajuk", "tulisan": "..."}])


def tanya(*jawapan, soalan="Macam mana menu saya?", sejarah=()):
    m, calls = tk.Minta(*jawapan), []
    return kuasa.jawab(m, "haiku", soalan, list(sejarah), "tiada", tk.ROWS, tk.T0, tk.claude.HARGA, calls, gambar=gambar.sahkan(B64)), m, calls


class TestFail(unittest.TestCase):
    def test_maklumat_tersembunyi_dibuang(self):
        b, lebar, tinggi = gambar.bersihkan(JPEG + b"ekor RAHSIA")
        self.assertEqual((lebar, tinggi), (750, 1000))
        self.assertNotIn(b"RAHSIA", b)
        self.assertTrue(b.startswith(b"\xff\xd8\xff\xe0") and b.endswith(IMBAS))

    def test_token(self):
        self.assertEqual((gambar.token(28, 29), gambar.token(2576, 2576)), (2, gambar.MAKS_TOKEN))

    def test_bukan_gambar_ditolak(self):
        besar = JPEG.replace(b"\x03\xe8\x02\xee", b"\x20\x00\x02\xee")
        for salah in (None, 3, "", "bukan base64!", base64.b64encode(b"<svg/>").decode(), base64.b64encode(JPEG[:30]).decode(), base64.b64encode(JPEG[:-2]).decode(),
                      base64.b64encode(JPEG.replace(SOF, b"")).decode(), base64.b64encode(besar).decode(), "A" * (gambar.MAKS_TEKS + 4)):
            with self.assertRaises(gambar.GambarError):
                gambar.sahkan(salah)


class TestAgent(unittest.TestCase):
    def test_baca_catat_jawab(self):
        r, m, calls = tanya(tk.balas(CATAT), tk.balas(tk.teks("Nasi ayam RM7.77 itu mudah dibaca. Kekalkan.\nGUNA: tiada")))
        isi = m.badan[0]["messages"][-1]["content"]
        self.assertEqual((isi[0]["type"], isi[0]["source"]["media_type"], isi[1]["type"]), ("image", "image/jpeg", "text"))
        self.assertIn("MATA PEREKA", isi[1]["text"])
        self.assertIn("kira_untung", [a["name"] for a in m.badan[0]["tools"]])  # kerja, bukan sembang
        self.assertIn("RM7.77", r["text"])
        catatan = [b["a"][0] for b in r["work"] if b["k"] == "gambar"]
        self.assertEqual(catatan, ["Menu bertulis tangan untuk gerai.", "Nasi ayam: RM7.77"])  # telefon tidak disimpan
        self.assertNotIn("3456789", json.dumps(r))
        self.assertEqual(len(calls), 2)

    def test_kad_pereka_dan_alat(self):
        from app import kemahiran
        for q, kad in (("Ajar saya melukis jaket", "pereka"), ("Macam mana buang latar dalam Photoshop?", "alat"), ("Nak naikkan follower Instagram", "kempen")):
            self.assertIn(kad, kemahiran.pilih(q), q)
        self.assertEqual(kemahiran.pilih("Try check", cara="ringkas", gambar=True)[0], "pereka")
        self.assertNotIn("pereka", kemahiran.pilih("Start with what budget?"))
        self.assertTrue("Canva atau Photoshop" in kuasa.PROMPT and "Anda bukan pembantu umum" in kuasa.PROMPT and "produk atau rancangan lama" in kuasa.PERINGKAT_GAMBAR)

    def test_harga_yang_tidak_dicatat_ditolak(self):
        r, m, _ = tanya(*[tk.balas(tk.teks("Nasi ayam RM7.77. Susunannya kemas."))] * 3)
        self.assertEqual(r["text"], "Susunannya kemas.")

    def test_catatan_dibawa_ke_mesej_seterusnya(self):
        lama = [{"role": "user", "text": "Macam mana menu saya?\n" + gambar.TANDA}, {"role": "assistant", "text": "Kemas.", "work": [{"k": "gambar", "t": "{0}", "a": ["Nasi ayam: RM7.77"]}]}]
        r, m, _ = tk.tanya(tk.balas(tk.teks("Kekalkan RM7.77 itu.")), soalan="Harga itu okay?", sejarah=lama)
        self.assertIn("Dalam gambar yang dia lampirkan dahulu: Nasi ayam: RM7.77", m.badan[0]["messages"][-1]["content"])
        self.assertIn("RM7.77", r["text"])
        self.assertNotIn("catat_gambar", json.dumps(m.badan[0]["tools"]))

    def test_anggaran_token_tidak_mengira_base64(self):
        _, _, calls = tanya(tk.balas(tk.teks("Kemas.")))
        m = tk.Minta(kuasa.ModelTimeout("x"))
        calls = []
        with self.assertRaises(kuasa.ModelTimeout):
            kuasa.jawab(m, "haiku", "Hai", [], "tiada", tk.ROWS, tk.T0, tk.claude.HARGA, calls, gambar={"data": "A" * 2000000, "token": 972})
        self.assertLess(calls[0][1], 30000)


class TestPintu(tk.TestAkaun):
    def test_gambar_tidak_disimpan(self):
        self.minta.baki = [tk.balas(CATAT), tk.balas(tk.teks("Menu ini mudah dibaca. Kekalkan."))]
        self.assertEqual(self.app.send(self.req(body={"text": "Macam mana menu saya?", "image": B64}))[0], 202)
        self.assertEqual(self.siap()[0], 200)
        soalan = messages.list_messages(self.db, self.uid, self.rid)[0]["text"]
        self.assertEqual(soalan, "Macam mana menu saya?\n" + gambar.TANDA)
        semua = json.dumps([[str(v) for v in dict(r).values()] for (t,) in [tuple(x) for x in self.db.all("SELECT name FROM sqlite_master WHERE type='table'")] for r in self.db.all("SELECT * FROM " + t)])
        self.assertNotIn(self.minta.badan[0]["messages"][-1]["content"][0]["source"]["data"][:40], semua)
        self.assertNotIn(B64[:40], json.dumps([m["text"] for m in messages.list_messages(self.db, self.uid, self.rid)]))

    def test_akaun_lain_dan_gambar_rosak(self):
        rid = access.create_room(self.db, self.lain, "L", tk.T0)
        with self.assertRaises(api.ApiError) as e:
            self.app.send(self.req(self.lain, rid=rid, body={"text": "Hai", "image": B64}))
        self.assertEqual(e.exception.status, 403)
        with self.assertRaises(api.ApiError) as e:
            self.app.send(self.req(body={"text": "Hai", "image": "AAAA"}))
        self.assertEqual(e.exception.status, 400)
        self.assertEqual(self.minta.badan, [])

    def test_badan_besar_hanya_untuk_akaun_ujian(self):
        from app import auth
        sesi = {u: auth.create_session(self.db, u, tk.T0) for u in (self.uid, self.lain)}
        jalan = "/api/rooms/%s/messages" % self.rid
        self.assertTrue(self.app.boleh_gambar(jalan, sesi[self.uid]))
        self.assertFalse(self.app.boleh_gambar(jalan, sesi[self.lain]) or self.app.boleh_gambar(jalan, None) or self.app.boleh_gambar("/api/profile", sesi[self.uid]))
        self.assertGreater(server.MAX_BODY_GAMBAR, gambar.MAKS_TEKS + server.MAX_BODY_API)


if __name__ == "__main__":
    unittest.main()
