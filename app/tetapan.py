"""Suis yang admin boleh tukar semasa pelayan berjalan (jadual `settings`). Suis yang belum pernah ditetapkan ialah mati."""

INVITE_REQUIRED = "invite_code_required"  # Faz 2026-12-23: lalai mati, daftar terus sehingga had beta
STOP_AI = "stop_ai"  # henti kecemasan: tiada panggilan model
WEB_SEARCH = "web_search"  # carian internet agent (Faz 2026-12-25): lalai mati, dihidupkan selepas Claude disambung
LEARNING = "learning"  # belajar daripada data pengguna tanpa identiti (Faz 2026-12-27): lalai mati sehingga peguam setuju
TIADA_MALAM = "no_night_test"  # ujian automatik setiap malam (Faz 2026-12-27): lalai mati bermaksud ujian malam berjalan
FLAGS = (INVITE_REQUIRED, STOP_AI, WEB_SEARCH, LEARNING, TIADA_MALAM)


def get_flag(db, name):
    row = db.one("SELECT value FROM settings WHERE key=?", (name,))
    return bool(row) and row["value"] == "1"


def set_flag(db, name, on):
    if name not in FLAGS or not isinstance(on, bool):
        raise ValueError("suis tidak sah")
    db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?,?)", (name, "1" if on else "0"))
