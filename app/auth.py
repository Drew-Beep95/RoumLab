"""Pengesahan dan sesi (dokumen 8 bahagian 5.2): pautan sekali guna 24 jam, sesi 30 hari, had cubaan.
Emel dihantar melalui `outbox` yang diberi pemanggil (`Outbox` untuk ujian). Pendaftaran dan log masuk dengan emel dan kata laluan (keputusan Faz 2026-10-22) dibina 2026-12-21: kata laluan disimpan sebagai hash scrypt sahaja. Pautan emel ada tiga tujuan (`purpose`): `login` (pautan log masuk lama), `verify` (pengesahan emel) dan `reset` (set semula kata laluan); token satu tujuan tidak boleh dipakai bagi tujuan lain. Token mentah tidak disimpan, hanya hash SHA-256.
Pemanggil (lapisan web, belum dibina) mesti memberi jawapan yang sama kepada pengguna bagi daftar, minta pautan dan minta set semula, tanpa mengira sama ada emel itu berdaftar, dan menghantar emel selepas jawapan dihantar supaya masa jawapan tidak membezakan (OWASP Forgot Password dan Authentication Cheat Sheet).
Pengesahan dua faktor TOTP dibina 2026-12-21 (pilihan, bukan wajib): `login` pulang (status, user_id) dan meminta kod bila 2FA aktif; `login_with_password` hanya pulang user_id bila log masuk lengkap, jadi tidak boleh memintas 2FA. Jika kunci `TOTP_KEY` tiada atau salah, `TotpError` dilempar (ralat operator, bukan salah pengguna): lapisan web mesti memaparkan mesej manusiawi dan log masuk gagal tertutup.
IP tidak disimpan dalam pangkalan: had cubaan dikira dalam ingatan sahaja dan kunci dicincang."""
import hashlib, re, secrets, threading, time, uuid, datetime as dt
from .db import iso
from . import totp, limits, profil, sensitif, tetapan

# Nilai konfigurasi (dokumen 8 bahagian 6). Pembolehubah modul supaya boleh dilaras tanpa ubah logik.
VERIFICATION_LINK_EXPIRY_HOURS = 24  # verification_link_expiry
LOGIN_SESSION_EXPIRY_DAYS = 30  # login_session_expiry
LOGIN_ATTEMPTS_PER_EMAIL = 5  # andaian permulaan, belum disahkan Faz: dokumen 8 tidak beri angka
LOGIN_ATTEMPTS_PER_IP = 20  # andaian permulaan, belum disahkan Faz
LOGIN_ATTEMPT_WINDOW_SECONDS = 3600  # andaian permulaan, belum disahkan Faz
PASSWORD_MIN_LENGTH = 15  # Faz setuju 2026-12-21; NIST SP 800-63B-4: 15 jika kata laluan satu-satunya faktor, 8 jika ada MFA
PASSWORD_MAX_LENGTH = 128  # had panjang supaya hash tidak jadi jalan serangan kos (NIST: sekurang-kurangnya 64 dibenarkan)
REGISTRATIONS_PER_IP_PER_DAY = 3  # dokumen 8 bahagian 2.3 (nilai permulaan)
REGISTRATION_WINDOW_SECONDS = 86400
LINK_REQUESTS_PER_EMAIL = 3  # andaian permulaan, belum disahkan Faz: daftar, hantar semula pautan dan set semula (sejam)
LINK_REQUESTS_PER_IP = 20  # andaian permulaan, belum disahkan Faz (sejam)
PURPOSE_LOGIN, PURPOSE_VERIFY, PURPOSE_RESET = "login", "verify", "reset"
DISPLAY_NAME_MAX = 40  # andaian permulaan, belum disahkan Faz
BUSINESS_NAME_MAX = 80  # andaian permulaan, belum disahkan Faz
SUPPORT_ID_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # 32 aksara tanpa 0, O, 1, I (dokumen 8 bahagian 3.1)
SUPPORT_ID_LENGTH = 8
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 17, 8, 1  # minimum OWASP Password Storage Cheat Sheet (128 MiB setiap hash); dinaikkan 2026-12-21 daripada 2 ** 14
SCRYPT_SERENTAK = threading.BoundedSemaphore(3)  # setiap hash memerlukan 128 MiB; had ini menjaga ingatan hos kecil (ANDAIAN: 1 GB)
SCRYPT_MAXMEM = 256 * 1024 * 1024  # had memori hashlib.scrypt; lalai Python terlalu kecil untuk N = 2 ** 17
TOTP_ATTEMPTS_PER_USER = 5  # andaian permulaan, belum disahkan Faz: cubaan kod 2FA bagi setiap akaun dalam tetingkap had log masuk (sejam)
LOGIN_OK, LOGIN_NEEDS_CODE, LOGIN_FAILED = "ok", "perlu_kod", "gagal"

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


