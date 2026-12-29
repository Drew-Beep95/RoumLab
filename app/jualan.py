"""Catatan jualan sebenar (Faz 2026-12-27; langkah 6 dan 7, dokumen 13 bahagian 1b): apa yang pengguna sendiri beritahu tentang jualan yang sudah berlaku.
Ia dibandingkan dengan rancangannya oleh kod. Milik satu pengguna, disulitkan, dan boleh dilihat, diubah serta dipadam (peraturan 5); tiada data merentas pengguna."""
import datetime as dt, json, uuid
from decimal import Decimal
from . import profil, sulit
from .access import Forbidden
from .db import iso

HAD = 1000  # catatan bagi setiap pengguna (ANDAIAN)
MAKS_NOMBOR = Decimal("10000000")
MEDAN = ("units", "sales", "spend", "plan")
SEMUA = object()


def _nombor(v, label, wajib=False):
    if v is None or v == "":
        if wajib:
            raise profil.ButiranError("%s tidak boleh kosong." % label)
        return None
    try:
        n = Decimal(str(v).replace(",", "").strip())
    except ArithmeticError:
        raise profil.ButiranError("%s mesti nombor." % label)
    if not n.is_finite() or not 0 <= n <= MAKS_NOMBOR:
        raise profil.ButiranError("%s mesti nombor antara 0 dan 10,000,000." % label)
    return str(n.normalize().quantize(Decimal(1)) if n == n.to_integral_value() else n.quantize(Decimal("0.01")))


def bersih(rekod, hari):
    """Sahkan satu catatan. `hari` ialah tarikh hari ini di Malaysia; jualan akan datang ditolak kerana ia ramalan, bukan jualan."""
    try:
        t = dt.date.fromisoformat(str(rekod.get("date") or hari))
    except ValueError:
        raise profil.ButiranError("Tarikh tidak sah.")
    if not hari - dt.timedelta(days=730) <= t <= hari:
        raise profil.ButiranError("Tarikh mesti hari ini atau sebelumnya.")
    barang = profil.bersih_teks(rekod.get("item"), 80, "Barang")
    if not barang:
        raise profil.ButiranError("Barang tidak boleh kosong.")
    return {"date": t.isoformat(), "item": barang, "units": _nombor(rekod.get("units"), "Bilangan terjual", True), "sales": _nombor(rekod.get("sales"), "Jumlah jualan"),
            "spend": _nombor(rekod.get("spend"), "Belanja"), "plan": _nombor(rekod.get("plan"), "Rancangan")}


def penuh(db, user_id):
    return db.one("SELECT COUNT(*) AS n FROM sales WHERE user_id=?", (user_id,))["n"] >= HAD


def simpan(db, user_id, project_id, message_id, rekod, now):
    """`rekod` daripada `bersih`. `message_id`: jawapan yang mencatatnya, supaya catatan itu diganti apabila soalannya diubah."""
    jid = uuid.uuid4().hex
    isi = {k: v for k, v in rekod.items() if k != "date"}
    db.execute("INSERT INTO sales (id, user_id, project_id, message_id, sold_on, body_enc, created_at) VALUES (?,?,?,?,?,?,?)",
               (jid, user_id, project_id, message_id, rekod["date"], sulit.encrypt(json.dumps(isi, ensure_ascii=False)), iso(now)))
    return jid


def senarai(db, user_id, project_id=SEMUA, tanpa=None, room_id=None):
    """Catatan terbaharu dahulu. `project_id` None ialah catatan tanpa projek; `room_id` mengehadkannya kepada yang dicatat dalam ruangan itu (memori setiap ruangan, Faz 2026-12-27); `tanpa` ialah id jawapan yang sedang diganti."""
    syarat, nilai = "user_id=?", [user_id]
    if project_id is not SEMUA:
        syarat += " AND project_id IS ?"
        nilai.append(project_id)
    if room_id is not None:
        syarat += " AND message_id IN (SELECT id FROM messages WHERE room_id=?)"
        nilai.append(str(room_id))
    return [dict(json.loads(sulit.decrypt(r["body_enc"])), id=r["id"], date=r["sold_on"], project_id=r["project_id"]) for r in
            db.all("SELECT * FROM sales WHERE %s ORDER BY sold_on DESC, created_at DESC, rowid DESC" % syarat, tuple(nilai)) if not tanpa or r["message_id"] != tanpa]


def ubah(db, user_id, jid, rekod, hari):
    r = bersih(rekod, hari)
    isi = sulit.encrypt(json.dumps({k: v for k, v in r.items() if k != "date"}, ensure_ascii=False))
    if db.execute("UPDATE sales SET sold_on=?, body_enc=? WHERE id=? AND user_id=?", (r["date"], isi, str(jid), user_id)).rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def padam(db, user_id, jid):
    if db.execute("DELETE FROM sales WHERE id=? AND user_id=?", (str(jid), user_id)).rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")


def banding(rekod):
    """Jumlah dan purata sebenar berbanding rancangan, mengikut barang. Semuanya dikira di sini, bukan oleh model."""
    out = []
    for barang in dict.fromkeys(r["item"].casefold() for r in rekod):
        satu = [r for r in rekod if r["item"].casefold() == barang]
        n = lambda k: [Decimal(r[k]) for r in satu if r.get(k) is not None]
        hari, unit = len({r["date"] for r in satu}), sum(n("units"))
        b = {"barang": satu[0]["item"], "hari_dicatat": hari, "jumlah_terjual": unit, "purata_sehari": (unit / hari).quantize(Decimal("0.1"))}
        if n("sales"):
            b["jumlah_jualan_rm"] = sum(n("sales"))
        if n("spend"):
            b["jumlah_belanja_rm"] = sum(n("spend"))
        if len(n("sales")) == len(satu) == len(n("spend")):  # baki hanya bermakna jika kedua-dua angka ada bagi setiap hari
            b["jualan_tolak_belanja_rm"] = b["jumlah_jualan_rm"] - b["jumlah_belanja_rm"]
        rancang = next((Decimal(r["plan"]) for r in satu if r.get("plan")), None)
        if rancang:
            b["rancangan_sehari"] = rancang
            b["peratus_rancangan"] = (b["purata_sehari"] / rancang * 100).quantize(Decimal(1))
        out.append(b)
    return out
