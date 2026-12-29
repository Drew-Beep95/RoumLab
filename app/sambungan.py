"""Pasang model pada saluran soalan: fungsi `jawab` dan `ringkas` yang diminta oleh `api.App` dan `uji_dalaman.Bilik`.
Model datang sebagai objek (`app/claude.py`, atau palsu dalam ujian), jadi fail ini tidak menyentuh rangkaian."""
from . import channel, ingatan


def pasang(claude, harga, records):
    def jawab(db, uid, rid, soalan, now, gambar=None, ganti=None):
        return channel.answer(db, uid, rid, soalan, now, records, claude.haiku, harga, claude.pengelas, sonnet=claude.sonnet, web=claude.web, minta_kuasa=claude.kuasa, gambar=gambar, ganti=ganti)

    def ringkas(db, uid, rid, now):
        return ingatan.tutup_ruangan(db, uid, rid, now, claude.haiku, harga)
    return jawab, ringkas
