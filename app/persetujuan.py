"""Persetujuan pilihan pengguna (jadual `consents`, peraturan 5). Satu tempat untuk menyemak, memberi dan menarik balik.
`memori` (Faz 2026-12-24): tanpa persetujuan ini agent tidak menyimpan dan tidak memakai ringkasan ruangan lalu atau kawasan terakhir. Butiran yang pengguna isi
sendiri dalam profil tidak bergantung padanya."""
from . import limits
from .db import iso

MEMORI = "memori"


def ada(db, user_id, kind):
    return db.one("SELECT 1 FROM consents WHERE user_id=? AND kind=? AND withdrawn_at IS NULL", (user_id, kind)) is not None


def beri(db, user_id, kind, now):
    db.execute("INSERT INTO consents (user_id, kind, notice_version, given_at) VALUES (?,?,?,?) "
               "ON CONFLICT(user_id, kind) DO UPDATE SET notice_version=excluded.notice_version, given_at=excluded.given_at, withdrawn_at=NULL",
               (user_id, kind, limits.PRIVACY_NOTICE_VERSION, iso(now)))


def tarik(db, user_id, kind, now):
    db.execute("UPDATE consents SET withdrawn_at=? WHERE user_id=? AND kind=? AND withdrawn_at IS NULL", (iso(now), user_id, kind))
