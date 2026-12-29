"""Kod jemputan beta (keputusan Faz 2026-12-23): jana, format, simpanan hash sahaja, tebus sekali, batal, mesej gagal sama, had cubaan IP,
kod tidak hangus bila pendaftaran gagal, dan pangkalan lama tanpa jadual baharu."""
import hashlib, os, re, sqlite3, tempfile, threading, unittest, datetime as dt
from unittest import mock
from app import auth, jemputan, limits, sulit, tetapan
from app.db import DB

T0 = dt.datetime(2026, 12, 23, 12, 0, 0)
PW = "kata laluan yang panjang dan unik 2026"
BENTUK = re.compile(r"^[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}$")


class Asas(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        tetapan.set_flag(self.db, tetapan.INVITE_REQUIRED, True)  # suis lalai mati; ujian ini menguji laluan bila hidup
        self.box = auth.Outbox()
        self.lim = auth.RateLimiter(clock=lambda: 1000.0)
        self.bil = 0
        kos = mock.patch.object(auth, "SCRYPT_N", 2 ** 10)
        kos.start()
        self.addCleanup(kos.stop)

    def tearDown(self):
        self.db.close()

    def daftar(self, kod, emel=None, pw=PW, ip=None):
        self.bil += 1
        return auth.register_user(self.db, emel or "u%d@contoh.my" % self.bil, pw, "Nama", kod, T0, self.box, self.lim, ip=ip or "ip%d" % self.bil)

    def status(self, kod):
        r = self.db.one("SELECT status FROM invite_codes WHERE code_hash=?", (jemputan.hash_code(jemputan.normalise(kod)),))
        return r["status"] if r else None


class TestJana(Asas):
    def test_bentuk_unik_dan_abjad_tanpa_aksara_mengelirukan(self):
        kod = jemputan.generate_batch(self.db, 100, "beta-1", T0)
        self.assertEqual(len(kod), 100)
        self.assertEqual(len(set(kod)), 100)
        for k in kod:
            self.assertRegex(k, BENTUK)
            self.assertFalse(set("0O1I") & set(k))
        self.assertEqual(len(auth.SUPPORT_ID_ALPHABET), 32)

    def test_kod_mentah_tiada_dalam_pangkalan_hanya_hash(self):
        kod = jemputan.generate_batch(self.db, 5, "beta-1", T0)
        sah = [jemputan.normalise(k) for k in kod]
        for t in [r["name"] for r in self.db.all("SELECT name FROM sqlite_master WHERE type='table'")]:
            for row in self.db.all("SELECT * FROM %s" % t):
                for nilai in tuple(row):
                    for k, n in zip(kod, sah):
                        self.assertNotIn(n, str(nilai).upper().replace("-", ""), t)
        hashes = {r["code_hash"] for r in self.db.all("SELECT code_hash FROM invite_codes")}
        self.assertEqual(hashes, {jemputan.hash_code(n) for n in sah})
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes))
        for n in sah:  # bukan SHA-256 biasa kod itu (HMAC dengan subkunci)
            self.assertNotIn(hashlib.sha256(n.encode()).hexdigest(), hashes)

    def test_hash_unik_dan_label_dan_bilangan_disahkan(self):
        with self.assertRaises(sqlite3.IntegrityError):
            jemputan.generate_batch(self.db, 1, "a", T0)
            self.db.execute("INSERT INTO invite_codes (code_hash, label, created_at) VALUES (?,?,?)",
                            (self.db.one("SELECT code_hash h FROM invite_codes")["h"], "b", "x"))
        for buruk in (0, -1, limits.INVITE_BATCH_MAX + 1, True, "5"):
            with self.assertRaises(ValueError):
                jemputan.generate_batch(self.db, buruk, "beta", T0)
        for label in ("", "   ", "x" * (jemputan.LABEL_MAX + 1), "a\x01b", "ali@contoh.my", "@beta"):
            with self.assertRaises(ValueError):
                jemputan.generate_batch(self.db, 1, label, T0)

    def test_label_beta_biasa_diterima_dan_emel_ditolak_dengan_mesej_jelas(self):
        jemputan.generate_batch(self.db, 1, "beta-1", T0)
        with self.assertRaises(ValueError) as c:
            jemputan.generate_batch(self.db, 1, "ali@contoh.my", T0)
        self.assertIn("@", str(c.exception))

    def test_hash_bergantung_pada_kunci_dan_tanpa_kunci_gagal_tertutup(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        n = jemputan.normalise(k)
        h1 = jemputan.hash_code(n)
        with mock.patch.dict(os.environ, {sulit.KEY_ENV: sulit.generate_key()}):
            self.assertNotEqual(jemputan.hash_code(n), h1)
            self.assertFalse(jemputan.is_redeemable(self.db, k))  # kunci lain: kod lama tidak sah
        self.assertEqual(jemputan.hash_code(n), h1)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sulit.KEY_ENV, None)
            u = auth.add_user(self.db, "q@contoh.my", T0)
            for panggil in (lambda: jemputan.generate_batch(self.db, 1, "beta", T0), lambda: jemputan.redeem(self.db, k, u, T0),
                            lambda: jemputan.find_id(self.db, k), lambda: jemputan.is_redeemable(self.db, k)):
                with self.assertRaises(sulit.SulitError):
                    panggil()
        self.assertEqual(self.status(k), "active")

    def test_lajur_invite_codes_dibenarkan_sahaja(self):
        lajur = [r["name"] for r in self.db.all("PRAGMA table_info(invite_codes)")]
        self.assertEqual(lajur, ["id", "code_hash", "label", "status", "created_at", "used_by_user_id", "used_at", "revoked_at"])  # label ialah teks bebas; tiada data peribadi lain (peraturan 5)

    def test_padam_pengguna_menjadikan_used_by_user_id_null_dan_kod_kekal_used(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        uid = self.daftar(k)
        self.assertEqual(self.db.one("SELECT used_by_user_id u FROM invite_codes")["u"], uid)
        self.db.execute("DELETE FROM users WHERE id=?", (uid,))
        r = self.db.one("SELECT status, used_by_user_id u FROM invite_codes")
        self.assertEqual((r["status"], r["u"]), ("used", None))
        with self.assertRaises(auth.InviteInvalid):
            self.daftar(k)

    def test_normalisasi_huruf_kecil_ruang_dan_sengkang(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        self.assertEqual(jemputan.normalise(k.lower()), jemputan.normalise(" %s %s " % (k[:4], k[5:])))
        self.assertEqual(jemputan.normalise(k.replace("-", "")), k.replace("-", ""))
        for buruk in (None, "", "ABC", "AAAA-AAA0", "AAAA-AAAAA", "OOOO-1111"):
            self.assertIsNone(jemputan.normalise(buruk))

    def test_senarai_kelompok_tanpa_kod_mentah(self):
        a = jemputan.generate_batch(self.db, 3, "beta-1", T0)
        jemputan.generate_batch(self.db, 2, "beta-2", T0)
        jemputan.revoke(self.db, jemputan.find_id(self.db, a[0]), T0)
        jemputan.redeem(self.db, a[1], auth.add_user(self.db, "x@contoh.my", T0), T0)
        s = jemputan.list_batch_status(self.db)
        self.assertEqual(s, [{"label": "beta-1", "status": "active", "count": 1}, {"label": "beta-1", "status": "revoked", "count": 1},
                             {"label": "beta-1", "status": "used", "count": 1}, {"label": "beta-2", "status": "active", "count": 2}])
        teks = str(s)
        for k in a:
            self.assertNotIn(k, teks)


class TestTebus(Asas):
    def test_tebus_sekali_sahaja(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        u1, u2 = auth.add_user(self.db, "a@contoh.my", T0), auth.add_user(self.db, "b@contoh.my", T0)
        self.assertTrue(jemputan.redeem(self.db, k.lower(), u1, T0))
        self.assertFalse(jemputan.redeem(self.db, k, u2, T0))
        r = self.db.one("SELECT status, used_by_user_id u, used_at FROM invite_codes")
        self.assertEqual((r["status"], r["u"], r["used_at"]), ("used", u1, "2026-12-23T12:00:00"))

    def test_dua_cubaan_serentak_satu_menang(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        ids = [auth.add_user(self.db, "u%d@contoh.my" % i, T0) for i in range(8)]
        keputusan, bar = [], threading.Barrier(len(ids))

        def kerja(uid):
            bar.wait()
            keputusan.append(jemputan.redeem(self.db, k, uid, T0))
        ts = [threading.Thread(target=kerja, args=(u,)) for u in ids]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(keputusan.count(True), 1)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM invite_codes WHERE status='used'")["c"], 1)

    def test_pendaftaran_serentak_dengan_kod_sama_hanya_satu_akaun(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        hasil, bar = [], threading.Barrier(4)

        def kerja(i):
            bar.wait()
            try:
                hasil.append(auth.register_user(self.db, "p%d@contoh.my" % i, PW, "N", k, T0, auth.Outbox(), auth.RateLimiter(clock=lambda: 1.0), ip="ip%d" % i))
            except auth.InviteInvalid:
                hasil.append("ditolak")
        ts = [threading.Thread(target=kerja, args=(i,)) for i in range(4)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(sum(1 for h in hasil if h not in (None, "ditolak")), 1)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM users")["c"], 1)

    def test_kod_dibatalkan_ditolak_dan_batal_hanya_bagi_active(self):
        k = jemputan.generate_batch(self.db, 2, "beta", T0)
        self.assertTrue(jemputan.revoke(self.db, jemputan.find_id(self.db, k[0]), T0))
        self.assertFalse(jemputan.revoke(self.db, jemputan.find_id(self.db, k[0]), T0))
        self.assertEqual(self.status(k[0]), "revoked")
        self.assertFalse(jemputan.redeem(self.db, k[0], auth.add_user(self.db, "a@contoh.my", T0), T0))
        with self.assertRaises(auth.InviteInvalid):
            self.daftar(k[0])
        self.daftar(k[1])
        self.assertFalse(jemputan.revoke(self.db, jemputan.find_id(self.db, k[1]), T0))  # sudah dipakai: tidak berubah
        self.assertEqual(self.status(k[1]), "used")
        self.assertIsNone(jemputan.find_id(self.db, "AAAA-AAAA"))


class TestDaftar(Asas):
    def test_daftar_dengan_kod_menanda_pengguna_dan_kod_wajib(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        uid = self.daftar(k)
        r = self.db.one("SELECT status, used_by_user_id u FROM invite_codes")
        self.assertEqual((r["status"], r["u"]), ("used", uid))
        for tiada in (None, ""):
            with self.assertRaises(auth.InviteInvalid):
                self.daftar(tiada)

    def test_mesej_gagal_sama_untuk_tiada_dipakai_dan_dibatalkan(self):
        k = jemputan.generate_batch(self.db, 3, "beta", T0)
        self.daftar(k[0])
        jemputan.revoke(self.db, jemputan.find_id(self.db, k[1]), T0)
        mesej = set()
        for buruk in ("AAAA-AAAA", k[0], k[1], "salah", None):
            with self.assertRaises(auth.InviteInvalid) as c:
                self.daftar(buruk)
            mesej.add(str(c.exception))
        self.assertEqual(mesej, {auth.InviteInvalid.MESSAGE})
        self.assertTrue(issubclass(auth.InviteInvalid, auth.AuthError))

    def test_kod_tidak_hangus_bila_pendaftaran_gagal(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        for emel, pw in (("bukan-emel", PW), ("a@contoh.my", "pendek")):
            with self.assertRaises(auth.AuthError):
                self.daftar(k, emel=emel, pw=pw)
            self.assertEqual(self.status(k), "active")
        with mock.patch.object(auth, "new_support_id", side_effect=RuntimeError("gagal")):
            with self.assertRaises(RuntimeError):
                self.daftar(k)
        self.assertEqual(self.status(k), "active")  # transaksi digulung balik
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM users")["c"], 0)
        self.assertTrue(self.daftar(k))

    def test_emel_sedia_ada_tidak_menghabiskan_kod(self):
        k = jemputan.generate_batch(self.db, 2, "beta", T0)
        self.daftar(k[0], emel="a@contoh.my")
        self.assertIsNone(self.daftar(k[1], emel="a@contoh.my"))
        self.assertEqual(self.status(k[1]), "active")

    def test_had_beta_penuh_diutamakan_atas_kod(self):
        with mock.patch.object(limits, "BETA_USER_CAP", 0):
            with self.assertRaises(auth.RegistrationFull):
                self.daftar("kod-salah")
            k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
            with self.assertRaises(auth.RegistrationFull):
                self.daftar(k)
            self.assertEqual(self.status(k), "active")

    def test_had_cubaan_kod_salah_bagi_setiap_ip(self):
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        n = limits.INVITE_WRONG_ATTEMPTS_PER_IP
        for _ in range(n):
            with self.assertRaises(auth.InviteInvalid):
                self.daftar("AAAA-AAAA", ip="9.9.9.9")
        with self.assertRaises(auth.AuthError) as c:  # cubaan ke-n+1 disekat walaupun kod betul
            self.daftar(k, ip="9.9.9.9")
        self.assertNotIsInstance(c.exception, auth.InviteInvalid)
        self.assertEqual(self.status(k), "active")
        self.assertTrue(self.daftar(k, ip="8.8.8.8"))  # IP lain tidak terjejas

    def test_had_cubaan_kod_salah_dilepaskan_selepas_tetingkap(self):
        jam = [1000.0]
        self.lim = auth.RateLimiter(clock=lambda: jam[0])
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        for _ in range(limits.INVITE_WRONG_ATTEMPTS_PER_IP):
            with self.assertRaises(auth.InviteInvalid):
                self.daftar("AAAA-AAAA", ip="9.9.9.9")
        jam[0] += limits.INVITE_ATTEMPT_WINDOW_SECONDS + 1
        self.assertTrue(self.daftar(k, ip="9.9.9.9"))

    def test_kod_betul_tidak_dikira_sebagai_cubaan_salah(self):
        k = jemputan.generate_batch(self.db, 3, "beta", T0)
        for kod in k:
            self.daftar(kod, ip="7.7.7.7")
        self.assertEqual(self.lim.count("kod-jemputan-ip", "7.7.7.7"), 0)

    def test_suis_mati_kod_tidak_diperlukan_dan_tidak_ditebus(self):
        tetapan.set_flag(self.db, tetapan.INVITE_REQUIRED, False)
        k = jemputan.generate_batch(self.db, 1, "beta", T0)[0]
        self.assertTrue(self.daftar(None))
        self.assertTrue(self.daftar(k))
        self.assertEqual(self.status(k), "active")

    def test_nilai_had_ditetapkan_dalam_limits(self):
        self.assertEqual(limits.INVITE_WRONG_ATTEMPTS_PER_IP, 10)
        self.assertEqual(limits.INVITE_ATTEMPT_WINDOW_SECONDS, 3600)


class TestPangkalanLama(unittest.TestCase):
    def test_pangkalan_lama_tanpa_jadual_baharu_masih_dibuka(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lama.db")
            lama = sqlite3.connect(path)
            lama.executescript("""
CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT);
INSERT INTO users (id, email, created_at) VALUES ('u','a@b.my','2026-10-01T00:00:00');""")
            lama.commit()
            lama.close()
            baru = DB(path)
            try:
                self.assertIsNotNone(baru.one("SELECT name FROM sqlite_master WHERE name='invite_codes'"))
                self.assertEqual(baru.one("SELECT email FROM users WHERE id='u'")["email"], "a@b.my")
                self.assertEqual(len(jemputan.generate_batch(baru, 2, "beta", T0)), 2)
            finally:
                baru.close()
            DB(path).close()  # dibuka kali kedua tidak pecah


if __name__ == "__main__":
    unittest.main()
