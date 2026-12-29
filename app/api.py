"""API akaun, ruangan dan panel admin (peringkat 1b; dokumen 8 bahagian 4.1). Modul ini tidak bergantung pada HTTP server:
`App.handle` menerima kaedah, laluan, badan JSON, token sesi dan IP, dan memulangkan (status, data, token_sesi_baharu).
`token_sesi_baharu` ialah None (kuki tidak berubah), "" (buang kuki) atau token (tetapkan kuki).
Setiap laluan ruangan menapis `user_id` daripada sesi (403). Emel dihantar melalui `outbox` yang diberi pemanggil.
`jawab` ialah fungsi (db, user_id, room_id, soalan, masa) -> kamus `channel.answer` (`app/sambungan.py`); None bermaksud kunci Claude belum diisi.
`ringkas` ialah fungsi (db, user_id, room_id, masa) yang menutup ruangan dengan ringkasan (`ingatan.tutup_ruangan`, menyemak persetujuan memori); None menutup tanpa ringkasan."""
import datetime as dt, hashlib, re, threading, time
from . import access, auth, belajar, catatan, cost, eksport, error_handler, gambar, jemputan, jualan, limits, ingatan, jabatan, kbdata, kuasa, laporan, latih, messages, misi, pantau, persetujuan, pilih_lokasi, pilih_tempat, profil, projek, quota, safety, sandaran, set_ujian, sulit, tetapan, totp, uji_dalaman
from .claude import HARGA
from .db import iso
from .kb import KUMPULAN_NAMES, kumpulan

FOLDER = (("bisnes", "Bisnes saya"), ("gaya", "Cara jawapan"), ("lain", "Perkara lain"))  # Faz 2026-12-24
ITEM = r"/api/memory/(?P<item>kawasan|nota|ringkasan)(?:/(?P<iid>[0-9a-f]{32}))?"
PROJEK, HASIL = r"/api/projects/(?P<pid>[0-9a-f]{32})", r"/api/results/(?P<hid>[0-9a-f]{32})"
JUALAN = r"/api/sales/(?P<jid>[0-9a-f]{32})"
LAPORAN = r"/api/reports/(?P<lid>[0-9a-f]{32})"
MSG_NO_MODEL = "Agent belum disambung. Soalan ini tidak disimpan dan tidak dikira."
MSG_NO_ITEM = "Catatan ini sudah tiada."
MSG_CONSENT = "Persetujuan terma, dasar privasi dan simpanan perbualan diperlukan untuk mendaftar."
MSG_CLOSED = "Ruangan ini sudah ditutup. Mulakan ruangan baharu untuk teruskan."
MSG_INTERNAL = "Berlaku masalah di pihak kami. Sila cuba lagi sebentar lagi."
MSG_LOGIN_FAILED = "Emel atau kata laluan tidak betul, atau emel belum disahkan."
MSG_LINK_BAD = "Pautan tidak sah atau sudah tamat."
MSG_NO_KEY = "Kunci penyulitan belum ditetapkan pada pelayan."
MSG_MASIH = "Jawapan sebelum ini masih disiapkan. Tunggu sebentar."
MSG_TIADA_JAWAPAN = "Tiada jawapan yang sedang disiapkan."
MSG_KUASA = "Pilihan model hanya untuk akaun ujian buat masa ini."
MSG_MODEL = "Pilihan model tidak sah."
MSG_GAMBAR = "Lampiran gambar hanya untuk akaun ujian buat masa ini."
MSG_GANTI = "Hanya mesej terakhir boleh diubah. Muat semula ruangan, kemudian cuba lagi."
MSG_CARA = "Cara jawab tidak sah."
SIMPAN_JAWAPAN_SAAT = 600  # jawapan siap yang belum diambil dibuang daripada ingatan; salinannya sudah disimpan dalam ruangan
DEFAULT_TITLE = "Ruangan baharu"
CONSENT_REQUIRED = (("terms_consent", "terma"), ("privacy_consent", "privasi"), ("saving_consent", "simpan_perbualan"))
MEMORY = persetujuan.MEMORI  # kotak pilihan memori agent (Faz 2026-12-24); boleh ditukar bila-bila masa dalam Tetapan akaun
CONSENT_OPTIONAL = (("audit_consent", "audit"), ("memory_consent", MEMORY))


class ApiError(Exception):
    def __init__(self, status, message, extra=None):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra or {}


LALUAN_MESEJ = re.compile(r"/api/rooms/[0-9a-f]{32}/messages\Z")


def _text(body, name):
    v = body.get(name)
    if v is not None and not isinstance(v, str):
        raise ApiError(400, "Medan %s tidak sah." % name)
    return v or ""


def _rm_usd(micro):
    return "%.2f" % (micro / limits.MICRO)