class AuthError(Exception):
    pass


class RegistrationFull(AuthError):
    """Had akaun beta tercapai. Mesej manusiawi untuk pengguna; sama bagi emel baharu dan emel sedia ada supaya emel berdaftar tidak terdedah."""
    MESSAGE = "Pendaftaran beta sudah penuh buat masa ini. Sila cuba lagi kemudian."

    def __init__(self):
        super().__init__(self.MESSAGE)


class InviteInvalid(AuthError):
    """Kod jemputan tidak boleh dipakai. Mesej SAMA bagi kod yang tidak wujud, salah bentuk, sudah dipakai dan dibatalkan (tiada pendedahan keadaan kod)."""
    MESSAGE = "Kod jemputan tidak sah. Semak kod anda dan cuba lagi."

    def __init__(self):
        super().__init__(self.MESSAGE)


def normalise_email(raw):
    e = str(raw or "").strip().lower()
    if len(e) > 254 or not EMAIL_RE.match(e):
        raise AuthError("emel tidak sah")
    return e


def hash_token(raw):
    return hashlib.sha256(str(raw).encode()).hexdigest()


def new_token():
    return secrets.token_urlsafe(32)


class Outbox:
    """Pengganti penghantar emel untuk langkah 1: simpan dalam ingatan, dan tulis ke fail jika `path` diberi (ujian)."""

    def __init__(self, path=None):
        self.path = path
        self.messages = []

    def send(self, to, subject, body):
        self.messages.append({"to": to, "subject": subject, "body": body})
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write("TO: %s\nSUBJECT: %s\n%s\n\n" % (to, subject, body))


class RateLimiter:
    """Had cubaan dalam ingatan (tiada IP dalam pangkalan). Kunci dicincang. Tetingkap gelongsor."""

    def __init__(self, window=None, clock=time.time):
        self.window = window or LOGIN_ATTEMPT_WINDOW_SECONDS
        self.clock = clock
        self.hits = {}
        self.lock = threading.Lock()

    def count(self, kind, value, window=None):
        """Bilangan kejadian dalam tetingkap tanpa merekod yang baharu (untuk semak sekat sebelum kejadian dikira)."""
        key = hashlib.sha256(("%s|%s" % (kind, value)).encode()).hexdigest()
        now = self.clock()
        w = window or self.window
        with self.lock:
            return len([t for t in self.hits.get(key, []) if now - t < w])

    def allow(self, kind, value, limit, window=None):
        key = hashlib.sha256(("%s|%s" % (kind, value)).encode()).hexdigest()
        now = self.clock()
        w = window or self.window
        with self.lock:
            recent = [t for t in self.hits.get(key, []) if now - t < w]
            if len(recent) >= limit:
                self.hits[key] = recent
                return False
            recent.append(now)
            self.hits[key] = recent
            return True

    def buang_lama(self):
        """Buang rekod lebih 23 jam. Dipanggil setiap jam oleh pelayan, jadi tiada yang disimpan melebihi 24 jam (notis privasi)."""
        now = self.clock()
        with self.lock:
            self.hits = {k: baki for k, v in self.hits.items() if (baki := [t for t in v if now - t < 82800])}


def new_support_id(db):
    """ID sokongan rawak 8 aksara, unik (simpan tanpa sengkang, huruf besar). Hanya untuk cari akaun; tidak memberi akses."""
    while True:
        sid = "".join(secrets.choice(SUPPORT_ID_ALPHABET) for _ in range(SUPPORT_ID_LENGTH))
        if not db.one("SELECT 1 FROM users WHERE support_id=?", (sid,)):
            return sid


def format_support_id(sid):
    return "%s-%s" % (sid[:4], sid[4:])


def find_by_support_id(db, raw):
    """Cari akaun melalui ID sokongan; sengkang, ruang dan huruf kecil diabaikan. Pulang user_id atau None."""
    sid = re.sub(r"[\s\-]", "", str(raw or "")).upper()
    row = db.one("SELECT id FROM users WHERE support_id=?", (sid,)) if sid else None
    return row["id"] if row else None


def hash_password(password):
    """Hash scrypt dengan garam rawak. Kata laluan mentah tidak pernah disimpan."""
    salt = secrets.token_bytes(16)
    with SCRYPT_SERENTAK:
        h = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=SCRYPT_MAXMEM, dklen=32)
    return "scrypt$%d$%d$%d$%s$%s" % (SCRYPT_N, SCRYPT_R, SCRYPT_P, salt.hex(), h.hex())


