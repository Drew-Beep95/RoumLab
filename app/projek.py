"""Projek dan Hasil (peringkat 3; dokumen 2 bahagian 4.9; Faz setuju 2026-12-24). Projek menyusun ruangan dan jawapan yang pengguna simpan; ia bukan alat dan tidak mengubah kuota.
Setiap fungsi menapis `user_id` pada lapisan data: projek, Hasil atau mesej milik orang lain dan yang tidak wujud mendapat 403 yang sama.
Hasil ialah salinan jawapan seperti yang dipaparkan: teks dan angka kekal dengan sumber, tarikh dan status asal (peraturan 2). Ia kekal walaupun ruangannya dipadam,
dan dipadam bersama projek. Nama projek, tajuk dan isi Hasil disulitkan (`app/sulit.py`)."""
import json, uuid
from . import access, profil, sulit
from .access import Forbidden
from .db import iso

HAD_PROJEK = 20  # bagi setiap pengguna (Faz setuju 2026-12-24)
HAD_HASIL = 50  # bagi setiap projek (Faz setuju 2026-12-24)
MAKS_NAMA = 60
MAKS_TAJUK = 80


def _nama(nama):
    t = profil.bersih_teks(nama, MAKS_NAMA, "Nama projek")
    if t is None:
        raise profil.ButiranError("Nama projek tidak boleh kosong.")
    return t


def semak(db, user_id, project_id):
    """Sahkan projek milik pengguna; pulang barisnya."""
    r = db.one("SELECT id, name FROM projects WHERE id=? AND user_id=?", (str(project_id), user_id))
    if not r:
        raise Forbidden("bukan milik pengguna ini")
    return r


def senarai(db, user_id):
    """Semua projek pengguna, terbaharu dahulu, dengan bilangan ruangan dan Hasil."""
    return [{"id": r["id"], "name": sulit.decrypt(r["name"]), "rooms": r["n_ruangan"], "results": r["n_hasil"]} for r in db.all(
        "SELECT id, name, (SELECT COUNT(*) FROM rooms WHERE project_id=p.id) AS n_ruangan, (SELECT COUNT(*) FROM saved_results WHERE project_id=p.id) AS n_hasil "
        "FROM projects p WHERE user_id=? ORDER BY created_at DESC, rowid DESC", (user_id,))]


def cipta(db, user_id, nama, now):
    t = _nama(nama)
    with db.transaction():
        if db.one("SELECT COUNT(*) AS n FROM projects WHERE user_id=?", (user_id,))["n"] >= HAD_PROJEK:
            raise profil.ButiranError("Anda sudah ada %d projek. Padam satu projek dahulu." % HAD_PROJEK)
        pid = uuid.uuid4().hex
        db.execute("INSERT INTO projects (id, user_id, name, created_at) VALUES (?,?,?,?)", (pid, user_id, sulit.encrypt(t), iso(now)))
    return pid


def tukar_nama(db, user_id, project_id, nama):
    semak(db, user_id, project_id)
    db.execute("UPDATE projects SET name=? WHERE id=? AND user_id=?", (sulit.encrypt(_nama(nama)), str(project_id), user_id))


def padam(db, user_id, project_id):
    """Padam projek dengan Hasil dan laporan di dalamnya. Ruangan kekal tanpa projek (kunci asing dalam `app/db.py`)."""
    semak(db, user_id, project_id)
    db.execute("DELETE FROM projects WHERE id=? AND user_id=?", (str(project_id), user_id))


def buka(db, user_id, project_id):
    """Isi satu projek: ruangan dan senarai Hasil (tajuk sahaja), terbaharu dahulu."""
    p = semak(db, user_id, project_id)
    ruangan = [r for r in reversed(access.list_rooms(db, user_id)) if r["project_id"] == p["id"]]
    n = db.one("SELECT COUNT(*) AS n FROM reports WHERE project_id=?", (p["id"],))["n"]
    return {"id": p["id"], "name": sulit.decrypt(p["name"]), "rooms": ruangan, "reports": n, "limit": HAD_HASIL,
            "results": [{"id": r["id"], "title": sulit.decrypt(r["title"]), "created_at": r["created_at"]} for r in db.all(
                "SELECT id, title, created_at FROM saved_results WHERE project_id=? AND user_id=? ORDER BY created_at DESC, rowid DESC", (p["id"], user_id))]}


