"""Sembang ujian bilik kerja (Faz setuju 2026-12-24): Faz bertanya kepada agent sebenar tanpa akaun pengguna, melihat laluan, langkah, sumber, token dan kos, dan menanda jawapan.
Ujian disimpan dalam pangkalan SENDIRI (`--uji-db`), jadi ia tidak pernah masuk kiraan pengguna, had beta atau kuota. Setiap perbualan ujian ialah akaun kosong baharu.
Duitnya tetap duit bajet yang sama: jumlah kos dan suis henti disalin daripada pangkalan akaun sebelum setiap soalan, dan kos ujian dicatat semula ke situ.
Tanpa Claude (`jawab` ialah None), `pratonton` memaparkan laluan dan data yang kod temui sahaja; tiada jawapan direka. Soalan, jawapan dan nota disulitkan."""
import json, threading, uuid
from . import access, auth, cipta, data_agent, error_handler, evidence, industry_compare, kuasa, latih, limits as L, messages, modal_pengguna, niat, orchestrator, pantau, pilih_lokasi, safety, sulit, tetapan
from .db import iso
from .kb import INDUSTRY_NAMES

MAKS_SENARAI = 50
EMEL_UJIAN = "@dalaman.invalid"  # domain yang tidak boleh wujud; tiada pendaftaran sebenar boleh menggunakannya
MAKS_NOTA = 500
TANDA = ("bagus", "tak_kena")
BELUM_SAMBUNG = "Sembang ujian belum disambung. Jalankan pelayan dengan --uji-db."
PILIH = "Pilih ujian yang hendak dipadam."
FAKTA, KERJA, DITOLAK, LUAR = "Fakta", "Kerja", "Ditolak", "Luar skop"
SCHEMA = """
CREATE TABLE IF NOT EXISTS ujian (
  id TEXT PRIMARY KEY, room_id TEXT NOT NULL, created_at TEXT NOT NULL, way TEXT NOT NULL, mark TEXT, tokens_in INTEGER NOT NULL DEFAULT 0, tokens_out INTEGER NOT NULL DEFAULT 0,
  cost_micro_usd INTEGER NOT NULL DEFAULT 0, body_enc TEXT NOT NULL, note_enc TEXT);
"""


class UjianError(Exception):
    pass


def pratonton(q, records, rows=None, terakhir=None):
    """Apa yang kod sudah boleh buat tanpa Claude: laluan, dan data yang akan dihantar. Medan `text` ialah penerangan tetap, bukan jawapan."""
    v = safety.check_input(q)
    if v.code == "pii":
        tutup = safety.tutup_hubungan(q)
        if tutup and orchestrator.keyword_route(tutup, rows, terakhir)[0] == "C":
            v = safety.check_input(tutup)
    if not v.ok:
        r = error_handler.reply(v.code)
        return {"cara": DITOLAK, "hasil": "ditolak", "text": r["message"], "figures": [], "gaps": [], "industri": []}
    r = orchestrator.classify(v.text, None, rows, terakhir)
    out = {"cara": {"C": KERJA, "rejected": DITOLAK, "out_of_scope": LUAR}.get(r.route, FAKTA), "hasil": "data", "kawasan": pilih_lokasi.pilih_lokasi(v.text).negeri or "", "figures": [], "gaps": [], "industri": []}
    if r.route in ("rejected", "out_of_scope"):
        return dict(out, hasil="ditolak", text=error_handler.reply(r.route)["message"] + (" (Claude boleh memilih laluan lain bagi soalan seperti ini.)" if r.route == "out_of_scope" else ""))
    if r.calc_topic or r.needs_projection:
        return dict(out, hasil="kira", text="Soalan pengiraan. Claude membaca angka dalam soalan, kemudian kod yang mengira.")
    if r.route == "C" and not cipta.perlu_data(v.text):
        return dict(out, hasil="kerja", text="Permintaan kerja. Claude akan menulis tanpa data industri.")
    if r.compare:
        data = industry_compare.build(v.text, r.compare, records, rows)["data"]
    else:
        tempat = pilih_lokasi.pilih_lokasi(v.text)
        lokasi = "langkau" if r.route == "C" or tempat.negeri is None or tempat.banyak else tempat.negeri
        data = data_agent.fetch(modal_pengguna.tanpa_modal(niat.jernih(v.text)), records, rows, industry=r.industry, location=lokasi)
    out.update(figures=[dict(evidence.public_figure(f), item=f.get("item") or "") for f in data["figures"]], gaps=list(data["gaps"]),
               industri=[INDUSTRY_NAMES[i] for i in data["industries"] if i in INDUSTRY_NAMES])
    if data["ask"] == "model":
        return dict(out, hasil="tanya", text="Agent akan bertanya cara jual dahulu: " + ", ".join(data["ask_options"]) + ".")
    if data["unanswered"]:
        return dict(out, hasil="kerja" if r.route == "C" else "tiada", text="Tiada data dalam pangkalan. " + ("Claude tetap boleh siapkan kerja ini tanpa angka pasaran." if r.route == "C" else "Agent akan menjawab tiada data."))
    return dict(out, text="Data ditemui. Claude akan menulis jawapan daripada data ini sahaja." if r.route != "C" else "Permintaan kerja. Claude akan guna data ini sebagai bahan.")