def verify_password(password, stored):
    try:
        kind, n, r, p, salt, h = str(stored).split("$")
        if kind != "scrypt":
            return False
        with SCRYPT_SERENTAK:
            calc = hashlib.scrypt(str(password).encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), maxmem=SCRYPT_MAXMEM, dklen=32)
        return secrets.compare_digest(calc.hex(), h)
    except (ValueError, TypeError):
        return False


DUMMY_HASH = hash_password("tiada-pengguna")  # untuk semakan palsu bila emel tiada (masa jawapan seragam)


def _clean_name(raw, maxlen, label, required):
    s = re.sub(r"\s+", " ", str(raw or "")).strip()
    if any(ord(c) < 32 for c in s):
        raise AuthError("%s tidak sah" % label)
    if required and not s:
        raise AuthError("%s wajib diisi" % label)
    if len(s) > maxlen:
        raise AuthError("%s terlalu panjang" % label)
    if sensitif.kesan(s):
        raise AuthError("Jangan masukkan nombor IC, telefon, akaun bank atau kad, emel, atau nombor rumah.")
    return s or None


def _check_password(password):
    pw = str(password or "")
    if not PASSWORD_MIN_LENGTH <= len(pw) <= PASSWORD_MAX_LENGTH:
        raise AuthError("kata laluan mesti %d hingga %d aksara" % (PASSWORD_MIN_LENGTH, PASSWORD_MAX_LENGTH))
    return pw


def _link_allowed(limiter, email, ip):
    return limiter.allow("pautan-emel", email, LINK_REQUESTS_PER_EMAIL) and limiter.allow("pautan-ip", ip, LINK_REQUESTS_PER_IP)


def _issue_token(db, email, purpose, now):
    """Cipta token baharu dan batalkan token lain yang masih tertunggak bagi emel dan tujuan yang sama (used_at juga menandakan
    token dibatalkan). Pulang token mentah."""
    raw = new_token()
    expires = now + dt.timedelta(hours=VERIFICATION_LINK_EXPIRY_HOURS)
    with db.transaction():
        db.execute("UPDATE login_tokens SET used_at=? WHERE email=? AND used_at IS NULL AND COALESCE(purpose, ?)=?",
                   (iso(now), email, PURPOSE_LOGIN, purpose))
        db.execute("INSERT INTO login_tokens (email, token_hash, expires_at, purpose) VALUES (?,?,?,?)", (email, hash_token(raw), iso(expires), purpose))
    return raw


def _take_token(db, raw, purpose, now):
    """Tebus token sekali guna bagi satu tujuan. Pulang emel, atau None jika tidak sah, tamat, dibatalkan, sudah dipakai atau tujuan lain."""
    h = hash_token(raw)
    with db.lock:
        row = db.one("SELECT id, email, expires_at, used_at, purpose FROM login_tokens WHERE token_hash=?", (h,))
        if not row or (row["purpose"] or PURPOSE_LOGIN) != purpose or row["used_at"] is not None or row["expires_at"] <= iso(now):
            return None
        cur = db.execute("UPDATE login_tokens SET used_at=? WHERE id=? AND used_at IS NULL", (iso(now), row["id"]))
        return row["email"] if cur.rowcount == 1 else None


def _dua(bm, en, pautan=""):
    """Isi emel dalam dua bahasa (Faz 2026-12-24): bahasa pengguna tidak disimpan, jadi kedua-duanya dihantar."""
    return "\n\n".join(x for x in (bm, en, pautan) if x)


def _send_verification(db, email, now, outbox):
    raw = _issue_token(db, email, PURPOSE_VERIFY, now)
    outbox.send(email, "Sahkan emel anda / Verify your email", _dua("Gunakan pautan ini dalam %d jam, sekali sahaja." % VERIFICATION_LINK_EXPIRY_HOURS, "Use this link within %d hours, once only." % VERIFICATION_LINK_EXPIRY_HOURS, "/sahkan?t=" + raw))


def _beta_full(db):
    """Benar jika bilangan akaun yang sudah mengesahkan emel sudah mencapai had beta (Faz 2026-12-23)."""
    cap = limits.BETA_USER_CAP
    return cap is not None and db.one("SELECT COUNT(*) AS n FROM users WHERE verified_at IS NOT NULL AND deactivated_at IS NULL")["n"] >= cap


