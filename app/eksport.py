"""Muat turun data saya (Faz setuju 2026-12-24): semua yang disimpan tentang SATU akaun, sebagai bahagian dan baris teks yang skrin tulis ke fail.
Setiap bacaan menapis `user_id` melalui modul sedia ada. Tidak disertakan: hash kata laluan, rahsia 2FA, hash kod pemulihan dan token sesi, kerana ia rahsia keselamatan.
Tajuk dan label ialah ayat tetap dalam `web/src/en.json`; nilai ialah kata pengguna atau jawapan agent dan tidak diterjemah."""
from . import access, auth, catatan, ingatan, jualan, laporan, messages, pilih_lokasi, profil, projek
from .db import iso
from .kb import KUMPULAN_NAMES

LABEL_BUTIRAN = {"purpose": "Status", "product": "Apa yang dijual atau diminati", "state": "Negeri", "district": "Daerah", "industry": "Industri", "business_name": "Nama bisnes",
                 "channels": "Saluran jualan", "goal": "Matlamat", "entity_type": "Jenis entiti", "ssm_number": "Nombor SSM (tidak disahkan)",
                 "capital_range": "Julat modal", "capital": "Modal (RM)", "needs": "Apa yang diperlukan", "skills": "Kebolehan", "assets": "Apa yang sudah ada", "helpers": "Siapa yang membantu", "hours": "Jam seminggu"}
PILIHAN = {"purpose": profil.TUJUAN, "entity_type": profil.ENTITI, "channels": profil.SALURAN, "industry": KUMPULAN_NAMES, "capital_range": profil.MODAL, "helpers": profil.BANTUAN}
SETUJU = {"privasi": "Dasar Privasi", "simpan_perbualan": "Simpanan perbualan", "terma": "Terma Penggunaan", "audit": "Semakan kualiti", "memori": "Memori agent"}
TAJUK = ("Akaun", "Persetujuan", "Titik mula saya", "Memori agent", "Projek", "Hasil", "Laporan", "Catatan jualan", "Ruangan", "Tarikh ruangan yang sudah dipadam")
LAIN = ("Emel", "Nama pengguna", "ID sokongan", "Tarikh daftar", "Emel disahkan", "Terakhir aktif", "Pengesahan dua faktor (2FA)", "Hidup", "Mati", "Diberi", "Ditarik balik",
        "Kawasan terakhir", "Ringkasan ruangan", "Soalan", "Jawapan", "Tarikh", "Projek", "Perkara belum diputuskan", "Modal yang disebut", "Lokasi ruangan",
        "Versi notis", "Disimpan", "Cadangan soalan", "Disemat", "Ya", "Barang", "Terjual", "Jumlah jualan (RM)", "Belanja (RM)", "Rancangan sehari", "Penilaian anda", "Membantu", "Tidak membantu")


def _angka(figs):
    return ["%s (%s)" % (f["value"], ", ".join(x for x in (f["source"], f.get("source_url"), f["data_year_month"] or "tarikh data tiada", f["status_label"]) if x)) for f in figs or []]


def _sampingan(work):
    """Isi panel langkah kerja sebagai teks, supaya tiada data disimpan yang tertinggal daripada fail."""
    out = []
    for b in work or []:
        if b["k"] == "catatan":
            out.append("%s: %s" % (b["label"], b["v"]))
        elif b["k"] == "lama":
            out += ["%s: %s" % (b["item"], x) for x in _angka([b["f"]])]
        else:
            t = b["t"]
            for i, a in enumerate(b["a"]):
                t = t.replace("{%d}" % i, str(a))
            out.append("Tiada data: " + t if b["k"] == "tiada" and b["t"] == "{0}" else t)
    return "\n".join(out)


def _jawapan(teks, figs, work, ringkas=False):
    work = [w for w in work or [] if not (ringkas and w.get("k") in ("fikir", "langkah", "ujian", "cara", "mod"))]  # fail untuk dibaca atau dikongsi: sumber dan andaian kekal; langkah kerja, model dan kos tidak
    return "\n".join([teks] + _angka(figs) + ([_sampingan(work)] if work else []))


def _hasil(db, user_id, p, ringkas=False):
    out = []
    for h in projek.buka(db, user_id, p["id"])["results"]:
        x = projek.hasil(db, user_id, h["id"])
        out += [["Projek", None if ringkas else p["name"]], ["Soalan", x["title"]], ["Tarikh", x["answered_at"]], ["Jawapan", _jawapan(x["text"], x["figures"], x.get("work"), ringkas)], ["Disimpan", x["created_at"]], []]
    return out


def _jualan(rekod, nama_projek):
    out = []
    for r in rekod:
        out += [["Tarikh", r["date"]], ["Projek", nama_projek.get(r["project_id"])], ["Barang", r["item"]], ["Terjual", r["units"]], ["Jumlah jualan (RM)", r.get("sales")], ["Belanja (RM)", r.get("spend")], ["Rancangan sehari", r.get("plan")], []]
    return out


