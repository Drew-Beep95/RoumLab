"""Mesej, nota dan topik aktif ruangan (dokumen 8 bahagian 3.1; dibina 2026-12-22, keputusan Faz: kaunter kekal pada `rooms`).
Setiap fungsi menapis `user_id` pada lapisan data; ruangan yang bukan milik pengguna atau tidak wujud mendapat 403 yang sama.
`save_message` TIDAK menyemak kuota: pemanggil (saluran soalan, `gate.py`) mesti memanggil `quota.check_message` dahulu. Ia menyimpan satu mesej dan, bagi jawapan model, mengemas kini kaunter `rooms` (`message_count`, `tokens_used`, `last_message_at`)
dalam SATU transaksi: kedua-duanya berjaya atau tiada langsung, jadi jumlah token dalam `messages` sentiasa sama dengan `rooms.tokens_used`
(ujian pengawal dalam test_messages.py). Mesej pengguna tidak membawa token; hanya jawapan model dikira satu mesej kuota (dokumen 8 bahagian 1).
Hanya nama daerah dan negeri disimpan sebagai lokasi, tiada koordinat. `text` dan `user_data` disulitkan dengan Fernet semasa disimpan (`app/sulit.py`, kunci `MESSAGES_KEY`);
nota ruangan belum disulitkan; modal pengguna dalam ruangan (`rooms.user_capital`) disulitkan. SQLite ialah pengganti demo."""
import json, uuid
from .access import Forbidden, check_room
from .db import iso
from . import quota, sulit
from .pilih_lokasi import SUMBER

MAX_NOTE = 2000
MAX_TOPIK = 200
MAX_TEKS = 50000  # aksara; laporan penuh paling panjang (5,000 token output) ialah kira-kira 20,000 aksara, jadi had ini memberi ruang (ANDAIAN belum disahkan Faz)
MAX_JSON = 100000  # aksara selepas serialisasi bagi figures, user_data dan suggested_questions; ramalan 12 tempoh mencapai 37,027 aksara (ANDAIAN belum disahkan Faz)
MAX_NAMA = 100  # panjang nama negeri atau daerah


def _lokasi(location):
    """Sahkan lokasi: None atau (negeri, daerah) dengan setiap satu None atau teks pendek yang bukan kosong."""
    if location is None:
        return None, None
    if not isinstance(location, (tuple, list)) or len(location) != 2:
        raise ValueError("lokasi mesti (negeri, daerah)")
    for n in location:
        if n is not None and (not isinstance(n, str) or not n.strip() or len(n) > MAX_NAMA):
            raise ValueError("nama negeri atau daerah mesti teks pendek")
    return location[0], location[1]


def _json(v):
    if v is None:
        return None
    s = json.dumps(v, ensure_ascii=False)
    if len(s) > MAX_JSON:
        raise ValueError("data JSON terlalu besar")
    return s


def _baca(v):
    return None if v is None else json.loads(v)


def save_message(db, user_id, room_id, role, text, now, model=None, figures=None, user_data=None, suggested_questions=None,
                 location=None, location_source=None, input_tokens=0, output_tokens=0, key=None, work=None):
    """Simpan satu mesej dalam ruangan pengguna dan pulang id mesej. `location` ialah (negeri, daerah) atau None.
    `text` dan `user_data` disulitkan; tanpa kunci yang sah mesej tidak disimpan. `key` hanya untuk ujian (lalai: `MESSAGES_KEY`)."""
    if role not in ("user", "assistant"):
        raise ValueError("role mesti 'user' atau 'assistant'")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEKS:
        raise ValueError("teks mesej kosong atau terlalu panjang")
    if role == "user" and (input_tokens or output_tokens):
        raise ValueError("mesej pengguna tidak membawa token")
    if location_source is not None and location_source not in SUMBER:
        raise ValueError("sumber lokasi tidak sah")
    negeri, daerah = _lokasi(location)
    if model is not None and (not isinstance(model, str) or len(model) > MAX_NAMA):
        raise ValueError("nama model tidak sah")
    js_user_data = _json(user_data)
    js_lain = (_json(figures), _json(suggested_questions))
    teks_sulit = sulit.encrypt(text, key)  # gagal sebelum menyentuh pangkalan jika kunci tiada atau tidak sah
    data_sulit = None if js_user_data is None else sulit.encrypt(js_user_data, key)
    kerja_sulit = sulit.encrypt(_json(work), key) if work else None  # langkah kerja (`app/kerja.py`) boleh membawa nama tempat dan catatan pengguna
    mid = uuid.uuid4().hex
    with db.transaction():
        check_room(db, user_id, room_id)  # 403 jika bukan milik pengguna
        db.execute("INSERT INTO messages (id, room_id, role, text, model, figures, user_data, suggested_questions, location_state, "
                   "location_district, location_source, input_tokens, output_tokens, created_at, work) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (mid, str(room_id), role, teks_sulit, model, js_lain[0], data_sulit, js_lain[1], negeri, daerah,
                    location_source, input_tokens, output_tokens, iso(now), kerja_sulit))
        if role == "assistant":
            quota.record_usage(db, user_id, room_id, input_tokens, output_tokens, now)
    return mid