def register_user(db, email, password, display_name, invite_code, now, outbox, limiter, ip="", consents=(), hanya=None):
    """Daftar akaun ringkas (Faz setuju 2026-12-23): emel, kata laluan (hash) dan nama pengguna (wajib). Satu jenis akaun untuk semua pengguna;
    butiran bisnes pilihan, diisi kemudian dalam Titik mula saya (`profil.simpan_butiran`). Pulang user_id, atau None jika emel sudah berdaftar. Pemanggil mesti memberi
    jawapan yang sama ("semak emel anda") dalam kedua-dua kes: emel baharu dihantar pautan pengesahan, emel sedia ada dihantar pemberitahuan.
    Kod jemputan hanya diperlukan bila suis `invite_code_required` dihidupkan (lalai mati); bila mati, `invite_code` diabaikan dan tidak ditebus.
    Had beta (`limits.BETA_USER_CAP`) dikira daripada akaun yang sudah mengesahkan emel; bila penuh, `RegistrationFull` bagi semua emel (baharu atau
    sedia ada) supaya emel berdaftar tidak terdedah. Had yang sama disemak semula semasa pengesahan emel.
    Urutan semakan: input, had beta, kod jemputan, had pendaftaran (IP dan emel; selepas kod supaya kod salah tidak menghabiskan had pendaftaran), kemudian hash dan emel.
    Kod jemputan yang tidak sah memberi `InviteInvalid` dengan mesej sama bagi semua sebab; cubaan kod salah dihadkan bagi setiap IP.
    `ip` mesti IP pelanggan sebenar (bukan IP proksi); `ip` kosong berkongsi satu baldi. Tanpa `MESSAGES_KEY`, semakan kod gagal tertutup (`SulitError`).
    `consents` ialah nama persetujuan yang diberi; ia direkodkan dalam transaksi yang sama dengan akaun.
    Kod ditebus (`jemputan.redeem`) dalam transaksi itu juga: jika pendaftaran gagal, kod tidak hangus. Hash dikira dahulu supaya masa seragam.
    `hanya` mengunci pendaftaran kepada satu emel (deploy ujian): emel lain melalui semua semakan yang sama dan mendapat jawapan yang sama, tetapi tiada akaun atau emel dibuat.
    Tiada IC, telefon, nama penuh atau nombor SSM dikumpul semasa daftar (peraturan 5)."""
    from . import jemputan
    e = normalise_email(email)
    pw = _check_password(password)
    name = _clean_name(display_name, DISPLAY_NAME_MAX, "nama pengguna", True)
    if _beta_full(db):
        raise RegistrationFull()  # sebelum kod, hash dan semak emel: jawapan sama untuk semua
    need_code = tetapan.get_flag(db, tetapan.INVITE_REQUIRED)
    if need_code:
        window = limits.INVITE_ATTEMPT_WINDOW_SECONDS
        if limiter.count("kod-jemputan-ip", ip, window) >= limits.INVITE_WRONG_ATTEMPTS_PER_IP:
            raise AuthError("terlalu banyak cubaan, cuba lagi nanti")
        if not jemputan.is_redeemable(db, invite_code):
            limiter.allow("kod-jemputan-ip", ip, limits.INVITE_WRONG_ATTEMPTS_PER_IP, window)  # rekod satu cubaan salah
            raise InviteInvalid()
    if not limiter.allow("daftar-ip", ip, REGISTRATIONS_PER_IP_PER_DAY, REGISTRATION_WINDOW_SECONDS) or not limiter.allow("daftar-emel", e, LINK_REQUESTS_PER_EMAIL):
        raise AuthError("terlalu banyak cubaan, cuba lagi nanti")
    pw_hash = hash_password(pw)
    if hanya and e != hanya:
        return None
    uid = None
    with db.transaction():
        if not db.one("SELECT 1 FROM users WHERE email=?", (e,)):
            uid = uuid.uuid4().hex
            db.execute("INSERT INTO users (id, email, created_at, support_id, password_hash, display_name) VALUES (?,?,?,?,?,?)",
                       (uid, e, iso(now), new_support_id(db), pw_hash, name))
            for kind in consents:
                db.execute("INSERT INTO consents (user_id, kind, notice_version, given_at) VALUES (?,?,?,?)",
                           (uid, kind, limits.PRIVACY_NOTICE_VERSION, iso(now)))
            if need_code and not jemputan.redeem(db, invite_code, uid, now):  # kod dipakai orang lain antara semakan dan tebusan: batal semua
                raise InviteInvalid()
    if uid is None:
        outbox.send(e, "Anda sudah ada akaun / You already have an account", _dua("Emel ini sudah berdaftar. Jika anda terlupa kata laluan, minta set semula di halaman log masuk. Jika bukan anda yang mendaftar, abaikan emel ini.",
                                                                                 "This email is already registered. If you forgot your password, request a reset on the login page. If you did not sign up, ignore this email."))
        return None
    _send_verification(db, e, now, outbox)
    return uid


