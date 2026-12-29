"""Papan corak soalan dan memori jualan setiap ruangan (Faz setuju 2026-12-27)."""
import datetime as dt, json
from app import api, auth, jualan, kunci, messages, pantau, quota
from app.tests.test_catatan import Memori
from app.tests.test_saluran_mesej import SEKARANG

OK = {"ok": True}


class TestCorak(Memori):
    def catat(self, q, uid="u1", hasil=OK, now=SEKARANG):
        pantau.catat_corak(self.db, uid, q, hasil, now)
        return pantau.corak(self.db, now)

    def test_jenis_dibaiki_dan_belum_dikenal(self):
        self.catat("berapa modal nak mula jual nasi lemak", hasil={"ok": True, "disemak": True})
        r = self.catat("hmm entah la bro")
        jenis = {j["nama"]: (j["ditanya"], j["dibaiki"], j["tidak_membantu"]) for j in r["jenis"]}
        self.assertEqual(jenis, {kunci.NAMA["modal"]: (1, 1, 0), kunci.BELUM: (1, 0, 0)})
        self.assertEqual(set(kunci.NAMA), set(kunci.JENIS))

    def test_kata_hanya_muncul_selepas_tiga_pengguna_berbeza(self):
        for _ in range(5):
            self.assertEqual(self.catat("tapau lauk", "u1")["kata"], [])  # pengguna sama berulang kali tidak dikira
        self.assertEqual(self.catat("tapau sedap", "u2")["kata"], [])
        self.assertEqual(self.catat("tapau murah", "u3")["kata"], [["tapau", 1, 1]])

    def test_tiada_ayat_nama_atau_id_disimpan(self):
        self.catat("Rahsiaku cari a@contoh.my 012-3456789 berapa modal", "pengguna-7")
        isi = json.dumps([[tuple(r) for r in self.db.all("SELECT * FROM " + j)] for j in ("question_patterns", "word_tags", "common_words")])
        for t in ("rahsiaku", "contoh", "3456789", "pengguna-7"):
            self.assertNotIn(t, isi.lower())
        tanda = [r["user_tag"] for r in self.db.all("SELECT user_tag FROM word_tags")]
        self.assertEqual(len(tanda), len(set(tanda)))  # tidak boleh dikumpul mengikut orang

    def test_kiraan_lama_dibuang(self):
        self.catat("berapa modal", now=SEKARANG - dt.timedelta(days=pantau.SIMPAN_HARI + 2))
        self.catat("berapa modal")
        self.assertEqual(self.db.one("SELECT COUNT(DISTINCT date) AS n FROM question_patterns")["n"], 1)

    def test_penilaian_dikira_dan_boleh_ditarik(self):
        messages.save_message(self.db, self.a, self.room, "user", "berapa modal nasi lemak", SEKARANG)
        messages.save_message(self.db, self.a, self.room, "assistant", "Jawapan", SEKARANG, model="haiku", input_tokens=1, output_tokens=1)
        mid = self.db.one("SELECT id FROM messages WHERE role='assistant'")["id"]
        kira = lambda: sum(j["tidak_membantu"] for j in pantau.corak(self.db, SEKARANG)["jenis"])
        for nilai, jangka in ((False, 1), (False, 1), (True, 0), (False, 1), (None, 0)):
            self.assertEqual(self.panggil("POST", "/api/feedback", {"message_id": mid, "helpful": nilai})[0], 204)
            self.assertEqual(kira(), jangka, nilai)

    def test_saluran_mencatat_dan_tidak_memaparkan_kiraan_dalaman(self):
        self.app.jawab = lambda *a, **k: {"ok": True, "text": "x", "disemak": True, "skill": {"skill": {"kajian": "agent", "rahsia pengguna": "kod"}, "alert": "hidup"}}
        s, r = self.app._jawab(self.a, self.room, "berapa modal nasi lemak", SEKARANG)
        self.assertEqual((s, r), (200, {"ok": True, "text": "x"}))
        self.assertEqual([(j["ditanya"], j["dibaiki"]) for j in pantau.ringkasan(self.db, SEKARANG)["corak"]["jenis"]], [(1, 1)])
        sk = pantau.ringkasan(self.db, SEKARANG)["skill"]
        self.assertEqual((sk["jawapan"], sk["tiada"], sk["alert"], sk["guna"][0][0], sk["guna"][0][2:], sk["terkini"][0][1:]), (1, 0, {"hidup": 1, "abai": 0, "tanya": 0}, "kajian", [0, 1], [[("kajian", "agent")], "hidup"]))
        self.assertEqual([r["name"] for r in self.db.all("SELECT name FROM pragma_table_info('skill_log')")], ["id", "at", "skills", "alert"])  # tiada soalan, ruangan atau pengguna


class TestJualanRuangan(Memori):
    def test_jualan_ruangan_lain_tidak_dibawa(self):
        messages.save_message(self.db, self.a, self.room, "assistant", "ok", SEKARANG, model="haiku", input_tokens=1, output_tokens=1)
        mid = self.db.one("SELECT id FROM messages")["id"]
        hari = SEKARANG.date()
        jualan.simpan(self.db, self.a, None, mid, jualan.bersih({"date": hari.isoformat(), "item": "tudung", "units": 3}, hari), SEKARANG)
        dua = quota.start_room(self.db, self.a, "dua", SEKARANG)
        self.assertEqual([len(jualan.senarai(self.db, self.a, None, room_id=r)) for r in (self.room, dua)], [1, 0])
        self.assertEqual(len(jualan.senarai(self.db, self.a)), 1)  # skrin Catatan jualan tetap menunjukkan semuanya
