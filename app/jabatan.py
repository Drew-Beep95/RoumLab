"""Bilik Jabatan (Faz 2026-12-27; `nota/nota-bilik-dalaman-baharu-2026-12-27.md`): detector masalah, benang antara jabatan, keputusan Faz, jadual automatik dan kecemasan.
Jabatan ialah kod, bukan model: setiap ayat dijana daripada bilangan sebenar, jadi tiada kos token dan tiada fakta rekaan. Jabatan hanya bercakap bila ada masalah.
Tiada soalan, jawapan, nama atau emel pengguna di sini; hanya bilangan (peraturan 5). Apa yang mengubah agent menunggu Setuju Faz. Tindakan yang dibuat sendiri terhad kepada dua suis yang boleh diundur (`TINDAKAN`)."""
import collections, datetime as dt, json, threading, uuid
from . import kemahiran, limits as L, misi, pantau, portal, tetapan
from .db import iso
from .quota import MY_OFFSET

RESEARCH, SECURITY, PRODUCT, CEO = misi.RESEARCH, misi.SECURITY, misi.PRODUCT, misi.CEO
CTO, FINANCE, COMPLIANCE, SUPPORT, ACCOUNTING = "CTO", "Finance", "Compliance dan Risk", "Customer Support", "Accounting"
BUKA, PERLU, LULUS, TOLAK, SELESAI = "buka", "perlu_faz", "diluluskan", "ditolak", "selesai"
RENDAH, SEDERHANA, KRITIKAL = "rendah", "sederhana", "kritikal"
DATA_SERENTAK = 2  # kerja data yang menunggu Faz pada satu masa; selebihnya beratur supaya skrin tidak penuh
SOROK_HARI, SIMPAN_HARI = 30, 180  # ANDAIAN
TERSEKAT_HARI, JATUH, TERLEPAS, KELIRU = 7, 10, 5, 5  # ANDAIAN: hari kerja diluluskan belum siap; mata peratus mutu jatuh; alert diabaikan; soalan diulang atau diedit dalam 7 hari
SEMUA_GAGAL, TETINGKAP, RALAT_MAKS = 5, dt.timedelta(minutes=30), 10  # kecemasan: jawapan berturut-turut gagal; ralat pelayan dalam tetingkap itu
KOS_SEHARI = 10 * L.MICRO  # ANDAIAN: tiga kali purata bajet sehari (USD 100 / 30), di luar ujian yang Faz mulakan sendiri
MALAM, PAGI = (2, 6), 7  # jam waktu Malaysia
JADUAL = {"jam": "Semakan setiap jam", "malam": "Ujian setiap malam", "pagi": "Laporan setiap pagi"}
TINDAKAN = {"henti_ai": (tetapan.STOP_AI, True, "Panggilan AI dihentikan. Pengguna nampak mesej RoumLab sedang sibuk."), "tutup_carian": (tetapan.WEB_SEARCH, False, "Carian internet agent ditutup.")}
SCHEMA = """
CREATE TABLE IF NOT EXISTS isu (id TEXT PRIMARY KEY, kunci TEXT NOT NULL, jabatan TEXT NOT NULL, tahap TEXT NOT NULL, status TEXT NOT NULL, jenis TEXT NOT NULL, rujuk TEXT NOT NULL DEFAULT '',
  tajuk TEXT NOT NULL, tanya TEXT NOT NULL DEFAULT '', dibuka TEXT NOT NULL, dikemas TEXT NOT NULL, palsu INTEGER NOT NULL DEFAULT 0, emel INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS isu_kunci ON isu (kunci, dibuka);
CREATE TABLE IF NOT EXISTS isu_mesej (isu_id TEXT NOT NULL REFERENCES isu(id) ON DELETE CASCADE, at TEXT NOT NULL, jabatan TEXT NOT NULL, teks TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS larian (nama TEXT NOT NULL, at TEXT NOT NULL, ok INTEGER NOT NULL, nota TEXT NOT NULL DEFAULT '');
"""