def request_verification(db, email, now, outbox, limiter, ip=""):
    """Hantar semula pautan pengesahan emel. Pulang True hanya jika emel dihantar (akaun wujud, belum disahkan, tidak dinyahaktif).
    Pemanggil memberi jawapan yang sama tanpa mengira hasil."""
    e = normalise_email(email)
    if not _link_allowed(limiter, e, ip):
        return False
    row = db.one("SELECT verified_at, deactivated_at FROM users WHERE email=?", (e,))
    if not row or row["verified_at"] is not None or row["deactivated_at"] is not None:
        return False
    _send_verification(db, e, now, outbox)
    return True


def verify_email(db, raw, now):
    """Tebus pautan pengesahan: tetapkan verified_at. Pulang user_id atau None. Tidak memulakan sesi (pengguna log masuk dengan kata laluan).
    Jika had beta sudah penuh, `RegistrationFull` dan pautan tidak dihabiskan (transaksi digulung balik)."""
    with db.transaction():
        e = _take_token(db, raw, PURPOSE_VERIFY, now)
        user = db.one("SELECT id, verified_at FROM users WHERE email=? AND deactivated_at IS NULL", (e,)) if e else None
        if not user:
            return None
        if user["verified_at"] is None:
            if _beta_full(db):
                raise RegistrationFull()
            db.execute("UPDATE users SET verified_at=? WHERE id=?", (iso(now), user["id"]))
        return user["id"]


def request_password_reset(db, email, now, outbox, limiter, ip=""):
    """Hantar pautan set semula kata laluan jika akaun wujud dan tidak dinyahaktif (pautan baharu membatalkan pautan set semula lama).
    Pulang True hanya jika emel dihantar; pemanggil memberi jawapan yang sama tanpa mengira hasil. Bagi emel tiada, token palsu dijana
    supaya kerja serupa; ketakbezaan masa penuh memerlukan pemanggil menghantar emel selepas jawapan (lihat docstring modul)."""
    e = normalise_email(email)
    if not _link_allowed(limiter, e, ip):
        return False
    user = db.one("SELECT 1 FROM users WHERE email=? AND deactivated_at IS NULL", (e,))
    if not user:
        hash_token(new_token())
        return False
    raw = _issue_token(db, e, PURPOSE_RESET, now)
    outbox.send(e, "Set semula kata laluan / Reset your password", _dua("Gunakan pautan ini dalam %d jam, sekali sahaja." % VERIFICATION_LINK_EXPIRY_HOURS, "Use this link within %d hours, once only." % VERIFICATION_LINK_EXPIRY_HOURS, "/set-semula?t=" + raw))
    return True


def reset_password(db, raw, new_password, now, outbox):
    """Tukar kata laluan dengan pautan set semula. Kata laluan baharu disemak dahulu (ralat tidak menghabiskan pautan) dan di-hash
    sebelum token disemak (masa seragam). Berjaya: simpan hash baharu, sahkan emel (pautan membuktikan pemilik emel), tamatkan semua
    sesi, batalkan semua pautan tertunggak bagi emel itu dan hantar pemberitahuan kepada pemilik. Pulang user_id atau None."""
    pw = _check_password(new_password)
    pw_hash = hash_password(pw)
    with db.transaction():
        e = _take_token(db, raw, PURPOSE_RESET, now)
        user = db.one("SELECT id, verified_at FROM users WHERE email=? AND deactivated_at IS NULL", (e,)) if e else None
        if not user:
            return None
        verify = user["verified_at"] is None and not _beta_full(db)  # set semula tidak boleh memintas had beta
        db.execute("UPDATE users SET password_hash=?, verified_at=COALESCE(verified_at, ?) WHERE id=?",
                   (pw_hash, iso(now) if verify else None, user["id"]))
        db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        db.execute("UPDATE login_tokens SET used_at=? WHERE email=? AND used_at IS NULL", (iso(now), e))
    outbox.send(e, "Kata laluan anda telah ditukar / Your password was changed", _dua("Kata laluan akaun anda baru sahaja ditukar. Jika bukan anda yang menukarnya, minta set semula kata laluan dan hubungi kami.",
                                                                                          "Your account password was just changed. If you did not change it, request a password reset and contact us."))
    return user["id"]


