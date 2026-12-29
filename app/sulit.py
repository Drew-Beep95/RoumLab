"""Penyulitan teks mesej semasa disimpan (dokumen 8 bahagian 3.1 dan 5.5; dibina 2026-12-22, keputusan Faz).
Fernet (pustaka `cryptography`) dengan kunci daripada pembolehubah persekitaran `MESSAGES_KEY`, berasingan daripada `TOTP_KEY`.
Kunci tidak pernah dalam fail atau repo; Faz menyediakannya di Railway semasa deploy (`generate_key()` menjananya). Tanpa kunci yang sah,
menyimpan atau membaca mesej gagal dengan jelas (tutup, bukan simpan teks biasa). Menukar kunci memerlukan menyulit semula semua mesej (belum dibina)."""
import hashlib, hmac, os

KEY_ENV = "MESSAGES_KEY"


class SulitError(Exception):
    pass


def _fernet(key=None):
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        raise SulitError("pustaka cryptography belum dipasang")
    k = key if key is not None else os.environ.get(KEY_ENV)
    if not k:
        raise SulitError("%s tiada: mesej tidak boleh disimpan atau dibaca tanpa kunci penyulitan" % KEY_ENV)
    try:
        return Fernet(k)
    except (ValueError, TypeError):
        raise SulitError("%s bukan kunci Fernet yang sah" % KEY_ENV)


def generate_key():
    """Kunci Fernet baharu (untuk Faz simpan sebagai MESSAGES_KEY di Railway; jangan simpan dalam fail atau repo)."""
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        raise SulitError("pustaka cryptography belum dipasang")
    return Fernet.generate_key().decode()


def encrypt(teks, key=None):
    return _fernet(key).encrypt(teks.encode("utf-8")).decode()


def decrypt(token, key=None):
    from cryptography.fernet import InvalidToken
    try:
        return _fernet(key).decrypt(str(token).encode()).decode("utf-8")
    except InvalidToken:
        raise SulitError("mesej tidak boleh dibuka dengan kunci ini")


def require_key(key=None):
    """Pastikan kunci ada dan sah (SulitError jika tidak); dipakai sebelum teks lama yang belum disulitkan dibaca, supaya tanpa kunci ia tetap gagal tertutup."""
    _fernet(key)


def subkey(purpose, key=None):
    """Subkunci 32 bait untuk satu tujuan, diterbitkan daripada `MESSAGES_KEY` dengan HMAC-SHA256 (tiada kunci baharu untuk diurus). Tanpa kunci sah: SulitError."""
    _fernet(key)
    k = key if key is not None else os.environ.get(KEY_ENV)
    k = k.encode() if isinstance(k, str) else k
    return hmac.new(k, str(purpose).encode(), hashlib.sha256).digest()