class JabatanError(ValueError):
    pass


def _my(now):
    return now + MY_OFFSET


def _masalah(kunci, tajuk, jabatan, mesej, tahap=SEDERHANA, jenis="makluman", rujuk="", tanya="", tindakan=()):
    return {"kunci": kunci, "tajuk": tajuk, "jabatan": jabatan, "mesej": mesej, "tahap": tahap, "jenis": jenis, "rujuk": rujuk, "tanya": tanya, "tindakan": tindakan}


class Jabatan:
    """`misi`, `latih`: boleh None bila pangkalan bilik kerja atau Claude belum disambung. `status()` memulangkan (status Claude, status emel). `hantar(tajuk, isi)` menghantar emel kepada Faz, atau None."""

    def __init__(self, db, misi_, latih, jam, status=lambda: (None, None), hantar=None):
        self.db, self.misi, self.latih, self.jam, self.status, self.hantar = db, misi_, latih, jam, status, hantar
        self.jawapan, self.ralat = collections.deque(maxlen=50), collections.deque(maxlen=200)  # masa sahaja, dalam ingatan
        self.sandaran_gagal, self.kunci = "", threading.Lock()
        with db.lock:
            db.conn.executescript(SCHEMA)

    # -- pemerhatian daripada pelayan (bilangan dan masa sahaja) ----------------
    def lihat_jawapan(self, ok):
        self.jawapan.append((self.jam(), bool(ok)))

    def lihat_ralat(self):
        self.ralat.append(self.jam())

    # -- detector masalah ------------------------------------------------------
    def _kecemasan(self, now):
        out, baru = [], [ok for t, ok in self.jawapan if t >= now - TETINGKAP]
        if not tetapan.get_flag(self.db, tetapan.STOP_AI) and len(baru) >= SEMUA_GAGAL and not any(baru[-SEMUA_GAGAL:]):
            carian = tetapan.get_flag(self.db, tetapan.WEB_SEARCH)
            out.append(_masalah("kecemasan:agent:" + ("carian" if carian else "ai"), "Agent gagal menjawab semua orang", CTO, [(CTO, "%d jawapan terakhir gagal berturut-turut dalam 30 minit." % SEMUA_GAGAL)], KRITIKAL, "kecemasan",
                                tindakan=("tutup_carian",) if carian else ("henti_ai",)))
        n = sum(t >= now - TETINGKAP for t in self.ralat)
        if n >= RALAT_MAKS:
            out.append(_masalah("kecemasan:laman", "Laman atau log masuk rosak", CTO, [(CTO, "%d ralat pelayan dalam 30 minit. Pengguna mungkin tidak boleh log masuk." % n)], KRITIKAL, "kecemasan"))
        hari = _my(now).date().isoformat()
        kos = self.db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date=?", (hari,))["c"]
        uji = self.db.one("SELECT COALESCE(SUM(kos),0) AS k FROM latih WHERE mula>=?", (iso(dt.datetime.combine(_my(now).date(), dt.time()) - MY_OFFSET),))["k"] if self.latih else 0
        if kos - uji >= KOS_SEHARI:
            out.append(_masalah("kecemasan:kos:" + hari, "Kos lari hari ini", FINANCE, [(FINANCE, "Kos hari ini USD %.2f di luar ujian, melebihi had USD %.0f sehari." % ((kos - uji) / L.MICRO, KOS_SEHARI / L.MICRO))], KRITIKAL, "kecemasan", tindakan=("henti_ai",)))
        if self.sandaran_gagal:
            out.append(_masalah("kecemasan:sandaran", "Sandaran atau simpanan data gagal", CTO, [(CTO, "Kerja simpanan berkala gagal: %s. Data baharu mungkin tidak selamat." % self.sandaran_gagal)], KRITIKAL, "kecemasan"))
        for r in pantau.keselamatan(self.db, now):
            if r["amaran"] and r["nama"].startswith("Token bilik"):
                out.append(_masalah("kecemasan:token:" + hari, "Seseorang cuba masuk bilik dalaman", SECURITY, [(SECURITY, "%s cubaan token salah hari ini." % r["hari_ini"])], KRITIKAL, "kecemasan"))
        return out

    def _kerja(self, now):
        out, data = [], 0
        if self.misi:
            terbuka = {r["rujuk"] for r in self.db.all("SELECT rujuk FROM isu WHERE jenis='misi' AND status=?", (PERLU,))}
            sorok = {r["rujuk"] for r in self.db.all("SELECT rujuk FROM isu WHERE jenis='misi' AND status=? AND dikemas>=?", (TOLAK, iso(now - dt.timedelta(days=SOROK_HARI))))}
            calon = [c for c in self.misi.cadangan_semasa(now) if c["kunci"] not in sorok and not c["kunci"].startswith("amaran:Token bilik")]
            for c in sorted(calon, key=lambda c: c["kunci"] not in terbuka):  # yang sudah ditunjuk kekal dahulu, supaya barisan tidak bertukar-tukar
                kos = c["pemegang"] == RESEARCH
                if kos and data >= DATA_SERENTAK:
                    continue
                data += kos
                teks = [(c["pemegang"], c["bukti"])] + ([(COMPLIANCE, "Sumber rasmi sahaja, dan penyemak bebas membuka semula setiap sumber.")] if kos else [])
                out.append(_masalah("misi:" + c["kunci"], c["tajuk"], c["pemegang"], teks, jenis="misi", rujuk=c["kunci"], tanya=c["tajuk"] + "?"))
        claude, emel = self.status()
        for nama, s in (("Panggilan Claude", claude), ("Emel", emel)):
            if s and s.get("gagal"):
                out.append(_masalah("gagal:" + nama, "%s ada yang gagal" % nama, CTO, [(CTO, "%d gagal sejak pelayan bermula. Sebab terakhir: %s." % (s["gagal"], s.get("ralat") or "tidak diketahui"))]))
        if self.latih:
            siap = self.db.all("SELECT n, siap, lulus FROM latih WHERE tamat IS NOT NULL AND siap=n ORDER BY mula DESC, rowid DESC LIMIT 2")
            if len(siap) == 2:
                p = [r["lulus"] * 100 / r["siap"] for r in siap]
                if p[1] - p[0] >= JATUH:
                    run = self.db.one("SELECT run FROM latih WHERE tamat IS NOT NULL AND siap=n ORDER BY mula DESC, rowid DESC LIMIT 1")["run"]
                    punca = self.latih.punca(run)[:1]
                    out.append(_masalah("mutu:" + run, "Mutu jawapan jatuh", PRODUCT, [(PRODUCT, "Lulus turun daripada %.0f%% kepada %.0f%%." % (p[1], p[0]))] + [(x["jabatan"], "Punca terbesar: %s, %d jawapan." % (x["teks"].lower(), x["n"])) for x in punca]))
            for g in self.latih.senarai_pengajaran():
                if g["status"] == "menunggu":
                    out.append(_masalah("ajar:" + g["id"], "Agent belajar sesuatu: " + g["sebab"].lower(), g["jabatan"],
                                        [(g["jabatan"], "Punca: %s." % g["sebab"].lower()), (PRODUCT, "Selepas pengajaran, %d daripada %d lulus. Sebelumnya %d. Tiada jawapan lain yang merosot." % (g["kini"], g["jumlah"], g["dulu"])),
                                         (COMPLIANCE, "Ayatnya disemak kod: tidak menyentuh sumber, angka atau peraturan.")], jenis="pengajaran", rujuk=g["id"], tanya="Pakai pengajaran ini untuk semua jawapan? \"%s\"" % g["teks"]))
        s = pantau.skill(self.db, now)
        if s["alert"]["abai"] >= TERLEPAS:
            out.append(_masalah("skill:abai", "Skill kerap tidak dipakai", PRODUCT, [(PRODUCT, "%d kali alert diabaikan agent dalam 7 hari. Detector mungkin perlu diluaskan." % s["alert"]["abai"])], RENDAH))
        i = pantau.isyarat(self.db, now)
        if i["edit"] + i["ulang"] >= KELIRU:
            out.append(_masalah("pengguna:keliru", "Pengguna mengulang atau mengedit soalan", PRODUCT, [(PRODUCT, "%d soalan diedit dan %d diulang dalam 7 hari. Jawapan pertama mungkin tidak kena." % (i["edit"], i["ulang"])), (SUPPORT, "Bilangan sahaja; ayat pengguna tidak dibaca.")]))
        if i["gagal"] >= KELIRU:
            out.append(_masalah("pengguna:putus", "Jawapan tidak sampai kepada pengguna", CTO, [(CTO, "%d jawapan gagal dalam 7 hari." % i["gagal"])]))
        lama = self.db.one("SELECT COUNT(*) AS n FROM isu WHERE status=? AND dikemas<?", (LULUS, iso(now - dt.timedelta(days=TERSEKAT_HARI))))["n"]
        if lama:
            out.append(_masalah("tersekat", "Kerja yang diluluskan belum siap", CEO, [(CEO, "%d kerja sudah lebih %d hari sejak Faz setuju. Buka Hari ini dan salin arahannya kepada Claude." % (lama, TERSEKAT_HARI))]))
        return out

    # -- benang ----------------------------------------------------------------
    def _mesej(self, iid, jabatan, teks, now):
        self.db.execute("INSERT INTO isu_mesej (isu_id, at, jabatan, teks) VALUES (?,?,?,?)", (iid, iso(now), jabatan, teks))

    def _status(self, iid, status, now):
        self.db.execute("UPDATE isu SET status=?, dikemas=? WHERE id=?", (status, iso(now), iid))

    def _padan(self, jumpa, jenis, now):
        """Masalah baharu dibuka, yang masih ada dikekalkan, dan yang hilang ditutup sendiri. `jenis` mengehadkan apa yang boleh ditutup oleh semakan ini."""
        emel = []
        with self.db.transaction():
            hidup = {r["kunci"]: r for r in self.db.all("SELECT * FROM isu WHERE status IN (?,?)", (BUKA, PERLU))}
            sorok = {r["kunci"] for r in self.db.all("SELECT kunci FROM isu WHERE status=? AND dikemas>=?", (TOLAK, iso(now - dt.timedelta(days=SOROK_HARI))))} | {r["kunci"] for r in self.db.all("SELECT kunci FROM isu WHERE status=?", (LULUS,))}
            for m in jumpa:
                if m["kunci"] in hidup or m["kunci"] in sorok and m["tahap"] != KRITIKAL:
                    continue
                iid = uuid.uuid4().hex
                self.db.execute("INSERT INTO isu (id, kunci, jabatan, tahap, status, jenis, rujuk, tajuk, tanya, dibuka, dikemas) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                                (iid, m["kunci"], m["jabatan"], m["tahap"], PERLU if m["tanya"] else BUKA, m["jenis"], m["rujuk"], m["tajuk"], m["tanya"], iso(now), iso(now)))
                for jab, teks in m["mesej"]:
                    self._mesej(iid, jab, teks, now)
                risiko = portal.kata_terkena(m["tajuk"]) if m["jenis"] == "misi" else ()
                if risiko:
                    self._mesej(iid, COMPLIANCE, "Menyentuh: %s. Siapkan bahan sahaja; Faz memutuskan." % ", ".join(risiko), now)
                for t in m["tindakan"]:
                    suis, nilai, ayat = TINDAKAN[t]
                    if tetapan.get_flag(self.db, suis) != nilai:
                        self.jawapan.clear()  # kira semula selepas tindakan; jika masih gagal, langkah seterusnya diambil
                        tetapan.set_flag(self.db, suis, nilai)
                        self.db.execute("UPDATE isu SET rujuk=? WHERE id=?", (t, iid))
                        self._mesej(iid, CTO, ayat + " Boleh dibatalkan dengan satu tekan.", now)
                if m["tahap"] == KRITIKAL:
                    self.db.execute("UPDATE isu SET emel=1 WHERE id=?", (iid,))
                    emel.append((iid, m["tajuk"] + " sejak " + _my(now).strftime("%H:%M")))
            ada = {m["kunci"] for m in jumpa}
            for k, r in hidup.items():
                if (r["jenis"] == "kecemasan") != jenis or k in ada:
                    continue
                if r["rujuk"] in TINDAKAN and tetapan.get_flag(self.db, TINDAKAN[r["rujuk"]][0]) == TINDAKAN[r["rujuk"]][1]:
                    continue  # suis masih dalam keadaan kecemasan; benang kekal terbuka sehingga Faz membatalkannya
                self._mesej(r["id"], r["jabatan"], "Tidak lagi dikesan. Ditutup sendiri.", now)
                self._status(r["id"], SELESAI, now)
                if r["emel"]:
                    emel.append((r["id"], "Sudah pulih: " + r["tajuk"]))
        for iid, tajuk in emel:
            if self.hantar:
                isi = "\n".join("%s: %s" % (x["jabatan"], x["teks"]) for x in self.db.all("SELECT jabatan, teks FROM isu_mesej WHERE isu_id=? ORDER BY rowid", (iid,)))
                self.hantar("RoumLab: " + tajuk, "Hai Faz,\n\n%s\n\nButiran ada dalam bilik dalaman:\n/internal\n" % isi)

    def _larian(self, nama, ok, nota, now):
        self.db.execute("INSERT INTO larian VALUES (?,?,?,?)", (nama, iso(now), int(ok), nota))

    def _akhir(self, nama):
        r = self.db.one("SELECT * FROM larian WHERE nama=? ORDER BY at DESC, rowid DESC LIMIT 1", (nama,))
        return dict(r) if r else None

    def semak(self, now=None):
        """Semakan penuh (setiap jam, dan bila Faz membuka bilik)."""
        now = now or self.jam()
        with self.kunci:
            self._padan(self._kecemasan(now), True, now)
            self._padan(self._kerja(now), False, now)

    def denyut(self, now=None):
        """Dipanggil penjaga pelayan setiap beberapa minit: kecemasan setiap kali, dan kerja berjadual bila sampai masanya."""
        now = now or self.jam()
        jam, hari = _my(now).hour, _my(now).date()
        with self.kunci:
            self._padan(self._kecemasan(now), True, now)
        j = self._akhir("jam")
        if j is None or j["at"] <= iso(now - dt.timedelta(minutes=59)):
            try:
                self.semak(now)
                self._larian("jam", True, "", now)
            except Exception as e:
                self._larian("jam", False, type(e).__name__, now)
        sudah = lambda nama: (lambda r: r is not None and _my(dt.datetime.fromisoformat(r["at"].replace("Z", ""))).date() == hari)(self._akhir(nama))
        if MALAM[0] <= jam < MALAM[1] and not sudah("malam") and self.latih and self.latih.boleh() and not tetapan.get_flag(self.db, tetapan.TIADA_MALAM):
            try:
                self.latih.mula(20, "Jadual malam")
                self._larian("malam", True, "", now)
            except ValueError as e:
                self._larian("malam", False, str(e), now)
        if jam >= PAGI and not sudah("pagi"):
            self._larian("pagi", True, json.dumps(self._laporan(now), ensure_ascii=False), now)
            self.db.execute("DELETE FROM larian WHERE at<?", (iso(now - dt.timedelta(days=SIMPAN_HARI)),))
            self.db.execute("DELETE FROM isu WHERE status IN (?,?) AND dikemas<?", (SELESAI, TOLAK, iso(now - dt.timedelta(days=SIMPAN_HARI))))

    def _laporan(self, now):
        """Tiga baris pagi, daripada rekod 24 jam."""
        sejak = iso(now - dt.timedelta(hours=24))
        tajuk = lambda sql, p: [r["tajuk"] for r in self.db.all("SELECT tajuk FROM isu WHERE " + sql, p)]
        gabung = lambda a: "; ".join(a[:3]) + (" dan %d lagi" % (len(a) - 3) if len(a) > 3 else "") + "." if a else ""
        rosak = tajuk("tahap=? AND (status=? OR dibuka>=?)", (KRITIKAL, BUKA, sejak))
        ubah = tajuk("status IN (?,?) AND dikemas>=?", (SELESAI, LULUS, sejak))
        r = self.db.one("SELECT n, siap, lulus FROM latih WHERE tamat>=? AND siap>0 ORDER BY mula DESC LIMIT 1", (sejak,)) if self.latih else None
        return {"rosak": gabung(rosak) or "Tiada.", "berubah": " ".join(x for x in ("Ujian: %d daripada %d lulus." % (r["lulus"], r["siap"]) if r else "", gabung(ubah)) if x) or "Tiada.",
                "perhatian": gabung(tajuk("status=? AND tahap!=? ORDER BY dibuka DESC", (BUKA, KRITIKAL))) or "Tiada."}

    # -- keputusan Faz ---------------------------------------------------------
    def putus(self, iid, keputusan, now=None):
        now = now or self.jam()
        with self.kunci:  # tiada transaksi di sini: misi mengunci pangkalan bilik dahulu, kemudian pangkalan akaun
            r = self.db.one("SELECT * FROM isu WHERE id=?", (str(iid),))
            sah = {PERLU: ("setuju", "tolak", "palsu"), BUKA: ("selesai", "palsu", "batal"), LULUS: ("selesai", "batal"), SELESAI: ("batal",)}.get(r["status"], ()) if r else ()
            if keputusan not in sah:
                raise JabatanError("Perkara ini sudah berubah. Muat semula halaman.")
            if keputusan == "batal":
                self._batal(r, now)
            elif keputusan == "setuju":
                if r["jenis"] == "misi":
                    self.misi.putuskan(r["rujuk"], True, now)
                    self._mesej(r["id"], r["jabatan"], "Faz setuju. Arahan kerja sudah sedia; kerja bermula bila arahan itu disalin kepada Claude.", now)
                    self._status(r["id"], LULUS, now)
                else:
                    self.latih.putus(r["rujuk"], "setuju")
                    self._mesej(r["id"], r["jabatan"], "Faz setuju. Agent memakainya mulai sekarang.", now)
                    self._status(r["id"], SELESAI, now)
            elif keputusan == "selesai":
                if r["jenis"] == "misi" and r["status"] == LULUS:
                    m = next((m for m in self.misi.senarai(now)["misi"] if m.get("kunci") == r["rujuk"] and m["status"] != "siap"), None)
                    if m:
                        self.misi.tukar(m["id"], "siap", "", now)
                self._mesej(r["id"], r["jabatan"], "Ditanda selesai oleh Faz.", now)
                self._status(r["id"], SELESAI, now)
            else:
                if r["jenis"] == "pengajaran":
                    self.latih.putus(r["rujuk"], "tolak")
                self._mesej(r["id"], r["jabatan"], "Bukan masalah, kata Faz. Detector dikira silap." if keputusan == "palsu" else "Faz menolak. Tidak ditunjuk semula 30 hari.", now)
                self.db.execute("UPDATE isu SET palsu=? WHERE id=?", (int(keputusan == "palsu"), r["id"]))
                self._status(r["id"], TOLAK, now)

    def _batal(self, r, now):
        if r["jenis"] == "pengajaran" and r["status"] == SELESAI:
            self.latih.putus(r["rujuk"], "batal")
            self._mesej(r["id"], r["jabatan"], "Faz mengundurkan pengajaran ini. Agent kembali seperti dahulu.", now)
        elif r["jenis"] == "kecemasan" and r["rujuk"] in TINDAKAN:
            suis, nilai, _ = TINDAKAN[r["rujuk"]]
            tetapan.set_flag(self.db, suis, not nilai)
            self.jawapan.clear()  # bermula semula; jika masih gagal, detector akan bertindak lagi
            self.db.execute("UPDATE isu SET rujuk='' WHERE id=?", (r["id"],))
            self._mesej(r["id"], CTO, "Faz membatalkan tindakan itu.", now)
        elif r["jenis"] == "misi" and r["status"] == LULUS:
            m = next((m for m in self.misi.senarai(now)["misi"] if m.get("kunci") == r["rujuk"] and m["status"] != "siap"), None)
            if m:
                self.misi.tukar(m["id"], "siap", "Dibatalkan oleh Faz.", now)
            self._mesej(r["id"], r["jabatan"], "Faz membatalkan kerja ini.", now)
            self._status(r["id"], TOLAK, now)
        else:
            raise JabatanError("Perkara ini tidak boleh dibatalkan.")

    # -- paparan ---------------------------------------------------------------
    def _boleh_batal(self, r):
        return r["jenis"] == "pengajaran" and r["status"] == SELESAI and self.latih is not None and bool(self.db.one("SELECT 1 FROM pengajaran WHERE id=? AND status='dipakai'", (r["rujuk"],))) \
            or r["jenis"] == "kecemasan" and r["rujuk"] in TINDAKAN or r["jenis"] == "misi" and r["status"] == LULUS

    def tak_membantu(self, now, bil=30):
        r = self.db.one("SELECT COALESCE(SUM(unhelpful),0) AS u, COALESCE(SUM(asked),0) AS a FROM question_patterns WHERE date>=?", (pantau.hari(now, bil - 1),))
        return max(r["u"], 0), r["a"]

    def papan(self, now=None):
        now = now or self.jam()
        isu = [dict(r, mesej=[dict(m) for m in self.db.all("SELECT at, jabatan, teks FROM isu_mesej WHERE isu_id=? ORDER BY rowid", (r["id"],))], batal=self._boleh_batal(r)) for r in
               self.db.all("SELECT * FROM isu WHERE status IN (?,?,?) OR dikemas>=? ORDER BY (tahap='kritikal' AND status='buka') DESC, (status='perlu_faz') DESC, (status IN ('selesai','ditolak')), dikemas DESC, rowid DESC LIMIT 60", (BUKA, PERLU, LULUS, iso(now - dt.timedelta(days=30))))]
        arahan = {m["kunci"]: m["arahan"] for m in self.misi.senarai(now)["misi"] if m["status"] != "siap" and m.get("kunci")} if self.misi else {}
        for i in isu:
            i["arahan"] = arahan.get(i["rujuk"], "") if i["jenis"] == "misi" and i["status"] == LULUS else ""
        pagi = self._akhir("pagi")
        jadual = [{"nama": JADUAL[n], "at": r["at"] if r else None, "ok": bool(r["ok"]) if r else None, "nota": r["nota"] if r and n != "pagi" else ""} for n in JADUAL for r in [self._akhir(n)]]
        tujuh, i7 = iso(now - dt.timedelta(days=7)), pantau.isyarat(self.db, now)
        s, c = pantau.skill(self.db, now), pantau.corak(self.db, now)
        bil = self.db.one("SELECT COUNT(*) AS n, COALESCE(SUM(palsu),0) AS p FROM isu WHERE dibuka>=?", (tujuh,))
        kenal = [j for j in c["jenis"] if j["nama"] != pantau.kunci.BELUM]
        detector = {"soalan": s["jawapan"], "keywords": sum(j["ditanya"] for j in kenal), "keypoint": sum(j["dibaiki"] for j in c["jenis"]), "jawapan": sum(j["tidak_membantu"] for j in c["jenis"]), "masalah": bil["n"], "palsu": bil["p"], "terlepas": s["alert"]["abai"]}
        ajar = self.latih.senarai_pengajaran() if self.latih else []
        larian = [dict(r) for r in self.db.all("SELECT run, mula, n, siap, lulus FROM latih WHERE siap>0 AND tamat IS NOT NULL ORDER BY mula DESC, rowid DESC LIMIT 20")] if self.latih else []
        guna = {g[0]: g for g in s["guna"]}
        tiada = self.db.one("SELECT COALESCE(SUM(count),0) AS n FROM question_topics WHERE date>=? AND answered=0", (pantau.hari(now, 6),))["n"]
        u, _ = self.tak_membantu(now, 7)
        masuk = {PRODUCT: "%d jawapan ditanda tidak membantu, %d soalan diedit atau diulang." % (u, i7["edit"] + i7["ulang"]), RESEARCH: "%d soalan pengguna tiada data." % tiada, CTO: "%d jawapan tidak sampai." % i7["gagal"],
                 SECURITY: "%d isyarat keselamatan." % sum(int(r["minggu"]) for r in pantau.keselamatan(self.db, now) if str(r["minggu"]).isdigit())}
        profil = {}
        for nama in self.nama_jabatan():
            profil[nama] = {"skill": [[k, kemahiran.BILA[k], guna[k][2] + guna[k][3]] for k, p in kemahiran.PEMILIK.items() if p == nama], "masuk": masuk.get(nama, ""),
                            "disimpan": [{"teks": a["teks"], "at": a["at"], "status": a["status"]} for a in ajar if a["jabatan"] == nama and a["status"] in ("dipakai", "tidak_membantu", "diundur")],
                            "folder": ([{"jenis": "latih", "id": r["run"], "tajuk": "Ujian %d soalan" % r["n"], "at": r["mula"], "butir": "%d daripada %d lulus" % (r["lulus"], r["siap"])} for r in larian if nama == PRODUCT or any(p["jabatan"] == nama for p in self.latih.punca(r["run"]))])
                            + ([{"jenis": "pagi", "id": str(r["rowid"]), "tajuk": "Laporan pagi", "at": r["at"], "butir": ""} for r in self.db.all("SELECT rowid, at FROM larian WHERE nama='pagi' ORDER BY at DESC LIMIT 14")] if nama == CEO else [])}
        return {"isu": isu, "pagi": json.loads(pagi["nota"]) if pagi else self._laporan(now), "pagi_at": pagi["at"] if pagi else None, "jadual": jadual, "detector": detector, "profil": profil, "emel": self.hantar is not None}

    @staticmethod
    def nama_jabatan():
        from .build_command_room import parse_depts  # import lewat: modul itu memuat semua data KB
        return [d["name"] for d in parse_depts()]

    def laporan(self, jenis, rid, jabatan):
        """Satu fail daripada folder jabatan, sebagai teks. Soalan ujian sahaja, bukan soalan pengguna."""
        if jenis == "pagi":
            r = self.db.one("SELECT * FROM larian WHERE rowid=? AND nama='pagi'", (str(rid),))
            if r:
                n = json.loads(r["nota"])
                return "Laporan pagi RoumLab, %s\n\nRosak: %s\nBerubah: %s\nPerlu perhatian: %s\n" % (r["at"][:10], n["rosak"], n["berubah"], n["perhatian"])
        r = self.db.one("SELECT * FROM latih WHERE run=?", (str(rid),)) if jenis == "latih" and self.latih else None
        if not r:
            raise JabatanError("Laporan ini sudah tiada.")
        from .latih import PUNCA
        item = [x for x in self.db.all("SELECT * FROM latih_item WHERE run=? AND lulus=0 ORDER BY n", (r["run"],)) if jabatan == PRODUCT or PUNCA[x["punca"]][1] == jabatan]
        return "Ujian automatik RoumLab, %s\nJabatan: %s\nLulus: %d daripada %d. Kos: USD %.3f.\n%s\n\n" % (r["mula"][:10], jabatan, r["lulus"], r["siap"], r["kos"] / L.MICRO, r["nota"]) + "\n\n".join(
            "%d. %s\nPunca: %s. %s\nJawapan: %s" % (x["n"], x["soalan"], PUNCA[x["punca"]][0], x["sebab"], x["jawapan"]) for x in item) + "\n"