def _second_factor_ok(db, user_id, code, now, limiter=None, key=None, allow_recovery=True):
    """Semak kod TOTP (6 digit) atau satu kod pemulihan. Kod TOTP hanya diterima jika langkahnya lebih besar daripada langkah
    terakhir yang diterima (dikemas kini secara atom, jadi kod yang sama tidak boleh dipakai dua kali walaupun serentak).
    Kod pemulihan ditanda dipakai secara atom. `limiter` diberi bila pemanggil belum mengira cubaan sendiri."""
    if limiter is not None and not limiter.allow("kod", user_id, TOTP_ATTEMPTS_PER_USER):
        return False
    row = db.one("SELECT totp_secret_enc, totp_last_step FROM users WHERE id=?", (user_id,))
    if not row or not row["totp_secret_enc"]:
        return False
    c = re.sub(r"\s", "", str(code or ""))
    if re.fullmatch(r"\d{%d}" % totp.TOTP_DIGITS, c):
        secret = totp.decrypt_secret(row["totp_secret_enc"], key)
        step = totp.match_step(secret, c, now, row["totp_last_step"])
        if step is None:
            return False
        return db.execute("UPDATE users SET totp_last_step=? WHERE id=? AND (totp_last_step IS NULL OR totp_last_step<?)",
                          (step, user_id, step)).rowcount == 1
    if not allow_recovery:
        return False
    rc = totp.normalise_recovery_code(code)
    if not rc:
        return False
    return db.execute("UPDATE recovery_codes SET used_at=? WHERE user_id=? AND code_hash=? AND used_at IS NULL",
                      (iso(now), user_id, totp.hash_recovery_code(rc))).rowcount == 1


def login(db, email, password, now, limiter, ip="", code=None, key=None):
    """Log masuk dengan emel dan kata laluan, dan kod 2FA bila akaun mengaktifkannya. Pulang (status, user_id):
    `ok` dengan user_id; `perlu_kod` bila kata laluan betul tetapi akaun ada 2FA dan kod belum diberi (pemanggil meminta kod, kemudian memanggil semula);
    `gagal` bagi semua sebab lain (emel tiada, kata laluan salah, emel belum disahkan, akaun dinyahaktif, had cubaan, kod salah; sebab tidak dibezakan,
    dokumen 8 bahagian 2.2). Semakan hash dibuat juga bila emel tiada supaya masa jawapan seragam."""
    try:
        e = normalise_email(email)
    except AuthError:
        return LOGIN_FAILED, None
    if not limiter.allow("emel", e, LOGIN_ATTEMPTS_PER_EMAIL) or not limiter.allow("ip", ip, LOGIN_ATTEMPTS_PER_IP):
        return LOGIN_FAILED, None
    row = db.one("SELECT id, password_hash, deactivated_at, verified_at, totp_enabled_at FROM users WHERE email=?", (e,))
    ok = verify_password(password, row["password_hash"] if row and row["password_hash"] else DUMMY_HASH)
    if not row or not row["password_hash"] or not ok or row["deactivated_at"] is not None or row["verified_at"] is None:
        return LOGIN_FAILED, None
    if row["totp_enabled_at"]:
        if not code:
            return LOGIN_NEEDS_CODE, None
        if not _second_factor_ok(db, row["id"], code, now, limiter, key):
            return LOGIN_FAILED, None
    db.execute("UPDATE users SET last_active_at=? WHERE id=?", (iso(now), row["id"]))
    return LOGIN_OK, row["id"]


def login_with_password(db, email, password, now, limiter, ip="", code=None, key=None):
    """Pulang user_id hanya bila log masuk lengkap (termasuk kod 2FA jika akaun mengaktifkannya), jika tidak None."""
    status, uid = login(db, email, password, now, limiter, ip, code, key)
    return uid if status == LOGIN_OK else None


def totp_enabled(db, user_id):
    row = db.one("SELECT totp_enabled_at FROM users WHERE id=?", (user_id,))
    return bool(row and row["totp_enabled_at"])


def recovery_codes_left(db, user_id):
    return db.one("SELECT COUNT(*) c FROM recovery_codes WHERE user_id=? AND used_at IS NULL", (user_id,))["c"]


def _store_recovery_codes(db, user_id):
    codes = totp.new_recovery_codes()
    db.execute("DELETE FROM recovery_codes WHERE user_id=?", (user_id,))
    for c in codes:
        db.execute("INSERT INTO recovery_codes (user_id, code_hash) VALUES (?,?)", (user_id, totp.hash_recovery_code(c)))
    return [totp.format_recovery_code(c) for c in codes]


