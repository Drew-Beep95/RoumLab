"""Kawalan akses antara pengguna (dokumen 8 bahagian 5.3). Penapis `user_id` dikuatkuasakan pada lapisan data (kod), bukan dalam prompt.
Setiap bacaan ruangan menapis `id` dan `user_id` dalam satu pertanyaan. ID yang bukan milik pengguna dan ID yang tidak wujud
mendapat jawapan yang sama (403), supaya ID tidak boleh diteka. Tiada sesi sah ialah 401.
Tajuk ruangan (`rooms.title`) disimpan disulitkan dengan `MESSAGES_KEY` (keputusan Faz 2026-12-23, `app/sulit.py`): semua tulis dan baca tajuk melalui
modul ini, yang menyulit dan menyahsulit. Carian tajuk dibuat di pelayan pada ruangan pengguna sendiri sahaja."""
import uuid
from .auth import validate_session
from .db import iso, is_encrypted_token
from . import sulit

SEARCH_LIMIT = 100  # bilangan hasil carian tajuk paling banyak
TITLE_MAX = 120


class Unauthorized(Exception):
    status = 401


class Forbidden(Exception):
    status = 403


def require_session(db, raw_token, now):
    uid = validate_session(db, raw_token, now)
    if not uid:
        raise Unauthorized("sesi tidak sah atau tamat")
    return uid


def _seal_title(title):
    return sulit.encrypt(str(title)[:TITLE_MAX])


def _open_title(stored):
    """Nyahsulit tajuk. Tajuk lama teks biasa yang belum dinaik taraf (pangkalan dibuka tanpa kunci) dipulangkan apa adanya hanya bila kunci ada;
    tanpa kunci ia gagal tertutup (SulitError)."""
    if is_encrypted_token(stored):
        return sulit.decrypt(stored)
    sulit.require_key()
    return stored


def _room_out(row):
    d = dict(row)
    d["title"], d["pinned"] = _open_title(d["title"]), bool(d["pinned"])
    return d


def create_room(db, user_id, title, now):
    rid = uuid.uuid4().hex
    db.execute("INSERT INTO rooms (id, user_id, title, created_at) VALUES (?,?,?,?)", (rid, user_id, _seal_title(title), iso(now)))
    return rid


def check_room(db, user_id, room_id):
    """Sahkan ruangan milik pengguna tanpa membaca atau menyahsulit tajuk (untuk semakan pemilikan sahaja; 403 yang sama jika bukan milik atau tiada)."""
    if not db.one("SELECT 1 FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id)):
        raise Forbidden("bukan milik pengguna ini")


def get_room(db, user_id, room_id):
    row = db.one("SELECT id, title, created_at, status, pinned, project_id FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
    if not row:
        raise Forbidden("bukan milik pengguna ini")
    return _room_out(row)


def list_rooms(db, user_id):
    return [_room_out(r) for r in db.all("SELECT id, title, created_at, status, pinned, project_id FROM rooms WHERE user_id=? ORDER BY created_at, id", (user_id,))]


def search_rooms(db, user_id, q):
    """Cari tajuk sahaja pada ruangan pengguna ini (nyahsulit di pelayan; huruf besar dan kecil tidak dibezakan). Ruangan pengguna lain tidak pernah
    muncul kerana pertanyaan ditapis `user_id`. Paling banyak `SEARCH_LIMIT` hasil, terbaharu dahulu. `q` kosong memulangkan ruangan terbaharu."""
    needle = str(q or "").strip().casefold()
    out = []
    for r in db.all("SELECT id, title, created_at, status, pinned, project_id FROM rooms WHERE user_id=? ORDER BY created_at DESC, id DESC", (user_id,)):
        d = _room_out(r)
        if needle in d["title"].casefold():
            out.append(d)
            if len(out) >= SEARCH_LIMIT:
                break
    return out


def rename_room(db, user_id, room_id, title):
    check_room(db, user_id, room_id)
    db.execute("UPDATE rooms SET title=? WHERE id=? AND user_id=?", (_seal_title(title), str(room_id), user_id))


def pin_room(db, user_id, room_id, on):
    """Semat atau nyahsemat ruangan (peringkat 3, Faz 2026-12-24). Hanya susunan dalam menu; tiada kesan pada kuota."""
    check_room(db, user_id, room_id)
    db.execute("UPDATE rooms SET pinned=? WHERE id=? AND user_id=?", (int(bool(on)), str(room_id), user_id))


def close_room(db, user_id, room_id):
    """Tandakan ruangan ditutup. Tanpa ringkasan; bila model disambung, `ingatan.tutup_ruangan` dipakai (menyemak persetujuan memori)."""
    check_room(db, user_id, room_id)
    db.execute("UPDATE rooms SET status='closed' WHERE id=? AND user_id=?", (str(room_id), user_id))


def delete_room(db, user_id, room_id):
    """Padam ruangan dengan mesej, ringkasan dan memorinya (Faz 2026-12-27; cara jawapan kekal kerana ia dikongsi semua ruangan). Hanya tarikh cipta disimpan (`deleted_rooms`) supaya padam tidak memulangkan kuota bulanan."""
    with db.transaction():
        row = db.one("SELECT created_at FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
        if not row:
            raise Forbidden("bukan milik pengguna ini")
        db.execute("INSERT INTO deleted_rooms (user_id, created_at) VALUES (?,?)", (user_id, row["created_at"]))
        db.execute("DELETE FROM agent_notes WHERE room_id=? AND user_id=? AND shared=0", (str(room_id), user_id))
        db.execute("DELETE FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
