"""Laporan projek (peringkat 4 tanpa model; Faz setuju 2026-12-24). Pengguna memilih Hasil dalam satu projek dan KOD menyusunnya menjadi satu laporan:
isi Hasil seperti asal, perkara yang pengguna tulis sendiri sebagai belum diputuskan, dan senarai sumber. Tiada panggilan model dan tiada kuota.
Laporan ialah salinan: teks dan angka tidak diubah (peraturan 2) dan kekal walaupun Hasil asalnya dipadam, tetapi dipadam bersama projek.
Setiap fungsi menapis `user_id`; milik orang lain dan yang tidak wujud mendapat 403 yang sama. Tajuk dan isi disulitkan.
Blok yang ditulis agent (ringkasan, risiko, pelan kerja) dan pautan kongsi belum dibina: menunggu model sebenar dan semakan peguam."""
import json, uuid
from . import catatan, profil, projek, sulit
from .access import Forbidden
from .cipta import NAMPAK
from .db import iso

HAD_LAPORAN = 20  # bagi setiap projek (Faz setuju 2026-12-24)
MAKS_TAJUK = 80
MAKS_TERBUKA = 500


def _sumber(blok):
    """Sumber unik daripada semua angka, mengikut susunan muncul. Tiada sumber ditambah oleh kod."""
    out = []
    for b in blok:
        for f in b["figures"]:
            s = {k: f.get(k) for k in ("source", "source_url", "data_year_month")}
            if s["source"] and s not in out:
                out.append(s)
    return out


def cipta(db, user_id, project_id, tajuk, result_ids, terbuka, now):
    pid = projek.semak(db, user_id, project_id)["id"]
    t = profil.bersih_teks(tajuk, MAKS_TAJUK, "Tajuk laporan")
    if t is None:
        raise profil.ButiranError("Tajuk laporan tidak boleh kosong.")
    terbuka = profil.bersih_teks(terbuka, MAKS_TERBUKA, "Perkara belum diputuskan", baris=True) or ""
    if catatan.PERIBADI.search(t) or catatan.PERIBADI.search(terbuka):  # peraturan 5
        raise profil.ButiranError(catatan.MSG_PERIBADI)
    if not isinstance(result_ids, list) or not result_ids or not all(isinstance(i, str) for i in result_ids):
        raise profil.ButiranError("Pilih sekurang-kurangnya satu Hasil.")
    with db.transaction():
        blok = []
        for hid in dict.fromkeys(result_ids):
            h = projek.hasil(db, user_id, hid)
            if h["project_id"] != pid:
                raise Forbidden("bukan dalam projek ini")
            blok.append(dict({k: h[k] for k in ("title", "text", "figures", "answered_at")}, missing=[b for b in h.get("work", []) if b["k"] in ("tiada", "kawasan", "andaian") + NAMPAK]))  # kertas tiada panel: data yang tiada dicetak terus
        if db.one("SELECT COUNT(*) AS n FROM reports WHERE project_id=?", (pid,))["n"] >= HAD_LAPORAN:
            raise profil.ButiranError("Projek ini sudah ada %d laporan. Padam yang lama dahulu." % HAD_LAPORAN)
        lid = uuid.uuid4().hex
        isi = json.dumps({"blocks": blok, "open_items": terbuka, "sources": _sumber(blok)}, ensure_ascii=False)
        db.execute("INSERT INTO reports (id, user_id, project_id, title, body_enc, created_at) VALUES (?,?,?,?,?,?)",
                   (lid, user_id, pid, sulit.encrypt(t), sulit.encrypt(isi), iso(now)))
    return lid


def senarai(db, user_id):
    """Semua laporan pengguna, terbaharu dahulu, dengan nama projeknya."""
    return [{"id": r["id"], "title": sulit.decrypt(r["title"]), "project": sulit.decrypt(r["name"]), "created_at": r["created_at"]} for r in db.all(
        "SELECT l.id, l.title, l.created_at, p.name FROM reports l JOIN projects p ON p.id=l.project_id WHERE l.user_id=? ORDER BY l.created_at DESC, l.rowid DESC", (user_id,))]


def buka(db, user_id, report_id):
    r = db.one("SELECT l.*, p.name FROM reports l JOIN projects p ON p.id=l.project_id WHERE l.id=? AND l.user_id=?", (str(report_id), user_id))
    if not r:
        raise Forbidden("bukan milik pengguna ini")
    return dict(json.loads(sulit.decrypt(r["body_enc"])), id=r["id"], title=sulit.decrypt(r["title"]), project=sulit.decrypt(r["name"]), project_id=r["project_id"], created_at=r["created_at"])


def padam(db, user_id, report_id):
    if db.execute("DELETE FROM reports WHERE id=? AND user_id=?", (str(report_id), user_id)).rowcount != 1:
        raise Forbidden("bukan milik pengguna ini")