def begin_totp_setup(db, user_id, key=None):
    """Mula hidupkan 2FA: jana rahsia, simpan disulitkan (belum aktif) dan pulang (rahsia base32, URI otpauth) untuk kod QR.
    Memanggil semula sebelum disahkan menggantikan rahsia yang menunggu."""
    row = db.one("SELECT email, totp_enabled_at, deactivated_at FROM users WHERE id=?", (user_id,))
    if not row or row["deactivated_at"] is not None:
        raise AuthError("akaun tidak sah")
    if row["totp_enabled_at"]:
        raise AuthError("2FA sudah aktif")
    secret = totp.generate_secret()
    db.execute("UPDATE users SET totp_secret_enc=?, totp_last_step=NULL WHERE id=?", (totp.encrypt_secret(secret, key), user_id))
    return secret, totp.otpauth_uri(secret, row["email"])


def confirm_totp_setup(db, user_id, code, now, limiter, key=None):
    """Sahkan satu kod daripada aplikasi pengesah, aktifkan 2FA dan pulang 10 kod pemulihan (dipaparkan sekali sahaja; hanya hash disimpan)."""
    row = db.one("SELECT totp_secret_enc, totp_enabled_at FROM users WHERE id=?", (user_id,))
    if not row or row["totp_enabled_at"] or not row["totp_secret_enc"]:
        raise AuthError("tiada persediaan 2FA yang menunggu")
    if not limiter.allow("kod", user_id, TOTP_ATTEMPTS_PER_USER):
        raise AuthError("terlalu banyak cubaan, cuba lagi nanti")
    step = totp.match_step(totp.decrypt_secret(row["totp_secret_enc"], key), code, now, None)
    if step is None:
        raise AuthError("kod tidak betul")
    with db.transaction():
        if db.execute("UPDATE users SET totp_enabled_at=?, totp_last_step=? WHERE id=? AND totp_enabled_at IS NULL",
                      (iso(now), step, user_id)).rowcount != 1:
            raise AuthError("tiada persediaan 2FA yang menunggu")
        return _store_recovery_codes(db, user_id)


def _check_sensitive(db, user_id, password, code, now, limiter, key, allow_recovery):
    """Pintu bagi tindakan sensitif 2FA: satu had cubaan, kemudian kata laluan dan kod. Mesej ralat sama bagi kedua-duanya."""
    row = db.one("SELECT password_hash, totp_enabled_at FROM users WHERE id=?", (user_id,))
    if not row or not row["totp_enabled_at"]:
        raise AuthError("2FA tidak aktif")
    if not limiter.allow("kod", user_id, TOTP_ATTEMPTS_PER_USER):
        raise AuthError("terlalu banyak cubaan, cuba lagi nanti")
    if not verify_password(password, row["password_hash"] or DUMMY_HASH) or not _second_factor_ok(db, user_id, code, now, None, key, allow_recovery):
        raise AuthError("kata laluan atau kod tidak betul")


def disable_totp(db, user_id, password, code, now, limiter, outbox, key=None):
    """Matikan 2FA: perlu kata laluan dan satu kod (TOTP atau pemulihan). Rahsia dan kod pemulihan dipadam dan pemilik diberitahu melalui emel."""
    _check_sensitive(db, user_id, password, code, now, limiter, key, True)
    email = db.one("SELECT email FROM users WHERE id=?", (user_id,))["email"]
    with db.transaction():
        db.execute("UPDATE users SET totp_secret_enc=NULL, totp_enabled_at=NULL, totp_last_step=NULL WHERE id=?", (user_id,))
        db.execute("DELETE FROM recovery_codes WHERE user_id=?", (user_id,))
    outbox.send(email, "2FA dimatikan / 2FA turned off", _dua("Pengesahan dua faktor akaun anda telah dimatikan. Jika bukan anda yang melakukannya, set semula kata laluan dan hubungi kami.",
                                                                 "Two-factor authentication on your account was turned off. If this was not you, reset your password and contact us."))


def regenerate_recovery_codes(db, user_id, password, code, now, limiter, key=None):
    """Jana 10 kod pemulihan baharu (yang lama terbatal). Perlu kata laluan dan kod TOTP semasa (bukan kod pemulihan)."""
    _check_sensitive(db, user_id, password, code, now, limiter, key, False)
    with db.transaction():
        return _store_recovery_codes(db, user_id)


def deactivate_user(db, user_id, now):
    """Nyahaktif akaun (dalaman, belum didedahkan kepada pengguna; keputusan Faz 2026-12-21): catat tarikh dan tamatkan semua sesi."""
    with db.transaction():
        db.execute("UPDATE users SET deactivated_at=COALESCE(deactivated_at, ?) WHERE id=?", (iso(now), user_id))
        db.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))


