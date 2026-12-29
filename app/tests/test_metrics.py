import datetime as dt, unittest
from app.metrics import Store, clean_topic, RETENTION_DAYS

D1 = dt.date(2026, 10, 2)
D2 = dt.date(2026, 10, 3)


def q(cid="a", **kw):
    ev = {"kind": "query", "source": "public", "client_id": cid, "mode": "records", "unanswered": False, "industries": ["fnb"], "topic": "modal"}
    ev.update(kw)
    return ev


class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.s = Store(":memory:", industries=["fnb", "education"])

    def test_pengguna_aktif_unik_sehari(self):
        for cid in ("a", "a", "b"):
            self.assertTrue(self.s.record(q(cid), today=D1)[0])
        m = self.s.summary(1, today=D1)["sources"]["public"]
        self.assertEqual((m["active"], m["queries"]), ([2], [3]))

    def test_ujian_dalaman_berasingan_daripada_awam(self):
        self.s.record(q("a", source="internal"), today=D1)
        m = self.s.summary(1, today=D1)["sources"]
        self.assertEqual((m["internal"]["queries"], m["public"]["queries"]), ([1], [0]))

    def test_sumber_dan_jenis_tak_sah_ditolak(self):
        self.assertFalse(self.s.record(q(source="hacker"), today=D1)[0])
        self.assertFalse(self.s.record(q(kind="drop"), today=D1)[0])
        self.assertFalse(self.s.record(q(client_id=""), today=D1)[0])
        self.assertFalse(self.s.record("bukan dict", today=D1)[0])

    def test_tak_terjawab_dicatat_sebagai_topik_bersih(self):
        self.s.record(q(unanswered=True, industries=[], topic="Harga Besi! <script>"), today=D1)
        m = self.s.summary(1, today=D1)["sources"]["public"]
        self.assertEqual(m["unanswered_topics"], [["harga besi script", 1]])
        self.assertEqual(clean_topic("a" * 100), "a" * 40)

    def test_industri_tak_dikenali_tidak_disimpan(self):
        self.s.record(q(industries=["bukan_industri", "fnb"]), today=D1)
        m = self.s.summary(1, today=D1)["sources"]["public"]
        self.assertEqual([r[0] for r in m["industries"]], ["fnb"])

    def test_pengecam_tetap_antara_hari_dan_mingguan_unik(self):
        self.s.record(q("a"), today=D1)
        self.s.record(q("a"), today=D2)
        self.s.record(q("b"), today=D2)
        hashes = [r[0] for r in self.s.db.execute("SELECT h FROM daily_seen WHERE source='public'")]
        self.assertEqual(len(set(hashes)), 2)  # a dua hari = satu hash tetap, b satu
        m = self.s.summary(7, today=D2)["sources"]["public"]
        self.assertEqual((m["weekly_unique"], m["active"][-2:]), (2, [1, 2]))

    def test_rekod_pengecam_lama_dipadam_selepas_tempoh_pengekalan(self):
        old = D1 - dt.timedelta(days=RETENTION_DAYS + 1)
        self.s.record(q("a"), today=old)
        self.s.record(q("b"), today=D1)
        days = [r[0] for r in self.s.db.execute("SELECT DISTINCT date FROM daily_seen")]
        self.assertEqual(days, [D1.isoformat()])

    def test_tiada_teks_soalan_atau_pengecam_mentah_dalam_pangkalan(self):
        self.s.record(q("pengecam-rahsia-123", topic="modal"), today=D1)
        dump = " ".join(str(r) for t in ("daily_seen", "daily_metrics", "topic_counts", "unanswered_log")
                        for r in self.s.db.execute("SELECT * FROM " + t))
        self.assertNotIn("pengecam-rahsia-123", dump)

    def test_maklum_balas(self):
        self.s.record({"kind": "feedback", "source": "public", "client_id": "a", "helpful": True}, today=D1)
        self.s.record({"kind": "feedback", "source": "public", "client_id": "a", "helpful": False}, today=D1)
        m = self.s.summary(1, today=D1)["sources"]["public"]
        self.assertEqual((m["helpful"], m["not_helpful"]), (1, 1))


class TestKukuh(unittest.TestCase):
    def test_input_pelik_tidak_menjatuhkan(self):
        m = Store(":memory:", industries={"fnb": "F&B"}) if "Store" in globals() else None
        if m is None:
            return
        base = {"source": "public", "kind": "query", "client_id": "a"}
        for bad in ({"industries": "fnb"}, {"industries": [1, ["x"]]}, {"source": ["x"]}, {"kind": {"a": 1}}):
            ev = dict(base); ev.update(bad)
            m.record(ev)
