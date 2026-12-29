"""Nilai had dan kos Fasa 1 untuk pengguna berdaftar. Sumber tunggal nilai ialah dokumen 8 bahagian 1 dan 6 (nilai permulaan,
boleh dilaras selepas ukuran kos sebenar); `app/tests/test_limits.py` membandingkan fail ini dengan jadual dokumen.
Pengguna awam (tanpa akaun) belum dibina kerana mod awam ditutup semasa beta; nilainya (3 ruangan, 4 mesej, 15,000 token) kekal dalam dokumen 8."""

BETA_USER_CAP = 50  # had akaun semasa beta tertutup (dokumen 2 dan dokumen 8 bahagian 6), dikira daripada akaun yang emelnya disahkan; None bermaksud tiada had
PRIVACY_NOTICE_VERSION = "draf-2026-12-26"  # notis privasi belum diterbitkan; tukar bila diterbitkan supaya persetujuan boleh dipadankan dengan versinya

# Kod jemputan beta (keputusan Faz 2026-12-23; `app/jemputan.py`). ANDAIAN belum disahkan Faz: 10 cubaan kod salah bagi setiap IP dalam satu jam
# (nilai permulaan) dan paling banyak 100 kod sekelompok; laraskan selepas beta bermula.
INVITE_WRONG_ATTEMPTS_PER_IP = 10
INVITE_ATTEMPT_WINDOW_SECONDS = 3600
INVITE_BATCH_MAX = 100

# Ruangan (dokumen 8 bahagian 6). Keputusan Faz 2026-12-21: 8 ruangan (slot) dalam 500,000 token sebulan; bahagian setiap ruangan
# ialah jumlah token dibahagi bilangan ruangan; tiada had bilangan mesej. Nilai permulaan untuk mengkaji harga selepas penggunaan sebenar diukur.
REGISTERED_ROOMS_PER_MONTH = 8  # bulan kalendar waktu Malaysia (reset 00:00 pada hari pertama)
MONTHLY_TOKENS_PER_ACCOUNT = 500000  # jumlah input dan output semua ruangan bulan itu
TOKENS_PER_REGISTERED_ROOM = MONTHLY_TOKENS_PER_ACCOUNT // REGISTERED_ROOMS_PER_MONTH  # 62,500: jaring kos satu ruangan
# Perbualan terakhir yang dihantar bersama soalan (Faz setuju 2026-12-24). ANDAIAN belum diukur: (bilangan mesej, aksara setiap mesej, jumlah aksara).
PERBUALAN_KERJA = (6, 3000, 8000)  # kerja dibaiki berulang kali, jadi draf penuh diperlukan
PERBUALAN_FAKTA = (4, 500, 2000)
MAX_CLARIFY_PER_ROOM = 2  # soalan penjelasan soalan pengiraan dalam satu ruangan (keputusan 2026-10-01, dokumen 9 bahagian 3 dan dokumen 1)
MAX_TOKENS_ANSWER = 2000  # had panjang satu jawapan (output sahaja)
MAX_TOKENS_REPORT = 5000  # ANDAIAN belum diputuskan: had output laporan penuh, mengikut andaian kos dokumen 8 (diukur semasa ujian)
MAX_TOKENS_EXTRACT = 300  # ANDAIAN belum diukur: ekstraksi input unjuran (JSON kecil)
# ANDAIAN belum diukur: topik pengiraan dengan banyak input (penyata berpaut, aliran tunai, kunci kira-kira, ramalan; sehingga dua puluh empat medan)
# memerlukan JSON lebih panjang. Had ialah EXTRACT_TOKENS_BASE tambah EXTRACT_TOKENS_PER_FIELD darab bilangan medan, tetapi tidak kurang daripada
# MAX_TOKENS_EXTRACT, jadi sembilan topik mudah kekal pada 300. Ukur token sebenar sebelum pelancaran dan laraskan.
EXTRACT_TOKENS_BASE = 50
EXTRACT_TOKENS_PER_FIELD = 45
MAX_TOKENS_CLAIMS = 500  # ANDAIAN belum diukur: semakan dakwaan laporan penuh (senarai pendek)
MAX_TOKENS_SUMMARY = 300  # ANDAIAN belum diukur: ringkasan ruangan 3 hingga 5 baris (Memory Agent)
ROOM_METER_WARNING_PERCENT = 80  # juga ambang agent menawarkan ruangan baharu (ruangan hampir penuh)

# Panggilan model dan input (dokumen 8 bahagian 6 dan 8.2)
API_RETRY_COUNT = 1  # cuba semula sekali
API_CALL_TIMEOUT_SECONDS = 60
MAX_INPUT_LENGTH_CHARS = 2000
# ANDAIAN belum diukur: anggaran token input daripada panjang prompt (aksara dibahagi 4), dipakai hanya bila panggilan model tamat masa
# dan tiada angka token sebenar. Gantikan dengan ukuran sebenar selepas ujian kos.
CHARS_PER_TOKEN_ESTIMATE = 4

# Carian internet (Faz setuju 2026-12-25; dokumen 7 bahagian 3.10). ANDAIAN belum diukur: 50 akaun x 30 carian ialah kira-kira USD 15 sebulan daripada bajet.
WEB_SEARCHES_PER_QUESTION = 3
WEB_SEARCHES_PER_ACCOUNT_MONTH = 30
WEB_TIMEOUT_SECONDS = 90  # carian mengambil masa lebih lama daripada jawapan biasa
WEB_STALE_DAYS_WEATHER = 3  # ramalan cuaca lebih lama daripada ini ditanda Lapuk
WEB_STALE_DAYS = 365  # laman lebih lama daripada ini ditanda Lapuk (had 12 bulan bagi teks KB)

# Unjuran dan perbandingan (dokumen 8 bahagian 6; dokumen 7 kemahiran 9 dan 11)
SCENARIO_MULTIPLIER_CONSERVATIVE = "0.7"  # teks supaya tepat (Decimal)
SCENARIO_MULTIPLIER_OPTIMISTIC = "1.3"
# ANDAIAN belum disahkan Faz: bilangan minimum medan sepunya (daripada 7) yang kedua-dua industri ada data sebelum perbandingan dijawab.
COMPARE_MIN_COMMON_FIELDS = 3

# Ramalan berbilang tempoh (dokumen 7 "Spesifikasi format dan pustaka pengiraan"). ANDAIAN reka bentuk belum disahkan Faz: 12 tempoh
# cukup untuk setahun bulanan atau dua belas tahun, dan lebih daripada itu andaian tetap setiap tempoh makin tidak bermakna serta jadual
# sembang terlalu lebar. Faz boleh melaraskannya; ujian membaca pemalar ini.
MAX_FORECAST_PERIODS = 12

# Kos dan kill switch (dokumen 8 bahagian 1 dan 6)
CLAUDE_MONTHLY_BUDGET_USD = 100
WARNING_THRESHOLD_PCT = 60
ALL_HAIKU_THRESHOLD_PCT = 80
BLOCK_NEW_THRESHOLD_PCT = 100  # dokumen: block_new_public_threshold
KILL_SWITCH_HARD_CEILING_PCT = 110
SONNET_DAILY_COST_LIMIT_USD = "1.30"  # teks supaya tepat; semua panggilan Sonnet dikira
ACTIVE_ROOM_WINDOW_MINUTES = 30

MALAYSIA_UTC_OFFSET_HOURS = 8
MICRO = 1000000  # kos disimpan sebagai mikro-USD (integer) supaya perbandingan ambang tepat