def list_messages(db, user_id, room_id, key=None):
    """Semua mesej ruangan mengikut masa; membaca tidak menggunakan kuota. 403 jika bukan milik pengguna. `text` dan `user_data` dibuka dengan kunci."""
    check_room(db, user_id, room_id)
    rows = db.all("SELECT * FROM messages WHERE room_id=? ORDER BY created_at, rowid", (str(room_id),))
    out = []
    for r in rows:
        d = dict(r)
        d["text"] = sulit.decrypt(d["text"], key)
        for k in ("user_data", "work"):
            if d[k] is not None:
                d[k] = sulit.decrypt(d[k], key)
        for k in ("figures", "user_data", "suggested_questions", "work"):
            d[k] = _baca(d[k])
        out.append(d)
    return out


def pasangan_akhir(db, user_id, room_id):
    """(id soalan, id jawapan) bagi giliran terakhir, atau None jika ruangan tidak berakhir dengan soalan dan jawapannya. 403 jika bukan milik pengguna."""
    check_room(db, user_id, room_id)
    r = db.all("SELECT id, role FROM messages WHERE room_id=? ORDER BY created_at DESC, rowid DESC LIMIT 2", (str(room_id),))
    return (r[1]["id"], r[0]["id"]) if [x["role"] for x in r] == ["assistant", "user"] else None


def buang_giliran(db, room_id, soalan, jawapan, baharu):
    """Buang giliran yang diganti. Tokennya dipindah ke jawapan `baharu`: kuota dan kos yang sudah digunakan kekal, dan jumlah token mesej tetap sama dengan `rooms.tokens_used`.
    Pemanggil (`gate.settle`) sudah menyemak pemilikan dan berada dalam transaksi."""
    lama = db.one("SELECT input_tokens AS i, output_tokens AS o FROM messages WHERE id=? AND room_id=?", (jawapan, str(room_id)))
    db.execute("UPDATE messages SET input_tokens=input_tokens+?, output_tokens=output_tokens+? WHERE id=?", (lama["i"], lama["o"], baharu))
    db.execute("DELETE FROM sales WHERE message_id=?", (jawapan,))  # jualan yang dicatat oleh jawapan itu turut diganti
    db.execute("DELETE FROM messages WHERE room_id=? AND id IN (?,?)", (str(room_id), soalan, jawapan))


def terakhir(db, user_id, room_id, n, key=None, langkau=0):
    """`n` mesej terakhir ruangan, mengikut masa, untuk disambung oleh model. `langkau`: bilangan mesej paling akhir yang tidak dibaca (giliran yang sedang diganti). Hanya medan yang diperlukan dibuka. 403 jika bukan milik pengguna."""
    check_room(db, user_id, room_id)
    rows = db.all("SELECT role, text, figures, work FROM messages WHERE room_id=? ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?", (str(room_id), n, langkau))
    return [{"role": r["role"], "text": sulit.decrypt(r["text"], key), "figures": _baca(r["figures"]),
             "work": _baca(sulit.decrypt(r["work"], key)) if r["work"] else None} for r in reversed(rows)]


def teks_terakhir(perbualan, maks_mesej, maks_aksara):
    """(teks prompt, bilangan mesej yang muat); terbaharu diutamakan bila had aksara dicapai, dan "tiada" jika kosong. Baris sambungan diinden supaya
    kandungan mesej tidak boleh menyamar sebagai giliran baharu atau bahagian prompt."""
    out, baki = [], maks_aksara
    for m in reversed(perbualan):
        t = m["text"] if len(m["text"]) <= maks_mesej else m["text"][:maks_mesej].rstrip() + " (dipotong)"
        baris = "%s: %s" % ("Pengguna" if m["role"] == "user" else "RoumLab", t.replace("\n", "\n    "))
        if len(baris) > baki:
            break
        baki -= len(baris)
        out.append(baris)
    return ("<perbualan>\n" + "\n".join(reversed(out)) + "\n</perbualan>" if out else "tiada"), len(out)