def delete_account(db, user_id, password, code, now, limiter, key=None):
    """Padam akaun dan semua data milik pengguna (dokumen 2 bahagian 4.9). Perlu kata laluan, dan kod 2FA atau kod pemulihan jika 2FA aktif.
    Ruangan, mesej, sesi, profil, ringkasan, persetujuan dan kod pemulihan dipadam melalui ON DELETE CASCADE; token emel dipadam mengikut emel."""
    row = db.one("SELECT email, password_hash, totp_enabled_at FROM users WHERE id=?", (user_id,))
    if not row:
        raise AuthError("akaun tidak sah")
    if not limiter.allow("padam", user_id, LOGIN_ATTEMPTS_PER_EMAIL):
        raise AuthError("terlalu banyak cubaan, cuba lagi nanti")
    ok = verify_password(password, row["password_hash"] or DUMMY_HASH)
    if ok and row["totp_enabled_at"]:
        ok = _second_factor_ok(db, user_id, code, now, limiter, key)
    if not ok:
        raise AuthError("kata laluan atau kod tidak betul")
    with db.transaction():
        db.execute("DELETE FROM login_tokens WHERE email=?", (row["email"],))
        db.execute("DELETE FROM users WHERE id=?", (user_id,))


def add_user(db, email, now):
    """Tambah pengguna dalaman (emel sahaja, untuk ujian dan kegunaan dalaman).
    Pulang id; jika emel sudah ada, pulang id sedia ada (satu akaun satu emel)."""
    e = normalise_email(email)
    row = db.one("SELECT id FROM users WHERE email=?", (e,))
    if row:
        return row["id"]
    uid = uuid.uuid4().hex
    db.execute("INSERT INTO users (id, email, created_at, support_id) VALUES (?,?,?,?)", (uid, e, iso(now), new_support_id(db)))
    return uid


def issue_login_token(db, email, now, outbox, limiter, ip=""):
    """Hantar pautan ajaib jika emel itu pengguna sedia ada. Pulang True hanya jika emel dihantar.
    Pemanggil mesti memberi jawapan yang sama kepada pengguna tanpa mengira hasil (elak menyingkap emel yang berdaftar)."""
    e = normalise_email(email)
    if not limiter.allow("emel", e, LOGIN_ATTEMPTS_PER_EMAIL) or not limiter.allow("ip", ip, LOGIN_ATTEMPTS_PER_IP):
        return False
    if not db.one("SELECT 1 FROM users WHERE email=?", (e,)):
        return False
    raw = _issue_token(db, e, PURPOSE_LOGIN, now)
    outbox.send(e, "Pautan log masuk", "Gunakan pautan ini dalam %d jam, sekali sahaja: /masuk?t=%s" % (VERIFICATION_LINK_EXPIRY_HOURS, raw))
    return True


def redeem_login_token(db, raw, now):
    """Tebus token sekali guna. Pulang user_id, atau None jika tidak sah, tamat atau sudah dipakai."""
    with db.lock:
        e = _take_token(db, raw, PURPOSE_LOGIN, now)
        user = db.one("SELECT id FROM users WHERE email=? AND deactivated_at IS NULL", (e,)) if e else None
        if not user:
            return None
        db.execute("UPDATE users SET verified_at=COALESCE(verified_at, ?), last_active_at=? WHERE id=?", (iso(now), iso(now), user["id"]))
        return user["id"]


def create_session(db, user_id, now):
    """Cipta sesi 30 hari. Pulang token mentah (untuk kuki); pangkalan hanya simpan hash."""
    raw = new_token()
    expires = now + dt.timedelta(days=LOGIN_SESSION_EXPIRY_DAYS)
    db.execute("INSERT INTO sessions (id, user_id, expires_at) VALUES (?,?,?)", (hash_token(raw), user_id, iso(expires)))
    return raw


def validate_session(db, raw, now):
    """Pulang user_id jika sesi sah dan belum tamat, jika tidak None."""
    if not raw:
        return None
    row = db.one("SELECT s.user_id, s.expires_at, u.deactivated_at FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.id=?", (hash_token(raw),))
    if not row or row["expires_at"] <= iso(now) or row["deactivated_at"] is not None:
        return None
    db.execute("UPDATE users SET last_active_at=? WHERE id=?", (iso(now), row["user_id"]))
    return row["user_id"]


def end_session(db, raw):
    db.execute("DELETE FROM sessions WHERE id=?", (hash_token(raw),))


def purge_expired(db, now):
    """Buang token dan sesi yang sudah tamat. Pulang bilangan baris dibuang."""
    n = db.execute("DELETE FROM login_tokens WHERE expires_at<=?", (iso(now),)).rowcount
    n += db.execute("DELETE FROM sessions WHERE expires_at<=?", (iso(now),)).rowcount
    return n
