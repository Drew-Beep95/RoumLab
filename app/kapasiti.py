"""Kiraan kapasiti: jumlah pengguna berdaftar yang aktif, tanpa identiti (Faz setuju 2026-12-22).
Hanya bilangan dikembalikan, diambil daripada jadual `messages` dan `rooms` yang sedia ada: tiada jadual baharu, tiada pengecam, tiada ID pengguna dalam keluaran.
Pengguna aktif sehari ialah bilangan pengguna berbeza yang menghantar sekurang-kurangnya satu soalan pada hari itu (tarikh UTC daripada `created_at`).
Ini membantu menilai bila pelayan perlu dibesarkan; had sebenar yang sampai dahulu ialah bajet token (dokumen 8 bahagian 1)."""
import datetime as dt


def aktif_sehari(db, tarikh):
    """Bilangan pengguna berbeza yang menghantar soalan pada `tarikh` (datetime.date)."""
    r = db.one("SELECT COUNT(DISTINCT r.user_id) AS n FROM messages m JOIN rooms r ON r.id = m.room_id "
               "WHERE m.role='user' AND substr(m.created_at, 1, 10) = ?", (tarikh.isoformat(),))
    return int(r["n"])


def ringkasan(db, hari_ini, hari=7):
    """{"harian": [(tarikh, bilangan), ...], "puncak": nombor, "mingguan_unik": nombor, "akaun": nombor} untuk `hari` hari terakhir. Bilangan sahaja."""
    senarai = [hari_ini - dt.timedelta(days=i) for i in range(hari - 1, -1, -1)]
    harian = [(d.isoformat(), aktif_sehari(db, d)) for d in senarai]
    mula = senarai[0].isoformat()
    mingguan = db.one("SELECT COUNT(DISTINCT r.user_id) AS n FROM messages m JOIN rooms r ON r.id = m.room_id "
                      "WHERE m.role='user' AND substr(m.created_at, 1, 10) >= ?", (mula,))["n"]
    akaun = db.one("SELECT COUNT(*) AS n FROM users")["n"]
    return {"harian": harian, "puncak": max(n for _, n in harian), "mingguan_unik": int(mingguan), "akaun": int(akaun)}
