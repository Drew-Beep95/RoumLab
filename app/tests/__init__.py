"""Ujian aplikasi. Kunci penyulitan mesej untuk ujian sahaja (dijana baharu setiap larian, bukan rahsia): saluran soalan menyimpan mesej disulitkan
melalui `gate.settle`, jadi setiap ujian yang memanggil `channel.answer` memerlukan `MESSAGES_KEY`. Ujian kunci tiada (test_messages) membuangnya sendiri."""
import os

from app import sulit

os.environ.setdefault(sulit.KEY_ENV, sulit.generate_key())
