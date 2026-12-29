"""Sambungan semakan kuota dan kos untuk saluran soalan (dokumen 8 bahagian 1; langkah 3 sudah dibina dalam `quota.py` dan `cost.py`).
`precheck` dijalankan SEBELUM sebarang panggilan model: jaring token ruangan (`quota.check_message`) kemudian kill switch kos
(`cost.decide`). `settle` dijalankan SELEPAS panggilan: kos setiap panggilan model dicatat dalam `daily_costs`, dan token semua panggilan bagi
satu soalan dicatat sebagai SATU mesej dalam ruangan (pengelas Haiku dan jawapan Haiku tidak dikira dua mesej).
Harga model datang daripada `cost.Pricing` (konfigurasi); jika harga belum ditetapkan, pencatatan ditolak dengan ValueError dan tiada angka direka."""
from . import carian, cost, jualan, messages, quota
from .access import Forbidden
from .error_handler import BudgetBlocked


def precheck(db, user_id, room_id, now, active_room=None, model="haiku", report=False):
    """Pulang `cost.Decision` untuk model yang diminta (lalai Haiku; laluan B meminta "sonnet" dengan `report` benar bagi laporan penuh,
    dan keputusan boleh diturunkan ke Haiku: `decision.model`, `decision.downgraded`). QuotaExceeded (429) atau BudgetBlocked (503)
    jika tidak dibenarkan.
    Ruangan aktif (ada mesej dalam 30 minit lepas) dikira daripada `rooms.last_message_at`; `active_room` True atau False
    menggantikan (override) pengiraan itu, None bermakna guna pengiraan."""
    quota.check_message(db, user_id, room_id)
    if active_room is None:
        active_room = quota.room_is_active(db, user_id, room_id, now)
    decision = cost.decide(db, now, model, report=report, active_room=active_room)
    if not decision.allow:
        raise BudgetBlocked(decision.level)
    return decision


def settle(db, user_id, room_id, now, calls, pricing, message=None):
    """Catat kos setiap panggilan model dan satu mesej ruangan. `calls` ialah senarai (model, token_input, token_output) atau dengan bilangan carian internet sebagai nilai keempat dan kos tepat (mikro-USD) sebagai nilai kelima.
    Pulang meter ruangan (peratus penuh dan amaran). Semua catatan kos dan penggunaan ruangan berlaku dalam SATU transaksi:
    jika satu langkah gagal, tiada catatan separuh jalan (rollback).
    `message` (pilihan, kamus `question`, `text`, `model`, `figures`, `suggested_questions`, dan lokasi: `location`, `location_source`, `room_location`) menyimpan soalan pengguna dan jawapan dalam jadual
    `messages` dalam transaksi yang sama. Jawapan itu membawa token semua panggilan dan `save_message` mengemas kini kaunter `rooms` SEKALI sahaja,
    jadi token dan mesej tidak dikira dua kali dan jumlah token dalam `messages` sama dengan `rooms.tokens_used`. `location` dan `location_source` ialah lokasi yang
    benar-benar dipakai oleh jawapan (kosong dan `none` bagi jawapan umum Malaysia); `room_location` (negeri, daerah), jika ada, menjadi lokasi ruangan
    dalam transaksi yang sama (tempat yang pengguna sebut kekal untuk soalan susulan). Jika penyimpanan gagal
    (contoh `MESSAGES_KEY` tiada), tiada apa-apa dicatat dan pemanggil boleh mencatat kos tanpa `message`."""
    calls = [(tuple(c) + (0,) * (4 - len(c)) + (None,))[:5] for c in calls]
    for model, tin, tout, cari, kos in calls:
        pricing.cost_micro(model, tin, tout, cari)  # semak harga ada dahulu (gagal awal tanpa menyentuh pangkalan)
    if not db.one("SELECT 1 FROM rooms WHERE id=?", (str(room_id),)):
        with db.transaction():  # ruangan atau akaun dipadam semasa model menjawab: duit sudah dibelanjakan, jadi kos tetap dicatat
            for model, tin, tout, cari, kos in calls:
                cost.record_call(db, now, model, tin, tout, pricing, cari, kos)
                if cari and db.one("SELECT 1 FROM users WHERE id=?", (user_id,)):
                    carian.catat(db, user_id, now, cari)
        exc = Forbidden("bukan milik pengguna ini")
        exc.dicatat = True
        raise exc
    total_in = total_out = 0
    with db.transaction():
        for model, tin, tout, cari, kos in calls:
            cost.record_call(db, now, model, tin, tout, pricing, cari, kos)
            if cari:
                carian.catat(db, user_id, now, cari)
            total_in += tin
            total_out += tout
        if message is None:
            return quota.record_usage(db, user_id, room_id, total_in, total_out, now)
        lama = messages.pasangan_akhir(db, user_id, room_id) if message.get("ganti") else None  # soalan terakhir diubah (Faz 2026-12-27)
        messages.save_message(db, user_id, room_id, "user", message["question"], now)
        baharu = messages.save_message(db, user_id, room_id, "assistant", message["text"], now, model=message.get("model"),
                              figures=message.get("figures"), suggested_questions=message.get("suggested_questions"),
                              location=message.get("location"), location_source=message.get("location_source"),
                              input_tokens=total_in, output_tokens=total_out, work=message.get("work"))
        for r in message.get("jualan") or ():
            jualan.simpan(db, user_id, db.one("SELECT project_id FROM rooms WHERE id=?", (str(room_id),))["project_id"], baharu, r, now)
        if lama and lama[0] == message["ganti"]:
            messages.buang_giliran(db, room_id, *lama, baharu)
        if message.get("room_location") is not None:  # lokasi ruangan berubah kerana pengguna menyebut satu tempat: kekal untuk soalan susulan
            messages.set_room_context(db, user_id, room_id, location=message["room_location"])
        return quota.room_meter(db, user_id, room_id)


def remaining(db, user_id, room_id, now):
    """Baki yang dipaparkan kepada pengguna (ruangan bulan ini dan peratus baki ruangan ini; token sebenar tidak didedahkan)."""
    q = quota.quota_status(db, user_id, now)
    pct = quota.room_meter(db, user_id, room_id)["usage_percent"]
    return {"rooms_remaining": q["rooms_remaining"], "room_percent_remaining": 100 - pct}
