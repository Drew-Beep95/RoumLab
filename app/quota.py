"""Kuota ruangan dan jaring token bagi pengguna berdaftar (dokumen 8 bahagian 1).
Had utama ialah 8 ruangan sebulan, setiap ruangan ada bahagian token sendiri (500,000 dibahagi 8); tiada had bilangan mesej.
Reset 00:00 waktu Malaysia pada hari pertama bulan kalendar.
Kaunter dikira daripada jadual `rooms` (tiada kaunter berasingan yang boleh tersasar). Semua semakan menapis `user_id`.
Mesej kepada pengguna dalam BM manusiawi; kod HTTP 429. Pengguna awam (Redis, IP dan peranti) belum dibina."""
import datetime as dt
from . import limits as L
from .access import create_room, check_room, Forbidden
from .db import iso

MY_OFFSET = dt.timedelta(hours=L.MALAYSIA_UTC_OFFSET_HOURS)

MSG_MONTH = "Kuota ruangan bulan ini sudah habis. Ia dikemas kini pada hari pertama bulan depan."
MSG_ROOM_FULL = "Ruangan ini sudah penuh. Mulakan ruangan baharu untuk teruskan."


class QuotaExceeded(Exception):
    status = 429

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def my_month_start(now):
    """Permulaan bulan kalendar Malaysia (hari pertama 00:00) sebagai masa UTC naif."""
    local = now + MY_OFFSET
    return local.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - MY_OFFSET


def my_next_month_start(now):
    local = now + MY_OFFSET
    year, month = (local.year + 1, 1) if local.month == 12 else (local.year, local.month + 1)
    return local.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0) - MY_OFFSET


def _count_rooms(db, user_id, since):
    return sum(db.one("SELECT COUNT(*) AS n FROM %s WHERE user_id=? AND created_at>=?" % t, (user_id, iso(since)))["n"]
               for t in ("rooms", "deleted_rooms"))


def _local_iso(utc_naive):
    return (utc_naive + MY_OFFSET).isoformat(timespec="seconds") + "+08:00"


def penuh(db, user_id):
    """Benar bagi akaun ujian dengan Kuasa Penuh (`app/kuasa.py`): tiada had ruangan dan token; brek USD 1 setiap soalan dan bajet bulanan kekal."""
    return db.one("SELECT 1 FROM kuasa_penuh WHERE user_id=?", (user_id,)) is not None


def quota_status(db, user_id, now):
    used = _count_rooms(db, user_id, my_month_start(now))
    return {
        "rooms_total": L.REGISTERED_ROOMS_PER_MONTH,
        "rooms_remaining": max(0, L.REGISTERED_ROOMS_PER_MONTH - used),
        "resets_at": _local_iso(my_next_month_start(now)),
    }


def start_room(db, user_id, title, now):
    """Cipta ruangan baharu jika kuota bulan ini masih ada; jika tidak, QuotaExceeded (429)."""
    with db.lock:
        if quota_status(db, user_id, now)["rooms_remaining"] <= 0 and not penuh(db, user_id):
            raise QuotaExceeded("monthly", MSG_MONTH)
        return create_room(db, user_id, title, now)


def _room_usage(db, user_id, room_id):
    check_room(db, user_id, room_id)  # 403 jika bukan milik pengguna
    return db.one("SELECT message_count, tokens_used FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))


def clarify_count(db, user_id, room_id):
    """Bilangan soalan penjelasan soalan pengiraan yang sudah ditanya dalam ruangan ini. 403 jika bukan milik pengguna."""
    check_room(db, user_id, room_id)
    return db.one("SELECT clarify_count FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))["clarify_count"]


def record_clarify(db, user_id, room_id):
    """Catat satu soalan penjelasan dalam ruangan (hanya kiraan, tiada kandungan). Forbidden jika bukan milik pengguna."""
    cur = db.execute("UPDATE rooms SET clarify_count=clarify_count+1 WHERE id=? AND user_id=?", (str(room_id), user_id))
    if cur.rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def check_message(db, user_id, room_id):
    """Semak sebelum hantar mesej ke Claude. QuotaExceeded jika jaring token ruangan dicapai (tiada had bilangan mesej).
    Lapan ruangan kali bahagian setiap ruangan sama dengan jumlah bulanan, jadi jumlah bulanan tidak disemak berasingan."""
    u = _room_usage(db, user_id, room_id)
    if u["tokens_used"] >= L.TOKENS_PER_REGISTERED_ROOM and not penuh(db, user_id):
        raise QuotaExceeded("room_full", MSG_ROOM_FULL)


def room_is_active(db, user_id, room_id, now):
    """Ruangan aktif bila ada mesej dalam `ACTIVE_ROOM_WINDOW_MINUTES` (30) minit lepas, daripada `rooms.last_message_at`.
    Ruangan yang belum ada mesej tidak aktif. 403 jika bukan milik pengguna."""
    check_room(db, user_id, room_id)
    row = db.one("SELECT last_message_at FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
    if not row["last_message_at"]:
        return False
    return now - dt.datetime.fromisoformat(row["last_message_at"]) <= dt.timedelta(minutes=L.ACTIVE_ROOM_WINDOW_MINUTES)


def record_usage(db, user_id, room_id, input_tokens, output_tokens, now=None):
    """Catat satu mesej dan token (input + output) daripada respons Claude. Pulang meter ruangan.
    Jika `now` diberi, `rooms.last_message_at` dikemas kini (untuk ruangan aktif 30 minit); jika tidak, lajur itu tidak disentuh."""
    for n in (input_tokens, output_tokens):
        if not isinstance(n, int) or isinstance(n, bool) or n < 0:
            raise ValueError("token mesti integer tidak negatif")
    cur = db.execute("UPDATE rooms SET message_count=message_count+1, tokens_used=tokens_used+?, "
                     "last_message_at=COALESCE(?, last_message_at) WHERE id=? AND user_id=?",
                     (input_tokens + output_tokens, iso(now) if now is not None else None, str(room_id), user_id))
    if cur.rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")
    return room_meter(db, user_id, room_id)


def room_meter(db, user_id, room_id):
    """Peratus ruangan sudah penuh (daripada token), tanpa dedah token sebenar. `warning` benar pada 80%: agent menawarkan ruangan baharu."""
    u = _room_usage(db, user_id, room_id)
    pct = 0 if penuh(db, user_id) else min(100, int(u["tokens_used"] * 100 / L.TOKENS_PER_REGISTERED_ROOM))
    return {"usage_percent": pct, "warning": pct >= L.ROOM_METER_WARNING_PERCENT}