class Bilik:
    def __init__(self, db, utama, records, rows=None, jawab=None):
        self.db, self.utama, self.records, self.rows, self.jawab = db, utama, records, rows, jawab
        self.lock = threading.Lock()  # satu soalan ujian satu masa, supaya kos dikira tepat
        with db.lock:
            db.conn.executescript(SCHEMA)

    def _ruangan(self, rid, now):
        if rid:
            r = self.db.one("SELECT id, user_id FROM rooms WHERE id=?", (str(rid),))
            if not r:
                raise UjianError("Perbualan ujian ini sudah tiada. Mulakan yang baharu.")
            return r["user_id"], r["id"]
        uid = auth.add_user(self.db, "ujian-" + uuid.uuid4().hex + EMEL_UJIAN, now)
        return uid, access.create_room(self.db, uid, "Ujian dalaman", now)

    def _kos(self):
        return {(r["date"], r["model"]): (r["input_tokens"], r["output_tokens"], r["cost_micro_usd"]) for r in self.db.all("SELECT * FROM daily_costs")}

    def _salin_bajet(self):
        """Had bajet dan suis henti dinilai atas jumlah sebenar syarikat, bukan jumlah ujian sahaja."""
        baris = [tuple(r) for r in self.utama.all("SELECT date, model, input_tokens, output_tokens, cost_micro_usd FROM daily_costs")]
        with self.db.transaction():
            self.db.execute("DELETE FROM daily_costs")
            for b in baris:
                self.db.execute("INSERT INTO daily_costs (date, model, input_tokens, output_tokens, cost_micro_usd) VALUES (?,?,?,?,?)", b)
        for suis in (tetapan.STOP_AI, tetapan.WEB_SEARCH):
            tetapan.set_flag(self.db, suis, tetapan.get_flag(self.utama, suis))

    def _catat_kos(self, sebelum):
        jumlah, kini = [0, 0, 0], self._kos()  # dibaca sebelum mengunci pangkalan akaun: misi mengunci kedua-duanya dalam susunan sebaliknya
        with self.utama.transaction():
            for (tarikh, model), baru in kini.items():
                beza = [a - b for a, b in zip(baru, sebelum.get((tarikh, model), (0, 0, 0)))]
                if any(beza):
                    self.utama.execute("INSERT OR IGNORE INTO daily_costs (date, model) VALUES (?,?)", (tarikh, model))
                    self.utama.execute("UPDATE daily_costs SET input_tokens=input_tokens+?, output_tokens=output_tokens+?, cost_micro_usd=cost_micro_usd+? WHERE date=? AND model=?",
                                       (*beza, tarikh, model))
                    jumlah = [a + b for a, b in zip(jumlah, beza)]
        return jumlah

    def tanya(self, rid, soalan, now, kuasa_model=None, simpan=True, ajar=None):
        """`simpan=False`: jawapan dipulangkan sahaja dan akaun ujiannya dibuang. `ajar`: senarai pengajaran yang dicuba menggantikan yang sedang dipakai (`app/latih.py`). `kuasa_model`: jawab dengan agent baharu (`kuasa`) dan model itu; tanpanya, agent yang dipakai pengguna biasa."""
        if not str(soalan or "").strip():
            raise UjianError("Sila taip soalan dahulu.")
        sulit.encrypt("semak")  # tanpa kunci, berhenti sebelum membelanjakan token
        with self.lock:
            uid, rid = self._ruangan(rid, now)
            if kuasa_model:
                kuasa.tetapkan(self.db, uid, kuasa_model)
            dahulu = messages.terakhir(self.db, uid, rid, L.PERBUALAN_KERJA[0])
            token, model = [0, 0, 0], None
            if self.jawab is None:
                isi = dict(pratonton(soalan, self.records, self.rows, cipta.cara_terakhir(dahulu)), pratonton=True, work=[])
            else:
                self._salin_bajet()
                latih.tetapkan(self.db, latih.aktif(self.utama) if ajar is None else ajar)
                sebelum = self._kos()
                try:
                    r = self.jawab(self.db, uid, rid, soalan, now)
                finally:
                    token = self._catat_kos(sebelum)
                model = r.get("model_used")
                kod = r.get("code")
                isi = {"cara": {"rejected": DITOLAK, "out_of_scope": LUAR}.get(kod) or (KERJA if any(b["k"] == "cara" for b in r.get("work") or []) else FAKTA),
                       "hasil": "ditolak" if kod in ("rejected", "out_of_scope") else "tiada" if kod in pantau.TAK_TERJAWAB else "gagal" if not r.get("ok") else "data" if r.get("figures") else "tulis",
                       "text": r.get("text") or r.get("message") or "", "figures": r.get("figures") or [], "work": r.get("work") or [], "gaps": [], "industri": [],
                       "disclaimer": r.get("disclaimer") or "", "pratonton": False, "ok": bool(r.get("ok"))}
            uid_ujian = uuid.uuid4().hex
            isi.update(soalan=safety.tutup_hubungan(safety.clean_text(soalan)[:L.MAX_INPUT_LENGTH_CHARS], ic=True), model=model)
            if not simpan:
                self.db.execute("DELETE FROM users WHERE id=? AND email LIKE ?", (uid, "%" + EMEL_UJIAN))
                return dict(isi, kos_usd="%.6f" % (token[2] / L.MICRO))
            self.db.execute("INSERT INTO ujian (id, room_id, created_at, way, tokens_in, tokens_out, cost_micro_usd, body_enc) VALUES (?,?,?,?,?,?,?,?)",
                            (uid_ujian, rid, iso(now), isi["cara"], *token, sulit.encrypt(json.dumps(isi, ensure_ascii=False))))
            return self._satu(self.db.one("SELECT * FROM ujian WHERE id=?", (uid_ujian,)))

    @staticmethod
    def _satu(r):
        return dict(json.loads(sulit.decrypt(r["body_enc"])), id=r["id"], room_id=r["room_id"], created_at=r["created_at"], tanda=r["mark"], tokens_in=r["tokens_in"],
                    tokens_out=r["tokens_out"], kos_usd="%.4f" % (r["cost_micro_usd"] / L.MICRO), nota=sulit.decrypt(r["note_enc"]) if r["note_enc"] else "")

    def senarai(self, tanda=None):
        if tanda is not None and tanda not in TANDA:
            raise UjianError("Tapisan tidak sah.")
        sql, p = ("WHERE mark=?", (tanda,)) if tanda else ("", ())
        return [self._satu(r) for r in self.db.all("SELECT * FROM ujian %s ORDER BY created_at DESC, rowid DESC LIMIT %d" % (sql, MAKS_SENARAI), p)]

    def tak_kena(self, sejak="", kecuali=()):
        return sum(r["id"] not in kecuali for r in self.db.all("SELECT id FROM ujian WHERE mark='tak_kena' AND created_at>?", (sejak,)))

    def satu(self, uid):
        r = self.db.one("SELECT * FROM ujian WHERE id=?", (str(uid),))
        if not r:
            raise UjianError("Ujian ini sudah tiada.")
        return self._satu(r)

    def tandakan(self, uid, tanda, nota):
        if tanda is not None and tanda not in TANDA:
            raise UjianError("Tanda tidak sah.")
        if not isinstance(nota, str) or len(nota) > MAKS_NOTA:
            raise UjianError("Nota paling panjang %d aksara." % MAKS_NOTA)
        nota = safety.tutup_hubungan(safety.clean_text(nota), ic=True)
        n = self.db.execute("UPDATE ujian SET mark=?, note_enc=? WHERE id=?", (tanda, sulit.encrypt(nota) if nota else None, str(uid))).rowcount
        if not n:
            raise UjianError("Ujian ini sudah tiada.")

    def padam(self, uid=None):
        """Padam satu ujian, atau semuanya bersama perbualannya."""
        if uid:
            return self.db.execute("DELETE FROM ujian WHERE id=?", (str(uid),)).rowcount
        with self.db.transaction():
            n = self.db.execute("DELETE FROM ujian").rowcount
            self.db.execute("DELETE FROM users WHERE email LIKE ?", ("%" + EMEL_UJIAN,))  # hanya akaun ujian, walaupun pangkalan tersalah sambung
        return n

    def ringkasan(self):
        r = self.db.one("SELECT COUNT(*) AS n, COALESCE(SUM(mark='bagus'),0) AS b, COALESCE(SUM(mark='tak_kena'),0) AS t, COALESCE(SUM(cost_micro_usd),0) AS k FROM ujian")
        return {"jumlah": r["n"], "bagus": r["b"], "tak_kena": r["t"], "kos_usd": "%.2f" % (r["k"] / L.MICRO)}