def set_room_context(db, user_id, room_id, note=None, active_topic=None, location=None):
    """Kemas kini nota, topik aktif dan lokasi ruangan; hanya medan yang diberi diubah. `location` ialah (negeri, daerah) atau (None, None)
    untuk mengosongkan. Forbidden jika bukan milik pengguna."""
    sets, vals = [], []
    for nama, nilai, had in (("note", note, MAX_NOTE), ("active_topic", active_topic, MAX_TOPIK)):
        if nilai is not None:
            if not isinstance(nilai, str) or len(nilai) > had:
                raise ValueError("%s mesti teks tidak lebih %d aksara" % (nama, had))
            sets.append("%s=?" % nama)
            vals.append(nilai)
    if location is not None:
        negeri, daerah = _lokasi(location)
        sets += ["location_state=?", "location_district=?"]
        vals += [negeri, daerah]
    if not sets:
        raise ValueError("tiada medan untuk dikemas kini")
    cur = db.execute("UPDATE rooms SET %s WHERE id=? AND user_id=?" % ", ".join(sets), tuple(vals) + (str(room_id), user_id))
    if cur.rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def get_room_context(db, user_id, room_id):
    check_room(db, user_id, room_id)
    r = db.one("SELECT note, active_topic, location_state, location_district FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
    return {"note": r["note"], "active_topic": r["active_topic"], "location": (r["location_state"], r["location_district"])}


def set_room_capital(db, user_id, room_id, amount):
    """Simpan modal yang pengguna sebut dalam ruangan ini (RM, nombor bulat), disulitkan dengan Fernet seperti teks mesej (`app/sulit.py`).
    Hanya hidup dalam ruangan: tidak masuk profil atau ingatan akaun (Faz setuju 2026-12-22). `None` mengosongkan. Forbidden jika bukan milik pengguna."""
    if amount is not None and (isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0):
        raise ValueError("modal mesti nombor bulat positif atau None")
    token = None if amount is None else sulit.encrypt(str(amount))
    cur = db.execute("UPDATE rooms SET user_capital=? WHERE id=? AND user_id=?", (token, str(room_id), user_id))
    if cur.rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def get_room_capital(db, user_id, room_id):
    """Modal ruangan (int) atau None jika belum disebut. Forbidden jika bukan milik pengguna."""
    check_room(db, user_id, room_id)
    r = db.one("SELECT user_capital FROM rooms WHERE id=? AND user_id=?", (str(room_id), user_id))
    return None if r is None or r["user_capital"] is None else int(sulit.decrypt(r["user_capital"]))


def nilai(db, user_id, message_id, membantu, now):
    """Penilaian pengguna atas satu jawapan (dokumen 8 bahagian 3.1): True suka, False tidak suka, None membuang penilaian. 403 jika bukan miliknya.
    Pulang (penilaian lama, soalan yang dijawab) untuk kiraan corak; soalan itu tidak disimpan di tempat lain."""
    m = db.one("SELECT m.id, m.role, m.room_id, m.rowid AS n FROM messages m JOIN rooms r ON r.id=m.room_id WHERE m.id=? AND r.user_id=?", (str(message_id), user_id))
    if not m or m["role"] != "assistant":
        raise Forbidden("bukan milik pengguna ini")
    f = db.one("SELECT helpful FROM feedback WHERE message_id=?", (m["id"],))
    s = db.one("SELECT text FROM messages WHERE room_id=? AND role='user' AND rowid<? ORDER BY rowid DESC LIMIT 1", (m["room_id"], m["n"]))
    if membantu is None:
        db.execute("DELETE FROM feedback WHERE message_id=?", (m["id"],))
    else:
        db.execute("INSERT INTO feedback (message_id, helpful, created_at) VALUES (?,?,?) ON CONFLICT(message_id) DO UPDATE SET helpful=excluded.helpful, created_at=excluded.created_at",
                   (m["id"], int(membantu), iso(now)))
    return (None if f is None else bool(f["helpful"])), (sulit.decrypt(s["text"]) if s else "")


def penilaian(db, user_id, room_id):
    """{id mesej: True atau False} bagi jawapan yang sudah dinilai dalam satu ruangan."""
    check_room(db, user_id, room_id)
    return {r["message_id"]: bool(r["helpful"]) for r in db.all("SELECT f.message_id, f.helpful FROM feedback f JOIN messages m ON m.id=f.message_id WHERE m.room_id=?", (str(room_id),))}
