"""Pengesahan dua faktor TOTP (RFC 6238; keputusan Faz 2026-12-21): kod 6 digit daripada aplikasi pengesah, 30 saat, HMAC-SHA1
(tetapan yang diterima semua aplikasi pengesah). Pengiraan kod guna pustaka standard Python sahaja.
Rahsia TOTP mesti boleh dibaca balik (untuk mengira kod), jadi ia disimpan disulitkan dengan Fernet (pustaka `cryptography`,
Apache-2.0 atau BSD, berjalan di pelayan kita tanpa panggilan keluar; dokumen 8 bahagian 5.8b). Kunci Fernet datang daripada
pembolehubah persekitaran `TOTP_KEY` dan tidak pernah dalam fail atau repo. Pustaka dimuat hanya bila perlu, jadi log masuk
tanpa 2FA tidak bergantung padanya.
Kod pemulihan: 10 kod rawak sekali guna, hanya hash SHA-256 disimpan (kod berentropi tinggi dan had cubaan menjaganya)."""
import base64, hashlib, hmac, os, re, secrets, struct, urllib.parse, datetime as dt

TOTP_STEP_SECONDS = 30  # RFC 6238 (lalai semua aplikasi pengesah)
TOTP_DIGITS = 6
TOTP_WINDOW = 1  # terima langkah semasa dan satu sebelum atau selepas (jam telefon tersasar sehingga kira-kira 30 saat); andaian permulaan, belum disahkan Faz
TOTP_SECRET_BYTES = 20  # 160 bit, saiz yang disyorkan RFC 4226
TOTP_ISSUER = "Marketing Tools"  # nama kerja; tukar ke RoumLab menunggu arahan Faz
RECOVERY_CODE_COUNT = 10  # andaian permulaan, belum disahkan Faz
RECOVERY_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # 32 aksara tanpa 0, O, 1, I (sama seperti ID sokongan)
RECOVERY_CODE_LENGTH = 10  # 10 aksara x 5 bit = 50 bit
KEY_ENV = "TOTP_KEY"

_EPOCH = dt.datetime(1970, 1, 1)


class TotpError(Exception):
    pass


def generate_secret():
    """Rahsia rawak, dipulangkan sebagai base32 tanpa pad (format yang aplikasi pengesah baca)."""
    return base64.b32encode(secrets.token_bytes(TOTP_SECRET_BYTES)).decode().rstrip("=")


def _secret_bytes(secret_b32):
    s = str(secret_b32).replace(" ", "").upper()
    return base64.b32decode(s + "=" * (-len(s) % 8))


def hotp(secret_b32, counter, digits=TOTP_DIGITS):
    """RFC 4226."""
    mac = hmac.new(_secret_bytes(secret_b32), struct.pack(">Q", counter), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    value = (struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(value).zfill(digits)


def step_of(now):
    """Nombor langkah 30 saat bagi satu masa (naif dianggap UTC)."""
    return int((now.replace(tzinfo=None) - _EPOCH).total_seconds()) // TOTP_STEP_SECONDS


def code_at(secret_b32, now):
    return hotp(secret_b32, step_of(now))


def match_step(secret_b32, code, now, last_step=None):
    """Pulang nombor langkah yang sepadan dengan kod, atau None. Hanya langkah lebih besar daripada `last_step` diterima,
    supaya kod yang sama tidak boleh dipakai dua kali (NIST SP 800-63B). Semua langkah dalam tetingkap disemak tanpa berhenti awal."""
    code = re.sub(r"\s", "", str(code or ""))
    if not re.fullmatch(r"\d{%d}" % TOTP_DIGITS, code):
        return None
    cur = step_of(now)
    found = None
    for s in range(cur - TOTP_WINDOW, cur + TOTP_WINDOW + 1):
        if hmac.compare_digest(hotp(secret_b32, s), code) and (last_step is None or s > last_step):
            found = s if found is None or s > found else found
    return found


def otpauth_uri(secret_b32, account):
    """URI untuk kod QR yang diimbas aplikasi pengesah (dipaparkan kepada pemilik akaun sahaja)."""
    label = urllib.parse.quote("%s:%s" % (TOTP_ISSUER, account), safe="")
    q = urllib.parse.urlencode({"secret": secret_b32, "issuer": TOTP_ISSUER, "algorithm": "SHA1",
                                "digits": TOTP_DIGITS, "period": TOTP_STEP_SECONDS}, quote_via=urllib.parse.quote)
    return "otpauth://totp/%s?%s" % (label, q)


def _fernet(key=None):
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        raise TotpError("pustaka cryptography belum dipasang")
    k = key if key is not None else os.environ.get(KEY_ENV)
    if not k:
        raise TotpError("%s tiada: 2FA tidak boleh digunakan tanpa kunci penyulitan" % KEY_ENV)
    try:
        return Fernet(k)
    except (ValueError, TypeError):
        raise TotpError("%s bukan kunci Fernet yang sah" % KEY_ENV)


def generate_key():
    """Kunci Fernet baharu (untuk Faz simpan sebagai TOTP_KEY di Railway; jangan simpan dalam fail atau repo)."""
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        raise TotpError("pustaka cryptography belum dipasang")
    return Fernet.generate_key().decode()


def encrypt_secret(secret_b32, key=None):
    return _fernet(key).encrypt(secret_b32.encode()).decode()


def decrypt_secret(token, key=None):
    from cryptography.fernet import InvalidToken
    try:
        return _fernet(key).decrypt(str(token).encode()).decode()
    except InvalidToken:
        raise TotpError("rahsia TOTP tidak boleh dibuka dengan kunci ini")


def new_recovery_codes():
    return ["".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(RECOVERY_CODE_LENGTH)) for _ in range(RECOVERY_CODE_COUNT)]


def format_recovery_code(code):
    h = RECOVERY_CODE_LENGTH // 2
    return "%s-%s" % (code[:h], code[h:])


def normalise_recovery_code(raw):
    """Sengkang, ruang dan huruf kecil diabaikan. Pulang teks kosong jika bukan bentuk kod pemulihan."""
    c = re.sub(r"[\s\-]", "", str(raw or "")).upper()
    return c if re.fullmatch("[%s]{%d}" % (RECOVERY_ALPHABET, RECOVERY_CODE_LENGTH), c) else ""


def hash_recovery_code(code):
    return hashlib.sha256(code.encode()).hexdigest()
