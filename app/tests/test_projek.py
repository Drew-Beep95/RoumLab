"""Projek, Hasil dan semat ruangan (peringkat 3, Faz 2026-12-24)."""
import sqlite3, tempfile, os
from app import access, laporan, messages, profil, projek, quota
from app.access import Forbidden
from app.db import DB
from app.tests.test_catatan import Memori
from app.tests.test_saluran_mesej import SEKARANG

ANGKA = [{"value": "RM5,000", "source": "Contoh", "data_year_month": "2026-12", "status": "sourced", "status_label": "Bersumber"}]


class Projek(Memori):
    def jawapan(self, u=None, soalan="Berapa modal kedai kopi?"):
        u = u or self.a
        rid = access.create_room(self.db, u, "Kedai kopi", SEKARANG)
        messages.save_message(self.db, u, rid, "user", soalan, SEKARANG)
        mid = messages.save_message(self.db, u, rid, "assistant", "Modal RM5,000.", SEKARANG, model="haiku", figures=ANGKA, input_tokens=1, output_tokens=1)
        return rid, mid

    def projek(self, nama="Kafe Kluang", u=None):
        s, r = self.panggil("POST", "/api/projects", {"name": nama}, u=u)
        self.assertEqual(s, 201, r)
        return r["id"]


class TestProjek(Projek):
    def test_cipta_tukar_nama_senarai_dan_had(self):
        pid = self.projek("  Kafe   Kluang ")
        self.assertEqual(self.panggil("GET", "/api/projects")[1], {"projects": [{"id": pid, "name": "Kafe Kluang", "rooms": 0, "results": 0}], "limit": projek.HAD_PROJEK})
        self.assertEqual(self.panggil("PATCH", "/api/projects/" + pid, {"name": "Kafe Muar"})[0], 204)
        self.assertEqual(self.panggil("GET", "/api/projects/" + pid)[1]["name"], "Kafe Muar")
        for nama in ("", "   ", "x" * 61, "hubungi 012-3456789", 5):
            self.assertEqual(self.panggil("POST", "/api/projects", {"name": nama})[0], 400, nama)
            self.assertEqual(self.panggil("PATCH", "/api/projects/" + pid, {"name": nama})[0], 400, nama)
        for i in range(projek.HAD_PROJEK - 1):
            self.projek("Projek %d" % i)
        self.assertEqual(self.panggil("POST", "/api/projects", {"name": "Satu lagi"})[0], 400)
        self.projek("Milik B", u=self.b)  # had A tidak menjejaskan B

    def test_hasil_ialah_salinan_dengan_sumber_dan_kekal_selepas_ruangan_dipadam(self):
        pid = self.projek()
        rid, mid = self.jawapan()
        s, r = self.panggil("POST", "/api/results", {"project_id": pid, "message_id": mid})
        self.assertEqual(s, 201, r)
        self.assertEqual(self.panggil("POST", "/api/results", {"project_id": pid, "message_id": mid})[0], 400)  # tiada pendua
        self.assertEqual([m["saved"] for m in self.panggil("GET", "/api/rooms/" + rid)[1]["messages"]], [False, True])
        self.assertEqual(self.panggil("DELETE", "/api/rooms/" + rid)[0], 204)
        h = self.panggil("GET", "/api/results/" + r["id"])[1]
        self.assertEqual((h["title"], h["text"], h["figures"], h["room_id"]), ("Berapa modal kedai kopi?", "Modal RM5,000.", ANGKA, None))
        self.assertEqual([x["title"] for x in self.panggil("GET", "/api/projects/" + pid)[1]["results"]], ["Berapa modal kedai kopi?"])
        self.assertEqual(self.panggil("DELETE", "/api/results/" + r["id"])[0], 204)
        self.assertEqual(self.panggil("GET", "/api/results/" + r["id"])[0], 403)

    def test_soalan_pengguna_dan_had_hasil(self):
        pid = self.projek()
        rid, mid = self.jawapan(soalan="kata " * 60)
        soalan = self.panggil("GET", "/api/rooms/" + rid)[1]["messages"][0]["id"]
        self.assertEqual(self.panggil("POST", "/api/results", {"project_id": pid, "message_id": soalan})[0], 400)
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        self.assertLessEqual(len(projek.hasil(self.db, self.a, hid)["title"]), projek.MAKS_TAJUK + 3)
        for _ in range(projek.HAD_HASIL - 1):
            m = messages.save_message(self.db, self.a, rid, "assistant", "Jawapan", SEKARANG, model="haiku", input_tokens=1, output_tokens=1)
            projek.simpan_hasil(self.db, self.a, pid, m, SEKARANG)
        m = messages.save_message(self.db, self.a, rid, "assistant", "Jawapan", SEKARANG, model="haiku", input_tokens=1, output_tokens=1)
        with self.assertRaises(profil.ButiranError):
            projek.simpan_hasil(self.db, self.a, pid, m, SEKARANG)

    def test_padam_projek_memadam_hasil_tetapi_bukan_ruangan(self):
        pid = self.projek()
        rid, mid = self.jawapan()
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        self.assertEqual(self.panggil("PATCH", "/api/rooms/" + rid, {"project_id": pid})[0], 204)
        self.assertEqual([r["id"] for r in self.panggil("GET", "/api/projects/" + pid)[1]["rooms"]], [rid])
        self.assertEqual(self.panggil("DELETE", "/api/projects/" + pid)[0], 204)
        self.assertEqual(self.panggil("GET", "/api/results/" + hid)[0], 403)
        self.assertIsNone(self.panggil("GET", "/api/rooms/" + rid)[1]["project_id"])

    def test_semat_dan_projek_ruangan(self):
        pid, (rid, _) = self.projek(), self.jawapan()
        baki = quota.quota_status(self.db, self.a, SEKARANG)["rooms_remaining"]
        self.assertEqual(self.panggil("PATCH", "/api/rooms/" + rid, {"pinned": True, "project_id": pid})[0], 204)
        r = [x for x in self.panggil("GET", "/api/rooms")[1]["rooms"] if x["id"] == rid][0]
        self.assertEqual((r["pinned"], r["project_id"], r["title"]), (True, pid, "Kedai kopi"))
        self.assertEqual(self.panggil("PATCH", "/api/rooms/" + rid, {"pinned": False, "project_id": None})[0], 204)
        r = self.panggil("GET", "/api/rooms/" + rid)[1]
        self.assertEqual((r["pinned"], r["project_id"]), (False, None))
        for badan in ({}, {"title": " "}, {"pinned": 1}, {"pinned": "ya"}, {"project_id": 3}):
            self.assertEqual(self.panggil("PATCH", "/api/rooms/" + rid, badan)[0], 400, badan)
        self.assertEqual(self.panggil("PATCH", "/api/rooms/" + rid, {"title": "Baharu", "project_id": "0" * 32})[0], 403)
        self.assertEqual(access.get_room(self.db, self.a, rid)["title"], "Kedai kopi")  # tiada perubahan separuh jalan
        self.assertEqual(quota.quota_status(self.db, self.a, SEKARANG)["rooms_remaining"], baki)

    def test_pengguna_lain_mendapat_403_yang_sama(self):
        pid, (rid, mid) = self.projek(), self.jawapan()
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        pid_b, (rid_b, mid_b) = self.projek("Milik B", u=self.b), self.jawapan(self.b)
        tiada = "0" * 32
        for kaedah, laluan, badan in (("GET", "/api/projects/" + pid, None), ("PATCH", "/api/projects/" + pid, {"name": "x"}), ("DELETE", "/api/projects/" + pid, None),
                                      ("GET", "/api/results/" + hid, None), ("DELETE", "/api/results/" + hid, None), ("GET", "/api/projects/" + tiada, None), ("GET", "/api/results/" + tiada, None),
                                      ("POST", "/api/results", {"project_id": pid, "message_id": mid_b}), ("POST", "/api/results", {"project_id": pid_b, "message_id": mid}),
                                      ("PATCH", "/api/rooms/" + rid, {"pinned": True}), ("PATCH", "/api/rooms/" + rid_b, {"project_id": pid}), ("POST", "/api/rooms", {"title": "x", "project_id": pid}),
                                      ("POST", "/api/feedback", {"message_id": mid, "helpful": True}), ("POST", "/api/feedback", {"message_id": tiada, "helpful": None})):
            self.assertEqual(self.panggil(kaedah, laluan, badan, u=self.b), (403, {"error": "Perkara ini sudah tiada atau bukan milik anda."}), (kaedah, laluan))
        self.assertEqual([p["name"] for p in self.panggil("GET", "/api/projects", u=self.b)[1]["projects"]], ["Milik B"])
        self.assertEqual(self.app.handle("GET", "/api/projects")[0], 401)
        with self.assertRaises(Forbidden):
            projek.letak_ruangan(self.db, self.b, rid, None)
        self.assertEqual(projek.hasil(self.db, self.a, hid)["text"], "Modal RM5,000.")

    def test_sembang_baharu_dalam_projek(self):
        pid, lain = self.projek(), self.projek("Kafe Muar")
        ruangan = lambda p: [r["id"] for r in self.panggil("GET", "/api/projects/" + p)[1]["rooms"]]
        rid = self.panggil("POST", "/api/rooms", {"title": "Menu", "project_id": pid, "reuse_empty": True})[1]["room_id"]
        self.assertEqual(ruangan(pid), [rid])
        self.assertEqual(self.panggil("POST", "/api/rooms", {"title": "Menu", "project_id": lain, "reuse_empty": True})[1]["room_id"], rid)  # ruangan kosong dipakai semula
        self.assertEqual((ruangan(pid), ruangan(lain)), ([], [rid]))
        self.panggil("POST", "/api/rooms", {"title": "Biasa", "reuse_empty": True})
        self.assertEqual(ruangan(lain), [])

    def test_penilaian_jawapan(self):
        rid, mid = self.jawapan()
        soalan = messages.list_messages(self.db, self.a, rid)[0]["id"]
        nilai = lambda: [m["helpful"] for m in self.panggil("GET", "/api/rooms/" + rid)[1]["messages"]]
        for v in (True, False, None):
            self.assertEqual(self.panggil("POST", "/api/feedback", {"message_id": mid, "helpful": v})[0], 204)
            self.assertEqual(nilai(), [None, v])
        self.assertEqual(self.panggil("POST", "/api/feedback", {"message_id": mid, "helpful": "ya"})[0], 400)
        self.assertEqual(self.panggil("POST", "/api/feedback", {"message_id": soalan, "helpful": True})[0], 403)
        self.panggil("POST", "/api/feedback", {"message_id": mid, "helpful": True})
        self.assertEqual(self.panggil("DELETE", "/api/rooms/" + rid)[0], 204)
        self.assertEqual(self.db.one("SELECT COUNT(*) AS n FROM feedback")["n"], 0)

    def test_disulitkan_dan_padam_akaun(self):
        pid, (_, mid) = self.projek(), self.jawapan()
        projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        mentah = repr([tuple(r) for r in self.db.all("SELECT * FROM projects") + self.db.all("SELECT * FROM saved_results")])
        for rahsia in ("Kafe Kluang", "Berapa modal", "Modal RM5", "Bersumber"):
            self.assertNotIn(rahsia, mentah)
        self.db.execute("DELETE FROM users WHERE id=?", (self.a,))
        self.assertIsNone(self.db.one("SELECT 1 FROM projects UNION SELECT 1 FROM saved_results"))

    def test_pangkalan_lama_dinaikkan(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.db")
            k = sqlite3.connect(f)
            k.execute("CREATE TABLE rooms (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active', "
                      "message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0)")
            k.commit()
            k.close()
            db = DB(f)
            self.assertLessEqual({"pinned", "project_id"}, {r["name"] for r in db.all("PRAGMA table_info(rooms)")})
            db.conn.close()


class TestLaporan(Projek):
    """Laporan disusun kod daripada Hasil (peringkat 4 tanpa model)."""
    def buat(self, **lain):
        pid, (rid, mid) = self.projek(), self.jawapan()
        hid = projek.simpan_hasil(self.db, self.a, pid, mid, SEKARANG)
        badan = dict({"title": "Kajian kafe", "result_ids": [hid, hid], "open_items": "Lokasi kedai\nCara jual"}, **lain)
        return pid, hid, self.panggil("POST", "/api/projects/%s/reports" % pid, badan)

    def test_angka_dan_teks_sama_dengan_hasil_dan_tiada_kuota(self):
        baki = quota.quota_status(self.db, self.a, SEKARANG)
        pid, hid, (s, r) = self.buat()
        self.assertEqual(s, 201, r)
        h = projek.hasil(self.db, self.a, hid)
        self.assertEqual(self.panggil("DELETE", "/api/results/" + hid)[0], 204)  # laporan ialah salinan
        l = self.panggil("GET", "/api/reports/" + r["id"])[1]
        self.assertEqual(l["blocks"], [dict({k: h[k] for k in ("title", "text", "figures", "answered_at")}, missing=[])])  # Hasil berulang dikira sekali
        self.assertEqual((l["title"], l["project"], l["open_items"]), ("Kajian kafe", "Kafe Kluang", "Lokasi kedai\nCara jual"))
        self.assertEqual(l["sources"], [{"source": "Contoh", "source_url": None, "data_year_month": "2026-12"}])
        self.assertEqual([x["title"] for x in self.panggil("GET", "/api/reports")[1]["reports"]], ["Kajian kafe"])
        self.assertEqual(self.panggil("GET", "/api/projects/" + pid)[1]["reports"], 1)
        self.assertEqual(quota.quota_status(self.db, self.a, SEKARANG)["rooms_total"], baki["rooms_total"])
        self.assertIsNone(self.db.one("SELECT 1 FROM daily_costs"))
        self.assertEqual(self.panggil("DELETE", "/api/reports/" + r["id"])[0], 204)
        self.assertEqual(self.panggil("GET", "/api/reports/" + r["id"])[0], 403)

    def test_input_tidak_sah(self):
        for lain in ({"title": " "}, {"title": "x" * 81}, {"result_ids": []}, {"result_ids": "x"}, {"result_ids": [1]}, {"open_items": "x" * 501}, {"open_items": "hubungi 012-3456789"},
                     {"open_items": "akaun saya 1622 3344 5566"}, {"open_items": "nama penuh saya Ali"}, {"title": "no akaun 12"}):
            self.assertEqual(self.buat(**lain)[2][0], 400, lain)
        self.assertIsNone(self.db.one("SELECT 1 FROM reports"))

    def test_had_dan_padam_projek(self):
        pid, hid, _ = self.buat()
        for _ in range(laporan.HAD_LAPORAN - 1):
            laporan.cipta(self.db, self.a, pid, "L", [hid], "", SEKARANG)
        with self.assertRaises(profil.ButiranError):
            laporan.cipta(self.db, self.a, pid, "L", [hid], "", SEKARANG)
        projek.padam(self.db, self.a, pid)
        self.assertIsNone(self.db.one("SELECT 1 FROM reports"))

    def test_pengasingan_dan_penyulitan(self):
        pid, hid, (_, r) = self.buat()
        pid_b = self.projek("Milik B", u=self.b)
        lain = self.projek("Projek lain")
        badan = {"title": "x", "result_ids": [hid]}
        for kaedah, laluan, u, b in (("GET", "/api/reports/" + r["id"], self.b, None), ("DELETE", "/api/reports/" + r["id"], self.b, None), ("POST", "/api/projects/%s/reports" % pid, self.b, badan),
                                     ("POST", "/api/projects/%s/reports" % pid_b, self.b, badan), ("POST", "/api/projects/%s/reports" % lain, self.a, badan)):
            self.assertEqual(self.panggil(kaedah, laluan, b, u=u)[0], 403, (kaedah, laluan))
        self.assertEqual(self.panggil("GET", "/api/reports", u=self.b)[1], {"reports": []})
        mentah = repr([tuple(x) for x in self.db.all("SELECT * FROM reports")])
        for rahsia in ("Kajian kafe", "Lokasi kedai", "Modal RM5"):
            self.assertNotIn(rahsia, mentah)