def letak_ruangan(db, user_id, room_id, project_id):
    """Masukkan ruangan ke dalam projek, atau keluarkan jika `project_id` None. Satu ruangan dalam satu projek sahaja."""
    access.check_room(db, user_id, room_id)
    if project_id is not None:
        project_id = semak(db, user_id, project_id)["id"]
    db.execute("UPDATE rooms SET project_id=? WHERE id=? AND user_id=?", (project_id, str(room_id), user_id))


def simpan_hasil(db, user_id, project_id, message_id, now):
    """Simpan salinan satu jawapan agent. Tajuknya ialah soalan pengguna sebelum jawapan itu."""
    pid = semak(db, user_id, project_id)["id"]
    m = db.one("SELECT m.rowid AS n, m.* FROM messages m JOIN rooms r ON r.id=m.room_id WHERE m.id=? AND r.user_id=?", (str(message_id), user_id))
    if not m:
        raise Forbidden("bukan milik pengguna ini")
    if m["role"] != "assistant":
        raise profil.ButiranError("Hanya jawapan agent boleh disimpan.")
    s = db.one("SELECT text FROM messages WHERE room_id=? AND role='user' AND rowid<? ORDER BY rowid DESC LIMIT 1", (m["room_id"], m["n"]))
    tajuk = " ".join(sulit.decrypt(s["text"]).split()) if s else "Jawapan"
    if len(tajuk) > MAKS_TAJUK:
        tajuk = tajuk[:MAKS_TAJUK].rsplit(" ", 1)[0] + "..."
    isi = json.dumps({"text": sulit.decrypt(m["text"]), "figures": json.loads(m["figures"]) if m["figures"] else [], "answered_at": m["created_at"], "work": [b for b in json.loads(sulit.decrypt(m["work"])) if b["k"] != "catatan"] if m["work"] else []}, ensure_ascii=False)
    with db.transaction():
        if db.one("SELECT 1 FROM saved_results WHERE project_id=? AND message_id=?", (pid, m["id"])):
            raise profil.ButiranError("Jawapan ini sudah ada dalam projek ini.")
        if db.one("SELECT COUNT(*) AS n FROM saved_results WHERE project_id=?", (pid,))["n"] >= HAD_HASIL:
            raise profil.ButiranError("Projek ini sudah ada %d Hasil. Padam yang lama dahulu." % HAD_HASIL)
        hid = uuid.uuid4().hex
        db.execute("INSERT INTO saved_results (id, user_id, project_id, room_id, message_id, title, body_enc, created_at) VALUES (?,?,?,?,?,?,?,?)",
                   (hid, user_id, pid, m["room_id"], m["id"], sulit.encrypt(tajuk), sulit.encrypt(isi), iso(now)))
    return hid


def mesej_disimpan(db, user_id, room_id):
    """Id mesej dalam ruangan ini yang sudah disimpan sekurang-kurangnya sekali, untuk label pada skrin."""
    return {r["message_id"] for r in db.all("SELECT DISTINCT message_id FROM saved_results WHERE user_id=? AND room_id=?", (user_id, str(room_id)))}


def hasil(db, user_id, result_id):
    r = db.one("SELECT * FROM saved_results WHERE id=? AND user_id=?", (str(result_id), user_id))
    if not r:
        raise Forbidden("bukan milik pengguna ini")
    return dict(json.loads(sulit.decrypt(r["body_enc"])), id=r["id"], project_id=r["project_id"], room_id=r["room_id"], title=sulit.decrypt(r["title"]), created_at=r["created_at"])


def padam_hasil(db, user_id, result_id):
    if db.execute("DELETE FROM saved_results WHERE id=? AND user_id=?", (str(result_id), user_id)).rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def rujukan(db, user_id, project_id):
    """Projek dan Hasilnya untuk dibaca agent dalam ruangan projek itu (Faz 2026-12-27), terbaharu dahulu."""
    p = semak(db, user_id, project_id)
    return {"nama": sulit.decrypt(p["name"]), "hasil": [dict(json.loads(sulit.decrypt(r["body_enc"])), title=sulit.decrypt(r["title"]), created_at=r["created_at"]) for r in
            db.all("SELECT * FROM saved_results WHERE project_id=? AND user_id=? ORDER BY created_at DESC, rowid DESC", (p["id"], user_id))]}