class App:
    def __init__(self, db, outbox, limiter=None, jawab=None, clock=None, ringkas=None, uji=None, emel_sahaja=None, claude=None):
        self.claude = claude  # untuk status panel admin sahaja
        self.emel_sahaja = auth.normalise_email(emel_sahaja) if emel_sahaja else None  # deploy ujian: hanya satu emel boleh mendaftar
        self.uji = uji  # sembang ujian bilik kerja (uji_dalaman.Bilik), pangkalan berasingan; None bermaksud belum disambung
        pantau.sedia(db)
        belajar.sedia(db)
        self.misi = misi.Misi(uji.db, db, kbdata.terkini(kbdata.load_rows()), uji.tak_kena) if uji else None  # hanya bersama pangkalan bilik kerja
        self.latih = latih.Latih(db, uji, (lambda s, t: claude.haiku(s, t, 400, 40)) if claude else None, HARGA, lambda: self.clock(), lambda run: self.jabatan.semak()) if uji else None
        self.jabatan = jabatan.Jabatan(db, self.misi, self.latih, lambda: self.clock(), lambda: (claude.status() if claude else None, outbox.status() if hasattr(outbox, "status") else None),
                                       (lambda t, isi: outbox.send(self.kuasa_emel, t, isi)) if self.emel_sahaja else None)
        self.set = set_ujian.Set(uji, lambda: self.clock()) if uji else None  # ujian 20 soalan
        self.db, self.outbox, self.jawab, self.ringkas = db, outbox, jawab, ringkas
        self.kuasa_emel = self.emel_sahaja  # akaun yang boleh menghidupkan Kuasa Penuh
        self.kerja, self.kunci_kerja = {}, threading.Lock()  # jawapan yang disiapkan di belakang, dalam ingatan sahaja
        self.liputan = None  # senarai industri dengan data kos, dikira sekali
        self.limiter = limiter or auth.RateLimiter()
        self.clock = clock or (lambda: dt.datetime.now(dt.timezone.utc).replace(tzinfo=None))
        r = r"/api/rooms/(?P<rid>[0-9a-f]{32})"
        # (kaedah, corak, fungsi, perlu sesi)
        self.routes = [(m, re.compile(p + r"\Z"), f, s) for m, p, f, s in (
            ("GET", "/api/config", self.config, False),
            ("POST", "/api/register", self.register, False),
            ("POST", "/api/verify", self.verify, False),
            ("POST", "/api/verify/resend", self.resend, False),
            ("POST", "/api/login", self.login, False),
            ("POST", "/api/logout", self.logout, True),
            ("POST", "/api/password/forgot", self.forgot, False),
            ("POST", "/api/password/reset", self.reset, False),
            ("POST", "/api/2fa/setup", self.totp_setup, True),
            ("POST", "/api/2fa/enable", self.totp_enable, True),
            ("POST", "/api/2fa/disable", self.totp_disable, True),
            ("GET", "/api/account", self.account, True),
            ("POST", "/api/account/support", self.support, True),
            ("POST", "/api/account/memory", self.memory, True),
            ("POST", "/api/account/learning", self.learning, True),
            ("GET", "/api/quota", self.quota, True),
            ("GET", "/api/rooms", self.rooms, True),
            ("POST", "/api/rooms", self.new_room, True),
            ("GET", r, self.room, True),
            ("PATCH", r, self.edit_room, True),
            ("DELETE", r, self.delete_room, True),
            ("POST", r + "/close", self.close, True),
            ("GET", "/api/profile", self.profile, True),
            ("PUT", "/api/profile", self.save_profile, True),
            ("DELETE", "/api/profile", self.delete_profile, True),
            ("GET", "/api/memory", self.memory_items, True),
            ("DELETE", "/api/memory", self.clear_memory, True),
            ("POST", "/api/memory/nota", self.add_memory, True),
            ("DELETE", r"/api/memory/folder/(?P<folder>bisnes|gaya|lain)", self.clear_folder, True),
            ("PATCH", ITEM, self.edit_memory, True),
            ("DELETE", ITEM, self.delete_memory, True),
            ("POST", r + "/messages", self.send, True),
            ("GET", r + "/answer", self.jawapan, True),
            ("POST", "/api/account/power", self.tukar_kuasa, True),
            ("GET", "/api/projects", self.projects, True),
            ("POST", "/api/projects", self.new_project, True),
            ("GET", PROJEK, self.project, True),
            ("PATCH", PROJEK, self.rename_project, True),
            ("DELETE", PROJEK, self.delete_project, True),
            ("POST", "/api/feedback", self.feedback, True),
            ("GET", "/api/sales", self.sales, True),
            ("PATCH", JUALAN, self.edit_sale, True),
            ("DELETE", JUALAN, self.delete_sale, True),
            ("GET", r + "/export", self.export_room, True),
            ("GET", PROJEK + "/export", self.export_project, True),
            ("POST", "/api/results", self.save_result, True),
            ("GET", HASIL, self.result, True),
            ("DELETE", HASIL, self.delete_result, True),
            ("POST", PROJEK + "/reports", self.new_report, True),
            ("GET", "/api/reports", self.reports, True),
            ("GET", LAPORAN, self.report, True),
            ("DELETE", LAPORAN, self.delete_report, True),
            ("POST", "/api/account/export", self.export, True),
            ("GET", "/api/coverage", self.coverage, True),
            ("DELETE", "/api/account", self.delete_account, True),
        )]

    # -- penghala --------------------------------------------------------------
    def handle(self, method, path, body=None, token=None, ip="", query=None):
        try:
            found = False
            for m, pattern, fn, needs_session in self.routes:
                match = pattern.match(path)
                if not match:
                    continue
                found = True
                if m != method:
                    continue
                req = {"body": body or {}, "token": token, "ip": ip, "query": query or {}, "now": self.clock()}
                req.update(match.groupdict())
                if needs_session:
                    req["uid"] = access.require_session(self.db, token, req["now"])
                status, data, *cookie = fn(req)
                return status, data, (cookie[0] if cookie else None)
            return (405, {"error": "kaedah tidak dibenarkan"}, None) if found else (404, {"error": "tiada"}, None)
        except Exception as exc:
            r = self._failed(exc)
            jenis = (pantau.HAD_CUBAAN if r[0] == 429 and not isinstance(exc, quota.QuotaExceeded) else pantau.KOD_SALAH if isinstance(exc, auth.InviteInvalid)
                     else pantau.MASUK_GAGAL if isinstance(exc, ApiError) and exc.message == MSG_LOGIN_FAILED else None)
            if jenis:
                self.isyarat(jenis)
            return r

    def isyarat(self, jenis):
        """Tambah satu kiraan keselamatan (bilangan sahaja). Kegagalan mengira tidak menjejaskan jawapan."""
        try:
            pantau.catat_keselamatan(self.db, jenis, self.clock())
        except Exception:
            pass

    def _failed(self, exc):
        if isinstance(exc, ApiError):
            return exc.status, dict(exc.extra, error=exc.message), None
        if isinstance(exc, profil.ButiranError):
            return 400, {"error": str(exc)}, None
        if isinstance(exc, access.Unauthorized):
            return 401, {"error": "Sesi anda sudah tamat atau belum log masuk. Sila log masuk semula."}, None
        if isinstance(exc, access.Forbidden):
            return 403, {"error": "Perkara ini sudah tiada atau bukan milik anda."}, None
        if isinstance(exc, quota.QuotaExceeded):
            return exc.status, {"error": exc.message}, None
        if isinstance(exc, auth.RegistrationFull):
            return 403, {"error": str(exc), "beta_full": True}, None
        if isinstance(exc, auth.AuthError):
            msg = str(exc)
            return (429 if msg.startswith("terlalu banyak") else 400), {"error": msg[:1].upper() + msg[1:]}, None
        if isinstance(exc, (sulit.SulitError, totp.TotpError)):
            return 503, {"error": MSG_NO_KEY}, None
        self.jabatan.lihat_ralat()
        return 500, {"error": MSG_INTERNAL}, None  # teks pengecualian mentah tidak pernah dipulangkan

    # -- akaun -----------------------------------------------------------------
    def config(self, req):
        return 200, {"invite_code_required": tetapan.get_flag(self.db, tetapan.INVITE_REQUIRED)}

    def register(self, req):
        b = req["body"]
        if any(b.get(field) is not True for field, _ in CONSENT_REQUIRED):
            raise ApiError(400, MSG_CONSENT)
        consents = [kind for field, kind in CONSENT_REQUIRED + CONSENT_OPTIONAL if b.get(field) is True]
        auth.register_user(self.db, _text(b, "email"), _text(b, "password"), _text(b, "display_name"), _text(b, "invite_code"),
                           req["now"], self.outbox, self.limiter, ip=req["ip"], consents=consents, hanya=self.emel_sahaja)
        return 202, {"message": "Semak emel anda untuk teruskan."}

    def verify(self, req):
        if not auth.verify_email(self.db, _text(req["body"], "token"), req["now"]):
            raise ApiError(400, MSG_LINK_BAD)
        return 200, {"message": "Emel disahkan. Sila log masuk."}

    def resend(self, req):
        auth.request_verification(self.db, _text(req["body"], "email"), req["now"], self.outbox, self.limiter, ip=req["ip"])
        return 202, {"message": "Jika emel itu berdaftar dan belum disahkan, pautan baharu dihantar."}

    def login(self, req):
        b = req["body"]
        auth.purge_expired(self.db, req["now"])  # token emel dan sesi tamat tidak disimpan (Dasar Privasi)
        status, uid = auth.login(self.db, _text(b, "email"), _text(b, "password"), req["now"], self.limiter,
                                 ip=req["ip"], code=_text(b, "code") or None)
        if status == auth.LOGIN_NEEDS_CODE:
            raise ApiError(401, "Masukkan kod 2FA.", {"needs_code": True})
        if status != auth.LOGIN_OK:
            raise ApiError(401, MSG_LOGIN_FAILED)
        return 200, {"message": "Berjaya log masuk."}, auth.create_session(self.db, uid, req["now"])

    def logout(self, req):
        auth.end_session(self.db, req["token"])
        return 204, None, ""

    def forgot(self, req):
        auth.request_password_reset(self.db, _text(req["body"], "email"), req["now"], self.outbox, self.limiter, ip=req["ip"])
        return 202, {"message": "Jika emel itu berdaftar, pautan set semula dihantar."}

    def reset(self, req):
        b = req["body"]
        if not self.limiter.allow("set-semula-ip", req["ip"], auth.LOGIN_ATTEMPTS_PER_IP):  # setiap cubaan menjalankan scrypt
            raise ApiError(429, "Terlalu banyak cubaan, cuba lagi nanti.")
        uid = auth.reset_password(self.db, _text(b, "token"), _text(b, "password"), req["now"], self.outbox)
        if not uid:
            raise ApiError(400, MSG_LINK_BAD)
        if not self.db.one("SELECT verified_at FROM users WHERE id=?", (uid,))["verified_at"]:
            return 200, {"message": "Kata laluan ditukar, tetapi akaun belum boleh diaktifkan kerana beta sudah penuh."}, ""
        return 200, {"message": "Kata laluan ditukar. Sila log masuk."}, ""

    def _kata_laluan(self, uid, body):
        stored = self.db.one("SELECT password_hash FROM users WHERE id=?", (uid,))["password_hash"]
        if not auth.verify_password(_text(body, "password"), stored or auth.DUMMY_HASH):  # sesi curi sahaja tidak cukup
            raise ApiError(400, "Kata laluan tidak betul.")

    def export(self, req):
        """Salinan semua data pengguna sendiri. Kata laluan diminta semula kerana satu panggilan memulangkan segala-galanya."""
        uid = req["uid"]
        if not self.limiter.allow("muat-turun", uid, auth.LOGIN_ATTEMPTS_PER_EMAIL):
            raise ApiError(429, "Terlalu banyak cubaan, cuba lagi nanti.")
        self._kata_laluan(uid, req["body"])
        return 200, {"sections": eksport.kumpul(self.db, uid), "created_at": iso(req["now"])}

    def coverage(self, req):
        """Industri yang ada baris data kos dalam kb-data, dikira daripada data sebenar dan bukan ditaip."""
        if self.liputan is None:  # fail tidak berubah semasa pelayan berjalan
            ada = {kumpulan(r["industri"]) for r in kbdata.load_rows() if r["status"] != "Tiada data"}
            self.liputan = [{"name": n, "costs": k in ada} for k, n in KUMPULAN_NAMES.items()]
        return 200, {"industries": self.liputan}

    def totp_setup(self, req):
        uid = req["uid"]
        if not self.limiter.allow("2fa-sedia", uid, auth.LOGIN_ATTEMPTS_PER_EMAIL):
            raise ApiError(429, "Terlalu banyak cubaan, cuba lagi nanti.")
        self._kata_laluan(uid, req["body"])
        secret, uri = auth.begin_totp_setup(self.db, req["uid"])
        return 200, {"secret": secret, "uri": uri}

    def totp_enable(self, req):
        codes = auth.confirm_totp_setup(self.db, req["uid"], _text(req["body"], "code"), req["now"], self.limiter)
        return 200, {"recovery_codes": codes}

    def totp_disable(self, req):
        b = req["body"]
        auth.disable_totp(self.db, req["uid"], _text(b, "password"), _text(b, "code"), req["now"], self.limiter, self.outbox)
        return 204, None

    def account(self, req):
        """Butiran akaun sendiri untuk skrin. Emel tidak dipulangkan kerana skrin tidak memerlukannya, dan ID sokongan hanya melalui `support`.
        `key`: cincangan supaya skrin tahu akaun sudah bertukar dalam tab lain."""
        uid = req["uid"]
        self._sedia_kuasa(uid)
        u = self.db.one("SELECT display_name, totp_enabled_at FROM users WHERE id=?", (uid,))
        return 200, {"display_name": u["display_name"], "key": hashlib.sha256(("akaun:" + uid).encode()).hexdigest()[:16],
                     "fresh": not self.db.one("SELECT 1 FROM rooms WHERE user_id=? LIMIT 1", (uid,)),  # ayat skrin utama bagi pengguna baharu
                     "totp_enabled": bool(u["totp_enabled_at"]), "memory": persetujuan.ada(self.db, uid, MEMORY),
                     "learning": persetujuan.ada(self.db, uid, belajar.PERSETUJUAN) if belajar.hidup(self.db) else None,  # None: ciri belum dibuka, jadi skrin tidak menunjukkannya
                     "power": kuasa.model(self.db, uid), "power_allowed": self._boleh_kuasa(uid)}

    def support(self, req):
        """ID sokongan, selepas kata laluan ditaip semula (Faz 2026-12-27)."""
        uid = req["uid"]
        if not self.limiter.allow("id-sokongan", uid, auth.LOGIN_ATTEMPTS_PER_EMAIL):
            raise ApiError(429, "Terlalu banyak cubaan, cuba lagi nanti.")
        self._kata_laluan(uid, req["body"])
        return 200, {"support_id": auth.format_support_id(self.db.one("SELECT support_id FROM users WHERE id=?", (uid,))["support_id"])}

    def memory(self, req):
        on = req["body"].get("on")
        if not isinstance(on, bool):
            raise ApiError(400, "Medan on tidak sah.")
        if on:
            persetujuan.beri(self.db, req["uid"], MEMORY, req["now"])
        else:
            ingatan.matikan(self.db, req["uid"], req["now"])
        return 200, {"memory": on}

    def learning(self, req):
        """Pilihan pengguna: benarkan butir pasaran tanpa identiti dikumpul (`app/belajar.py`). Boleh ditarik balik bila-bila masa; kiraan yang sudah tanpa identiti tidak dapat dikenal semula."""
        on = req["body"].get("on")
        if not isinstance(on, bool):
            raise ApiError(400, "Medan on tidak sah.")
        if on and not belajar.hidup(self.db):
            raise ApiError(409, "Ciri ini belum dibuka.")
        (persetujuan.beri if on else persetujuan.tarik)(self.db, req["uid"], belajar.PERSETUJUAN, req["now"])
        return 200, {"learning": on}

    # -- Titik mula saya dan Memori agent (Faz 2026-12-24) --------------------------
    def profile(self, req):
        return 200, {"profile": profil.butiran(self.db, req["uid"]),
                     "options": {"states": pilih_tempat.pilihan(), "industries": [{"id": k, "name": v} for k, v in KUMPULAN_NAMES.items()],
                                 "capital": list(profil.MODAL.items()), "helpers": list(profil.BANTUAN.items())}}

    def save_profile(self, req):
        return 200, {"profile": profil.simpan_butiran(self.db, req["uid"], req["body"])}

    def delete_profile(self, req):
        profil.padam_butiran(self.db, req["uid"])
        return 204, None

    def memory_items(self, req):
        """Semua yang agent ingat tentang pengguna ini, disusun dalam tiga folder untuk skrin Memori agent."""
        uid = req["uid"]
        tajuk = {r["id"]: r["title"] for r in access.list_rooms(self.db, uid)}
        isi = {f: [] for f, _ in FOLDER}
        for n in catatan.senarai(self.db, uid):
            isi[n["kind"] if n["kind"] in catatan.BEBAS else "bisnes"].append(
                {"path": "nota/" + n["id"], "label": n["label"], "text": n["text"], "room": tajuk.get(n["room_id"]), "max": catatan.BEBAS.get(n["kind"], catatan.MAKS)})
        items = isi["bisnes"]
        k = pilih_lokasi.baca_ingatan(self.db, uid)
        if k:
            items.append({"path": "kawasan", "label": "Kawasan terakhir", "text": pilih_lokasi.nama_tempat(pilih_lokasi.Lokasi(k[0], k[1], "memory", False, False)), "room": None, "max": 100})
        items += [{"path": "ringkasan/" + r["room_id"], "label": "Ringkasan ruangan", "text": r["teks"], "room": tajuk.get(r["room_id"]), "max": ingatan.MAKS_AKSARA} for r in ingatan.semua(self.db, uid)]
        return 200, {"on": persetujuan.ada(self.db, uid, MEMORY),
                     "folders": [{"id": f, "name": nama, "items": isi[f], "add_max": catatan.BEBAS.get(f), "limit": catatan.HAD if f in catatan.BEBAS else None} for f, nama in FOLDER]}

    def clear_memory(self, req):
        ingatan.kosongkan(self.db, req["uid"])
        return 204, None

    def add_memory(self, req):
        folder = _text(req["body"], "folder")
        if folder not in catatan.BEBAS:
            raise ApiError(400, "Folder tidak sah.")
        catatan.tambah(self.db, req["uid"], folder, _text(req["body"], "text"), None, req["now"])
        return 201, {"message": "Catatan disimpan."}

    def clear_folder(self, req):
        if req["folder"] == "bisnes":
            ingatan.kosongkan_bisnes(self.db, req["uid"])
        else:
            catatan.padam_jenis(self.db, req["uid"], (req["folder"],))
        return 204, None

    def edit_memory(self, req):
        uid, text = req["uid"], _text(req["body"], "text")
        if not persetujuan.ada(self.db, uid, MEMORY):
            raise ApiError(409, "Memori agent dimatikan.")
        if req["item"] == "kawasan":
            tempat = pilih_lokasi.kesan_tempat("di " + text)
            if len(tempat) != 1:
                raise ApiError(400, "Taip satu negeri atau daerah di Malaysia.")
            ok = pilih_lokasi.ingat_lokasi(self.db, uid, *tempat[0])
        elif req["item"] == "nota":
            ok = catatan.ubah(self.db, uid, req["iid"], text, req["now"])
        else:
            ok = ingatan.ubah_ringkasan(self.db, uid, req["iid"], text)
        if not ok:
            raise ApiError(404, MSG_NO_ITEM)
        return 204, None

    def delete_memory(self, req):
        uid = req["uid"]
        ok = (pilih_lokasi.padam_ingatan(self.db, uid) if req["item"] == "kawasan"
              else (catatan.padam if req["item"] == "nota" else ingatan.padam_ringkasan)(self.db, uid, req["iid"]))
        if not ok:
            raise ApiError(404, MSG_NO_ITEM)
        return 204, None

    def delete_account(self, req):
        b = req["body"]
        auth.delete_account(self.db, req["uid"], _text(b, "password"), _text(b, "code") or None, req["now"], self.limiter)
        return 204, None, ""

    # -- ruangan ---------------------------------------------------------------
    def quota(self, req):
        return 200, quota.quota_status(self.db, req["uid"], req["now"])

    def rooms(self, req):
        q = req["query"].get("q")
        found = access.search_rooms(self.db, req["uid"], q) if q else access.list_rooms(self.db, req["uid"])
        return 200, {"rooms": found}

    def new_room(self, req):
        title = safety.tutup_hubungan(_text(req["body"], "title").strip(), ic=True) or DEFAULT_TITLE  # tajuk datang daripada soalan pertama (peraturan 5)
        pid = _text(req["body"], "project_id") or None  # sembang baharu dari dalam projek (Faz 2026-12-27)
        if pid:
            projek.semak(self.db, req["uid"], pid)
        # Skrin mencipta ruangan bersama soalan pertama. Jika soalan itu gagal, ruangan kosong dipakai semula supaya kuota tidak habis tanpa jawapan.
        kosong = self.db.one("SELECT id FROM rooms WHERE user_id=? AND status='active' AND message_count=0 "
                             "AND NOT EXISTS (SELECT 1 FROM messages WHERE room_id=rooms.id) ORDER BY created_at DESC, id DESC LIMIT 1",
                             (req["uid"],)) if req["body"].get("reuse_empty") is True else None
        if kosong:
            rid = kosong["id"]
            access.rename_room(self.db, req["uid"], rid, title)
        else:
            rid = quota.start_room(self.db, req["uid"], title, req["now"])
        projek.letak_ruangan(self.db, req["uid"], rid, pid)  # ruangan kosong yang dipakai semula tidak membawa projek lamanya
        return 201, {"room_id": rid, "rooms_remaining": quota.quota_status(self.db, req["uid"], req["now"])["rooms_remaining"]}

    def room(self, req):
        uid, rid = req["uid"], req["rid"]
        room = access.get_room(self.db, uid, rid)
        disimpan = projek.mesej_disimpan(self.db, uid, rid)
        dinilai = messages.penilaian(self.db, uid, rid)
        room["messages"] = [dict({k: m[k] for k in ("id", "role", "text", "figures", "suggested_questions", "created_at", "work")}, saved=m["id"] in disimpan, helpful=dinilai.get(m["id"]))
                            for m in messages.list_messages(self.db, uid, rid)]
        k = self.kerja.get(rid)
        room["pending"] = k["soalan"] if k and k["hasil"] is None else None  # skrin menyambung menunggu selepas dimuat semula
        room["pending_replace"] = k["ganti"] if room["pending"] else None
        room["answer_mode"] = kuasa.cara(self.db, rid)
        room["usage_percent"] = quota.room_meter(self.db, uid, rid)["usage_percent"]
        return 200, room

    def edit_room(self, req):
        """Tukar tajuk, semat atau projek ruangan; hanya medan yang diberi diubah, dan semuanya disahkan sebelum apa-apa ditulis."""
        uid, rid, b = req["uid"], req["rid"], req["body"]
        title = safety.tutup_hubungan(_text(b, "title").strip(), ic=True)
        if not {"title", "pinned", "project_id"} & set(b):
            raise ApiError(400, "Tiada perubahan diberi.")
        if "title" in b and not title:
            raise ApiError(400, "Tajuk tidak boleh kosong.")
        if not isinstance(b.get("pinned", False), bool):
            raise ApiError(400, "Medan pinned tidak sah.")
        pid = _text(b, "project_id") or None
        with self.db.transaction():
            if "project_id" in b:
                projek.letak_ruangan(self.db, uid, rid, pid)
            if "title" in b:
                access.rename_room(self.db, uid, rid, title)
            if "pinned" in b:
                access.pin_room(self.db, uid, rid, b["pinned"])
        return 204, None

    # -- projek dan Hasil (peringkat 3) ------------------------------------------
    def projects(self, req):
        return 200, {"projects": projek.senarai(self.db, req["uid"]), "limit": projek.HAD_PROJEK}

    def new_project(self, req):
        return 201, {"id": projek.cipta(self.db, req["uid"], _text(req["body"], "name"), req["now"])}

    def project(self, req):
        return 200, projek.buka(self.db, req["uid"], req["pid"])

    def rename_project(self, req):
        projek.tukar_nama(self.db, req["uid"], req["pid"], _text(req["body"], "name"))
        return 204, None

    def delete_project(self, req):
        projek.padam(self.db, req["uid"], req["pid"])
        return 204, None

    def sales(self, req):
        """Catatan jualan sebenar pengguna, terbaharu dahulu, dengan nama projeknya."""
        nama = {p["id"]: p["name"] for p in projek.senarai(self.db, req["uid"])}
        return 200, {"sales": [dict(r, project=nama.get(r["project_id"])) for r in jualan.senarai(self.db, req["uid"])]}

    def edit_sale(self, req):
        jualan.ubah(self.db, req["uid"], req["jid"], req["body"], (req["now"] + quota.MY_OFFSET).date())
        return 204, None

    def delete_sale(self, req):
        jualan.padam(self.db, req["uid"], req["jid"])
        return 204, None

    def export_room(self, req):
        return 200, eksport.ruangan(self.db, req["uid"], req["rid"], req["now"])

    def export_project(self, req):
        return 200, eksport.projek_penuh(self.db, req["uid"], req["pid"], req["now"])

    def feedback(self, req):
        v = req["body"].get("helpful")
        if v is not None and not isinstance(v, bool):
            raise ApiError(400, "Penilaian tidak sah.")
        lama, soalan = messages.nilai(self.db, req["uid"], _text(req["body"], "message_id"), v, req["now"])
        try:
            pantau.catat_penilaian(self.db, soalan, lama, v, req["now"])
        except Exception:  # kiraan sahaja; penilaian tetap disimpan
            pass
        return 204, None

    def save_result(self, req):
        b = req["body"]
        return 201, {"id": projek.simpan_hasil(self.db, req["uid"], _text(b, "project_id"), _text(b, "message_id"), req["now"])}

    def result(self, req):
        return 200, projek.hasil(self.db, req["uid"], req["hid"])

    def delete_result(self, req):
        projek.padam_hasil(self.db, req["uid"], req["hid"])
        return 204, None

    def new_report(self, req):
        b = req["body"]
        return 201, {"id": laporan.cipta(self.db, req["uid"], req["pid"], _text(b, "title"), b.get("result_ids"), _text(b, "open_items"), req["now"])}

    def reports(self, req):
        return 200, {"reports": laporan.senarai(self.db, req["uid"])}

    def report(self, req):
        return 200, laporan.buka(self.db, req["uid"], req["lid"])

    def delete_report(self, req):
        laporan.padam(self.db, req["uid"], req["lid"])
        return 204, None

    def delete_room(self, req):
        access.delete_room(self.db, req["uid"], req["rid"])
        return 204, None

    def close(self, req):
        if self.ringkas:
            self.ringkas(self.db, req["uid"], req["rid"], req["now"])
        else:
            access.close_room(self.db, req["uid"], req["rid"])
        return 204, None

    def send(self, req):
        uid, rid = req["uid"], req["rid"]
        if access.get_room(self.db, uid, rid)["status"] == "closed":
            raise ApiError(409, MSG_CLOSED)
        text = _text(req["body"], "text")
        if self.jawab is None:
            raise ApiError(503, MSG_NO_MODEL, {"no_model": True})
        self._sedia_kuasa(uid)
        foto = req["body"].get("image")
        if foto is not None:
            if not kuasa.model(self.db, uid):
                raise ApiError(403, MSG_GAMBAR)
            try:
                foto = gambar.sahkan(foto)
            except gambar.GambarError as e:
                raise ApiError(400, str(e))
        ganti = _text(req["body"], "replace") or None  # id soalan terakhir yang diubah: jawapan baharu menggantikan giliran itu
        if ganti and (not kuasa.model(self.db, uid) or (messages.pasangan_akhir(self.db, uid, rid) or (None,))[0] != ganti):
            raise ApiError(409, MSG_GANTI)
        if kuasa.model(self.db, uid):  # boleh mengambil beberapa minit: dijalankan di belakang supaya telefon tidak memutuskan permintaan
            cara = req["body"].get("mode")  # cara jawab bagi ruangan ini; jika tidak dihantar, pilihan terakhir kekal
            if cara is not None and (not isinstance(cara, str) or cara not in kuasa.CARA):
                raise ApiError(400, MSG_CARA)
            return self._belakang(uid, rid, text, req["now"], cara, foto, ganti)
        return self._jawab(uid, rid, text, req["now"])

    def boleh_gambar(self, path, token):
        """Benar jika permintaan ini boleh membawa gambar (badan besar): laluan mesej dan akaun Kuasa Penuh sahaja, disemak sebelum badan dibaca."""
        if not LALUAN_MESEJ.match(path):
            return False
        try:
            return self._boleh_kuasa(access.require_session(self.db, token, self.clock()))
        except access.Unauthorized:
            return False

    def _belakang(self, uid, rid, text, now, cara=None, foto=None, ganti=None):
        with self.kunci_kerja:
            self._buang_kerja_lama()
            if any(k["uid"] == uid and k["hasil"] is None for k in self.kerja.values()):
                raise ApiError(409, MSG_MASIH)
            if cara is not None:  # selepas semakan di atas, supaya jawapan yang sedang berjalan tidak bertukar cara
                kuasa.tetapkan_cara(self.db, rid, cara)
            k = self.kerja[rid] = {"uid": uid, "soalan": text, "ganti": ganti, "hasil": None, "mula": time.monotonic()}

        def jalan():
            try:
                k["hasil"] = self._jawab(uid, rid, text, now, foto, ganti)
            except Exception as exc:  # benang belakang: ralat mesti sampai kepada skrin, bukan hilang
                r = error_handler.from_exception(exc)
                k["hasil"] = (r["status"], r)
            k["mula"], k["soalan"] = time.monotonic(), ""
        threading.Thread(target=jalan, daemon=True).start()
        return 202, {"pending": True}

    def _buang_kerja_lama(self):
        for rid in [r for r, k in self.kerja.items() if k["hasil"] is not None and time.monotonic() - k["mula"] > SIMPAN_JAWAPAN_SAAT]:
            del self.kerja[rid]

    def jawapan(self, req):
        """Keadaan jawapan yang sedang disiapkan di belakang. Jawapan yang siap dipulangkan sekali, kemudian dibuang daripada ingatan."""
        uid, rid = req["uid"], req["rid"]
        access.get_room(self.db, uid, rid)
        with self.kunci_kerja:
            self._buang_kerja_lama()
            k = self.kerja.get(rid)
            if k is None or k["uid"] != uid:
                raise ApiError(404, MSG_TIADA_JAWAPAN)
            if k["hasil"] is None:
                kini, siap = kuasa.kemajuan(rid)
                return 200, {"pending": True, "step": kini, "done": siap, "seconds": int(time.monotonic() - k["mula"])}
            return self.kerja.pop(rid)["hasil"]

    def _boleh_kuasa(self, uid):
        """Kuasa Penuh hanya bagi akaun ujian Faz (emel yang ditetapkan pada hos), dan hanya bila Claude disambung."""
        return bool(self.kuasa_emel and self.jawab and self.db.one("SELECT 1 FROM users WHERE id=? AND email=?", (uid, self.kuasa_emel)))

    def _sedia_kuasa(self, uid):
        """Haiku ialah model lalai (Faz 2026-12-26); Sonnet dan Opus dipilih pengguna dalam kotak taip."""
        if kuasa.model(self.db, uid) is None and self._boleh_kuasa(uid):
            kuasa.tetapkan(self.db, uid, kuasa.LALAI)

    def tukar_kuasa(self, req):
        nama = _text(req["body"], "model")
        if not self._boleh_kuasa(req["uid"]):
            raise ApiError(403, MSG_KUASA)
        if nama not in kuasa.MODEL:
            raise ApiError(400, MSG_MODEL)
        kuasa.tetapkan(self.db, req["uid"], nama)
        return 200, {"power": nama}

    def _jawab(self, uid, rid, text, now, foto=None, ganti=None):
        try:
            lama = messages.terakhir(self.db, uid, rid, 2) if not ganti else []
        except Exception:  # untuk kiraan sahaja
            lama = []
        r = self.jawab(self.db, uid, rid, text, now, **{k: v for k, v in (("gambar", foto), ("ganti", ganti)) if v})
        try:
            pantau.catat_soalan(self.db, text, r, now)
            pantau.catat_corak(self.db, uid, text, r, now)
            pantau.catat_skill(self.db, r.get("skill"), now)
            rosak = r.get("status", 200) >= 500
            self.jabatan.lihat_jawapan(not rosak)
            for jenis, ada in (("edit", ganti), ("ulang", any(m["role"] == "user" and m["text"].strip().lower() == text.strip().lower() for m in lama)), ("gagal", rosak)):
                if ada:
                    pantau.catat_isyarat(self.db, jenis, now)
            if r.get("ok"):
                belajar.catat(self.db, uid, text, messages.get_room_context(self.db, uid, rid)["location"], now)
        except Exception:  # kiraan sahaja; jawapan tetap dihantar
            pass
        for dalaman in ("disemak", "skill"):  # kiraan dalaman, bukan untuk skrin pengguna
            r.pop(dalaman, None)
        return (200 if r.get("ok") else r.get("status", 200)), r

    # -- panel admin (pemanggil MESTI sudah menyemak token admin) ---------------
    def admin(self, method, path, body=None, query=None):
        try:
            now, b = self.clock(), body or {}
            if (method, path) == ("GET", "/api/admin/panel"):
                return 200, self._panel(now)
            if (method, path) == ("POST", "/api/admin/codes"):
                codes = jemputan.generate_batch(self.db, b.get("count"), _text(b, "label"), now)
                return 201, {"codes": codes}
            if (method, path) == ("POST", "/api/admin/codes/revoke"):
                if "code" in b:
                    if not _text(b, "code").strip():
                        return 400, {"error": "Masukkan kod yang hendak dibatalkan."}
                    cid = jemputan.find_id(self.db, _text(b, "code"))
                    n = 1 if cid is not None and jemputan.revoke(self.db, cid, now) else 0
                else:
                    n = jemputan.revoke_batch(self.db, _text(b, "label"), now)
                return 200, {"revoked": n}
            if (method, path) == ("POST", "/api/admin/switches"):
                tetapan.set_flag(self.db, b.get("name"), b.get("on"))
                return 200, {b["name"]: b["on"]}
            if (method, path) == ("GET", "/api/admin/papan"):
                return 200, dict(pantau.ringkasan(self.db, now), belajar=belajar.ringkasan(self.db), model=self.jawab is not None, uji=self.uji.ringkasan() if self.uji else None)
            if path.startswith("/api/admin/uji"):
                return self._uji(method, path, b, query or {}, now)
            if path.startswith("/api/admin/jabatan") or path.startswith("/api/admin/latih"):
                return self._bilik_jabatan(method, path, b, query or {}, now)
            if path.startswith("/api/admin/misi"):
                return self._misi(method, path, b, now)
            return 404, {"error": "tiada"}
        except uji_dalaman.UjianError as exc:
            return 400, {"error": str(exc)}
        except ApiError as exc:
            return exc.status, {"error": exc.message}
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except sulit.SulitError:
            return 503, {"error": MSG_NO_KEY}
        except Exception:
            return 500, {"error": MSG_INTERNAL}

    def _uji(self, method, path, b, query, now):
        if self.uji is None:
            raise uji_dalaman.UjianError(uji_dalaman.BELUM_SAMBUNG)
        if (method, path) == ("GET", "/api/admin/uji"):
            return 200, {"ujian": self.uji.senarai(query.get("tanda") or None), "model": self.uji.jawab is not None}
        if (method, path) == ("POST", "/api/admin/uji"):
            return 200, self.uji.tanya(_text(b, "room_id") or None, _text(b, "text"), now)
        if (method, path) == ("GET", "/api/admin/uji/set"):
            return 200, self.set.keadaan(query.get("set") or "20")
        if (method, path) == ("POST", "/api/admin/uji/set"):
            if b.get("henti") is True:
                self.set.berhenti()
            else:
                self.set.mula(_text(b, "set") or "20")
            return 200, self.set.keadaan(_text(b, "set") or "20")
        if (method, path) == ("POST", "/api/admin/uji/tanda"):
            self.uji.tandakan(_text(b, "id"), b.get("tanda"), _text(b, "nota"))
            return 200, {"ok": True}
        if (method, path) == ("POST", "/api/admin/uji/padam"):
            if not _text(b, "id") and b.get("semua") is not True:
                raise uji_dalaman.UjianError(uji_dalaman.PILIH)
            return 200, {"dipadam": self.uji.padam(_text(b, "id") or None)}
        return 404, {"error": "tiada"}

    def _misi(self, method, path, b, now):
        if self.misi is None:
            raise ApiError(400, uji_dalaman.BELUM_SAMBUNG)
        if (method, path) == ("GET", "/api/admin/misi"):
            return 200, self.misi.senarai(now)
        if (method, path) == ("POST", "/api/admin/misi"):
            return 200, self.misi.matlamat(_text(b, "matlamat"), now)
        if (method, path) == ("POST", "/api/admin/misi/putuskan"):
            return 200, self.misi.putuskan(_text(b, "kunci"), b.get("setuju"), now)
        if (method, path) == ("POST", "/api/admin/misi/betulkan"):
            uid = _text(b, "ujian_id")
            with self.uji.db.transaction():  # pembetulan dan tanda ujian disimpan bersama
                u = self.uji.satu(uid) if uid else None
                r = self.misi.betulkan(_text(b, "tentang"), _text(b, "teks"), u, now)
                if u:
                    self.uji.tandakan(uid, "tak_kena", u["nota"] or r["teks"])  # nota lama Faz tidak diganti
            return 200, r
        if (method, path) == ("POST", "/api/admin/misi/laporan"):
            return 200, self.misi.lapor(_text(b, "id"), _text(b, "teks"), now)
        if (method, path) == ("POST", "/api/admin/misi/nilai"):
            return 200, self.misi.nilai(_text(b, "id"), b.get("terima"), _text(b, "sebab"), b.get("pusingan"), now)
        if (method, path) == ("POST", "/api/admin/misi/batal"):
            self.misi.batal(_text(b, "id"), now)
            return 200, {"ok": True}
        if (method, path) == ("POST", "/api/admin/misi/status"):
            return 200, self.misi.tukar(_text(b, "id"), _text(b, "status"), _text(b, "nota"), now)
        return 404, {"error": "tiada"}

    def _sedia(self):
        """Cipta jadual yang mungkin tiada dalam sandaran lama."""
        pantau.sedia(self.db)
        belajar.sedia(self.db)
        with self.db.lock:
            self.db.conn.executescript(latih.SCHEMA + jabatan.SCHEMA)
        for skema in (uji_dalaman.SCHEMA, misi.SCHEMA, set_ujian.SCHEMA):
            self.uji.db.conn.executescript(skema)

    def sandaran(self):
        return sandaran.buat(self.db, self.uji.db, self.clock())

    def sebelum_pulih(self, folder, nama=None):
        return sandaran.ambil(folder, nama) if nama else sandaran.salinan(folder)

    def pulih(self, data, folder):
        with self.uji.lock:  # tiada soalan ujian sedang berjalan
            return sandaran.pulih(data, self.db, self.uji.db, folder, self.clock(), self._sedia)

    def _bilik_jabatan(self, method, path, b, query, now):
        """Bilik Jabatan dan ujian automatik (`app/jabatan.py`, `app/latih.py`)."""
        if (method, path) == ("GET", "/api/admin/jabatan"):
            self.jabatan.semak(now)
            return 200, self.jabatan.papan(now)
        if (method, path) == ("POST", "/api/admin/jabatan/putus"):
            self.jabatan.putus(_text(b, "id"), _text(b, "keputusan"), now)
            return 200, self.jabatan.papan(now)
        if (method, path) == ("GET", "/api/admin/jabatan/laporan"):
            return 200, {"teks": self.jabatan.laporan(query.get("jenis"), query.get("id"), query.get("jabatan") or "")}
        if self.latih is None:
            raise uji_dalaman.UjianError("Sembang ujian belum disambung.")
        if (method, path) == ("POST", "/api/admin/latih"):
            if b.get("henti"):
                self.latih.berhenti()
            else:
                self.latih.mula(b.get("n"), ulang=b.get("ulang") is True)
        elif (method, path) == ("POST", "/api/admin/latih/tanda"):
            self.latih.tandakan(_text(b, "run"), b.get("n"), _text(b, "tanda"))
        elif (method, path) != ("GET", "/api/admin/latih"):
            return 404, {"error": "tiada"}
        n = query.get("n") or b.get("n") if path != "/api/admin/latih/tanda" else None
        return 200, self.latih.keadaan(int(n) if str(n or "").isdigit() else None, self.jabatan.tak_membantu(now))

    def denyut(self):
        self.jabatan.denyut()

    def kemas(self, folder):
        """Penjaga berkala: buang yang melebihi tempoh simpan (notis privasi)."""
        self.limiter.buang_lama()
        auth.purge_expired(self.db, self.clock())
        if folder:
            sandaran.salinan(folder)

    def tutup(self):
        if self.uji:
            self.uji.lock.acquire(timeout=5)  # beri peluang soalan ujian yang sedang berjalan mencatat kosnya
        for db in ([self.uji.db] if self.uji else []) + [self.db]:
            with db.lock:
                db.conn.close()

    def _panel(self, now):
        def count(where):
            return self.db.one("SELECT COUNT(*) AS n FROM users " + where)["n"]
        today = (now + quota.MY_OFFSET).date().isoformat()
        day = self.db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date=?", (today,))["c"]
        month = cost.month_cost_micro(self.db, now)
        budget = int(limits.CLAUDE_MONTHLY_BUDGET_USD)
        return {
            "users": {"total": count(""), "verified": count("WHERE verified_at IS NOT NULL"), "cap": limits.BETA_USER_CAP},
            "cost": {"today_usd": _rm_usd(day), "month_usd": _rm_usd(month), "budget_usd": budget,
                     "budget_percent": int(month * 100 / (budget * limits.MICRO)), "as_of": iso(now)},
            "switches": {name: tetapan.get_flag(self.db, name) for name in tetapan.FLAGS},
            "emel": self.outbox.status() if hasattr(self.outbox, "status") else None,
            "claude": self.claude.status() if self.claude else None,
            "codes": jemputan.list_batch_status(self.db),
        }