def _satu_ruangan(db, user_id, r, nama_projek, ringkas=False):
    modal = messages.get_room_capital(db, user_id, r["id"])
    out = [["Ruangan", r["title"]], ["Tarikh", r["created_at"]], ["Lokasi ruangan", ", ".join(x for x in reversed(messages.get_room_context(db, user_id, r["id"])["location"]) if x)],
           ["Projek", nama_projek.get(r["project_id"])], ["Disemat", "Ya" if r["pinned"] and not ringkas else None], ["Modal yang disebut", "RM%d" % modal if modal else None]]
    dinilai = messages.penilaian(db, user_id, r["id"])
    for m in messages.list_messages(db, user_id, r["id"]):
        out += [["Tarikh", None if ringkas and m["role"] == "user" else m["created_at"]], ["Soalan", m["text"]] if m["role"] == "user" else ["Jawapan", _jawapan(m["text"], m["figures"], m["work"], ringkas)],
                ["Cadangan soalan", None if ringkas else "; ".join(m["suggested_questions"] or [])], ["Penilaian anda", {True: "Membantu", False: "Tidak membantu"}.get(dinilai.get(m["id"]))]]
    return out + [[]]


def _fail(tajuk, now, bahagian):
    return {"title": tajuk, "created_at": iso(now), "sections": [{"title": t, "items": [i for i in items if not i or i[1]]} for t, items in bahagian if items]}


def ruangan(db, user_id, room_id, now):
    """Satu sembang untuk dimuat turun (Faz 2026-12-27)."""
    access.check_room(db, user_id, room_id)
    r = next(x for x in access.list_rooms(db, user_id) if x["id"] == str(room_id))
    return _fail(r["title"], now, [("Ruangan", _satu_ruangan(db, user_id, r, {p["id"]: p["name"] for p in projek.senarai(db, user_id)}, True))])


def projek_penuh(db, user_id, project_id, now):
    """Satu projek dalam satu fail: Hasil, catatan jualan dan semua sembangnya."""
    p = projek.buka(db, user_id, project_id)
    nama = {p["id"]: p["name"]}
    return _fail(p["name"], now, [("Hasil", _hasil(db, user_id, p, True)), ("Catatan jualan", _jualan(jualan.senarai(db, user_id, p["id"]), nama)),
                                  ("Ruangan", [b for r in p["rooms"] for b in _satu_ruangan(db, user_id, r, {}, True)])])


def kumpul(db, user_id):
    """Senarai bahagian {"title", "items": [[label, nilai], ...]}; satu item kosong [] memisahkan rekod."""
    u = db.one("SELECT * FROM users WHERE id=?", (user_id,))
    akaun = [["Emel", u["email"]], ["Nama pengguna", u["display_name"]], ["ID sokongan", auth.format_support_id(u["support_id"])], ["Tarikh daftar", u["created_at"]],
             ["Emel disahkan", u["verified_at"]], ["Terakhir aktif", u["last_active_at"]], ["Pengesahan dua faktor (2FA)", "Hidup" if u["totp_enabled_at"] else "Mati"]]
    setuju = []
    for c in db.all("SELECT kind, notice_version, given_at, withdrawn_at FROM consents WHERE user_id=? ORDER BY given_at, kind", (user_id,)):
        setuju += [["Persetujuan", SETUJU.get(c["kind"], c["kind"])], ["Diberi", c["given_at"]], ["Ditarik balik", c["withdrawn_at"]], ["Versi notis", c["notice_version"]], []]
    b = profil.butiran(db, user_id)
    butiran = [[label, PILIHAN.get(k, {}).get(b[k], b[k])] for k, label in LABEL_BUTIRAN.items()]
    memori = [[n["label"], n["text"]] for n in catatan.senarai(db, user_id)]
    k = pilih_lokasi.baca_ingatan(db, user_id)
    memori += [["Kawasan terakhir", ", ".join(x for x in (k[1], k[0]) if x)]] if k else []
    memori += [["Ringkasan ruangan", r["teks"]] for r in ingatan.semua(db, user_id)]
    semua_projek = projek.senarai(db, user_id)
    hasil = []
    for p in semua_projek:
        hasil += _hasil(db, user_id, p)
    lapor = []
    for l in laporan.senarai(db, user_id):
        x = laporan.buka(db, user_id, l["id"])
        lapor += [["Laporan", x["title"]], ["Projek", x["project"]], ["Tarikh", x["created_at"]]]
        for blok in x["blocks"]:
            lapor += [["Soalan", blok["title"]], ["Tarikh", blok["answered_at"]], ["Jawapan", _jawapan(blok["text"], blok["figures"], blok.get("missing"))]]
        lapor += [["Perkara belum diputuskan", x["open_items"]], []]
    ruang, nama_projek = [], {p["id"]: p["name"] for p in semua_projek}
    for r in access.list_rooms(db, user_id):
        ruang += _satu_ruangan(db, user_id, r, nama_projek)
    dipadam = [["Tarikh", r["created_at"]] for r in db.all("SELECT created_at FROM deleted_rooms WHERE user_id=? ORDER BY created_at", (user_id,))]
    isi = (akaun, setuju, butiran, memori, [["Projek", p["name"]] for p in semua_projek], hasil, lapor, _jualan(jualan.senarai(db, user_id), nama_projek), ruang, dipadam)
    return [{"title": t, "items": [i for i in items if not i or i[1]]} for t, items in zip(TAJUK, isi)]
