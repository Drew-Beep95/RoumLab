# Marketing Tools 08: Teknikal C, Kuota, Akaun, API dan Keselamatan

Dokumen ini untuk developer.

## 1. Had penggunaan dan kaunter token (Fasa 1)

### Prinsip
- **Model ruangan (keputusan Faz 2026-12-21):** pengguna berdaftar ada **8 ruangan sebulan dalam 500,000 token sebulan** (bahagian setiap ruangan 62,500 token). Ini nilai permulaan untuk mengkaji harga selepas penggunaan sebenar diukur. Tiada had bilangan mesej; ruangan ditutup hanya bila bahagian token habis. Setiap ruangan ialah satu slot perbualan (agent ruangan, dokumen 7 bahagian "Agent besar dan agent ruangan") yang boleh membincangkan banyak topik, bukan satu topik
- Papar baki kepada pengguna dalam bentuk ruangan ("3 daripada 8 ruangan bulan ini"), dan meter dalam ruangan menunjukkan berapa peratus ruangan itu sudah penuh. Pada 80% agent menawarkan ruangan baharu dan membawa nota ruangan itu. Token sebenar tidak dipaparkan (disahkan Faz 2026-10-02)
- Satu soalan/mesej Marketing Tools biasanya guna 5 hingga 8k token (andaian, belum diukur), dan sejarah ruangan membesarkan token setiap mesej susulan
- Semua nombor di bawah ialah nilai permulaan yang disahkan, laraskan selepas nampak kos purata sebenar per ruangan

### Had permulaan
| Jenis user | Ruangan / bulan | Jaring token per ruangan (nilai permulaan) | Model |
|---|---|---|---|
| Awam (tanpa akaun, ditutup semasa beta) | 3 sehari (dibuka semula selepas beta) | ~15,000 (dan ~4 mesej) | Haiku; Sonnet untuk laporan (dihadkan global) |
| Berdaftar (email) | 8 | 62,500 (500,000 sebulan dibahagi 8) | Haiku; Sonnet untuk laporan (dihadkan global) |
| Fasa 2 berbayar | Lebih tinggi | Ditetapkan kemudian | + Opus untuk analisis mendalam |

- Bulan ialah bulan kalendar waktu Malaysia: kuota reset 00:00 pada hari pertama setiap bulan (lalai Claude, belum disahkan Faz, mudah diundur). "Kredit mengikut tarikh daftar" ditangguh ke Fasa 2 bersama pembelian token. Had 5 ruangan sehari, 40 seminggu dan 8 mesej per ruangan sudah dibuang (2026-12-21)
- Laporan akhir projek (Faz 2026-12-23) ditulis oleh satu panggilan Sonnet daripada Hasil yang disimpan dalam folder projek, dan dikira 1 ruangan; angka datang daripada Hasil melalui penanda dan semakan Validation seperti laporan penuh, dan jika had Sonnet harian dicapai ia beralih ke Haiku. Laporan penuh 9 bahagian dijana dalam satu ruangan dan dikira 1 ruangan, dengan had token lebih tinggi (nilai permulaan; kos sebenar satu laporan perlu diukur)
- Penyimpanan ruangan: pengguna awam, ruangan kekal sehingga 00:00 waktu Malaysia kemudian dipadam; pengguna berdaftar, ruangan disimpan automatik (lihat bahagian 3). Salin atau muat turun tersedia untuk semua pengguna
- Had output per jawapan: `max_tokens` ~2,000 (laporan penuh lebih tinggi)
- **AMARAN KOS (andaian, belum diukur):** kos terburuk bagi seorang pengguna berdaftar ialah seluruh 500,000 token sebulan (8 ruangan penuh) dan tidak lebih, jadi had ini tidak boleh melebihi jumlah itu. Kasar sahaja: 500,000 token ≈ USD 0.10 (Haiku 5.5), USD 1 (Haiku 4.5) hingga USD 2 (Sonnet) sebulan bagi satu pengguna (Anggaran kerana campuran input dan output ialah andaian; harga model Rasmi, bahagian 7). Awam (ditutup semasa beta): 3 ruangan × 15k = 45k token ≈ USD 0.009 (Haiku 5.5), 0.09 (Haiku 4.5), 0.17 (Sonnet) per pengguna sehari. Bajet global USD 100 sebulan menentukan kos maksimum; penggunaan sebenar dijangka jauh lebih rendah daripada had penuh, dan had perlu dibincang semula berdasarkan data minggu pertama
- Pengguna awam: Haiku dan Sonnet sahaja. Opus hanya untuk pengguna syarikat; Fable ditutup
- Kuota ruangan reset pada 12 tengah malam waktu Malaysia pada hari pertama setiap bulan (pengguna awam: setiap hari)
- Pengguna boleh membuka semula ruangan lama sendiri dan melihat mesej penuh; membuka dan membaca tidak menggunakan kuota. Menyambung perbualan dalam ruangan lama memakai bahagian token ruangan itu yang tinggal. Agent tidak membaca ruangan lama sendiri; ia memakai nota ruangan hanya bila pengguna meminta (dokumen 7)
- Panggilan Haiku tambahan (ringkasan memori, semakan laporan) menambah kos kecil; ukur dan masukkan dalam laporan kos harian

### Cara Ia Berfungsi
1. Setiap respons Claude API pulangkan bilangan token (input + output). Marketing Tools catat.
2. Pengguna awam: kaunter disimpan dalam Redis (ruangan, mesej dan token hari itu). Pengguna berdaftar: kaunter dikira daripada jadual `rooms` (ruangan bulan itu dan token setiap ruangan).
3. Sebelum hantar mesej ke Claude, Marketing Tools semak baki ruangan dan had ruangan semasa. Kalau habis: mesej manusiawi, bagi awam "Kuota harian percuma anda dah habis. Cuba semula esok, atau daftar akaun untuk kuota lebih." dan bagi berdaftar "Kuota ruangan bulan ini sudah habis. Ia dikemas kini pada hari pertama bulan depan." Jangan tunjuk error.
4. Kaunter awam reset harian; kuota ruangan berdaftar reset bulanan.
5. Setiap panggilan yang sampai ke model dikira satu mesej kuota ruangan, termasuk bila output model rosak atau tidak lulus semakan (keputusan produk Faz, 2026-10-23); penolakan oleh kod tanpa memanggil model tidak dikira.

### Pengecaman User Awam
- Kuota awam berdasarkan IP dan peranti dengan TTL sehingga 00:00 waktu Malaysia dalam Redis; kandungan ruangan awam dipegang sementara dengan TTL yang sama; tiada akaun dan tiada simpanan kekal
- Kelemahan: boleh dielak (VPN, tukar peranti), kuota awam sengaja dikecilkan (3 ruangan) untuk mengehadkan kerugian
- Kuota lebih besar untuk akaun berdaftar juga menggalakkan pendaftaran (data pendaftaran disimpan di Malaysia, PDPA)
- Pendaftaran memerlukan pengesahan emel (pautan) sebelum kuota 8 ruangan sebulan aktif, untuk mengurangkan akaun palsu dan emel pakai buang; semua pengguna (Pengguna Baharu dan Pemilik Bisnes) layak

### Kill Switch Global
- **Bajet Claude API Fasa 1: USD 100 sebulan (kira-kira USD 3.30 sehari; dinaikkan daripada USD 30 untuk beta, belum diukur)**: bajet bulanan, bukan harian, supaya hari sibuk boleh ditampung oleh hari senyap; hosting dan storan dikira berasingan
- Pagar bertingkat oleh Cost Monitor Agent: 60% bajet (USD 60), amaran; 80% (USD 80), semua soalan ke Haiku dan laporan Sonnet dihadkan; 100% (USD 100), tiada panggilan Sonnet lagi; pengguna awam baharu ditolak dengan mesej manusiawi "Marketing Tools sedang sibuk, cuba lagi nanti"; pengguna berdaftar yang sedang dalam ruangan aktif (ada mesej dalam 30 minit lepas) dilayan dengan Haiku sahaja sehingga siling keras 110% (USD 110), kemudian semua dihentikan
- Had global Sonnet sehari dikira mengikut KOS, bukan bilangan laporan: SEMUA panggilan Sonnet (laporan, soalan banding berat, analisis mendalam, butang "Terangkan lebih lanjut") dicampur. Cadangan: kira-kira USD 1.20 hingga 1.80 sehari (setara 18 hingga 27 laporan pada USD 0.066, andaian belum diukur); lebih had → jawapan Haiku sahaja. Sonnet berharga kira-kira 2 kali Haiku 4.5 dan kira-kira 20 kali Haiku 5.5, jadi had kos lebih tepat daripada had bilangan
- Jangkaan kapasiti (dikira dengan harga Haiku 4.5; belum dikira semula untuk Haiku 5.5; andaian: purata 2 ruangan per pengguna awam sehari, tanpa caching): baki bajet selepas laporan Sonnet cukup untuk lebih kurang 50 hingga 100 ruangan awam Haiku sehari, iaitu 30 hingga 60 pengguna aktif sehari; sesuai untuk ujian awal, sempit jika Marketing Tools tiba-tiba laku. Prompt caching dan cache jawapan soalan lazim boleh meluaskan kapasiti
- Ini melindungi bajet jika Marketing Tools tiba-tiba viral
- Nota: had per user × ramai user boleh melebihi bajet bulanan jika semua guna penuh setiap hari, kill switch global yang menentukan kos maksimum, bukan had per user

### Cara Kurangkan Token Per Soalan
- Hantar hanya 2 hingga 3 chunk RAG paling relevan, bukan semua
- Haiku sebagai default untuk soalan ringkas (model routing sedia ada)
- Cache jawapan untuk soalan lazim (contoh "modal mula bisnes kuih raya")
- Ringkaskan sejarah sesi sebelum dihantar semula, bukan hantar semua mesej lama

### Data yang Perlu Dilog (untuk laraskan had)
- Purata token per soalan, mengikut model dan jenis soalan
- Peratus user yang cecah had harian
- Kos harian sebenar vs had global

---

## 2. Pendaftaran, akaun dan pengesahan emel

### 2.1 Jenis akses
| Jenis | Syarat | Ruangan |
|---|---|---|
| Awam | Tiada akaun; dikenali melalui IP dan peranti; ruangan kekal sehingga 00:00 waktu Malaysia | 3 sehari |
| Berdaftar | Akaun dengan emel yang telah disahkan; perbualan disimpan automatik | 8 sebulan |

Pengguna Baharu dan Pemilik Bisnes mendapat kuota yang sama; profil hanya menyesuaikan jawapan.

### 2.2 Aliran pendaftaran
1. Pengguna memasukkan emel, kata laluan dan nama pengguna (kod jemputan hanya jika suis `invite_code_required` dihidupkan) serta menandakan persetujuan Dasar Privasi (PDPA) dan persetujuan penyimpanan perbualan (daftar ringkas, Faz 2026-12-23; `register_user`). Satu jenis akaun untuk semua pengguna (Faz 2026-12-23): tiada pilihan jenis akaun dan tiada langkah wajib selepas log masuk pertama; pengguna terus ke skrin pembuka dan ruangan. Titik mula saya dan catatan agent dibina 2026-12-24, semua medan pilihan (dokumen 2 bahagian 4.9). Kotak pilihan memori agent semasa daftar (Faz 2026-12-24) meliputi catatan automatik agent; pilihan itu disimpan pada akaun dan boleh ditukar dalam Memori agent. Gaya jawapan laluan B sama untuk semua pengguna (dokumen 7 bahagian 3, prinsip komunikasi)
2. Sistem menghantar pautan pengesahan melalui emel; pautan tamat dalam 24 jam
3. Selepas pengguna mengklik pautan, akaun aktif (kemudian pengguna log masuk) dan kuota 8 ruangan sebulan berkuat kuasa; had beta disemak semula di sini, dan pautan tidak hangus jika beta penuh
4. Sebelum emel disahkan, akaun tiada akses ke sembang (mod awam ditutup semasa beta; keputusan Faz 2026-10-04)
5. Log masuk menggunakan emel dan kata laluan (keputusan Faz 2026-10-22, menggantikan pautan ajaib). Kata laluan disimpan sebagai hash sahaja, tidak pernah dalam bentuk mentah atau log. Log masuk ditolak sehingga emel disahkan, dan mesej kegagalan sama bagi emel tiada, kata laluan salah, emel belum disahkan dan akaun dinyahaktif. Pendaftaran, pengesahan emel, hantar semula pautan dan set semula kata laluan dibina 2026-12-21 dalam `app/auth.py` (emel ke Outbox sahaja; penghantar sebenar dan skrin belum dibina). Peraturan tambahan (OWASP Forgot Password dan Authentication Cheat Sheet, disemak 2026-12-21): pautan sekali guna dan tujuannya (`verify` atau `reset`) disemak supaya satu tujuan tidak boleh dipakai bagi tujuan lain; pautan baharu membatalkan pautan lama bagi tujuan yang sama; set semula berjaya mengesahkan emel (kecuali beta sudah penuh), menamatkan semua sesi, membatalkan semua pautan tertunggak dan menghantar pemberitahuan kepada pemilik; daftar, hantar semula dan set semula memberi jawapan yang sama tanpa mengira sama ada emel berdaftar (emel sedia ada dihantar pemberitahuan "anda sudah ada akaun"), dan lapisan web mesti menghantar emel selepas jawapan supaya masa jawapan tidak membezakan; pautan dibina daripada konfigurasi HTTPS, bukan pengepala Host, dan halaman set semula menghantar `Referrer-Policy: no-referrer` (untuk skrin kelak).

### 2.3 Pencegahan penyalahgunaan
- Satu akaun bagi satu emel
- Tolak domain emel pakai buang menggunakan senarai domain yang diselenggara
- Had pendaftaran bagi setiap IP sehari: 3 (nilai permulaan; laras semasa ujian; dibina 2026-12-21)

### 2.4 Takrif ruangan baharu dan susulan
- Ruangan baharu bermula hanya apabila pengguna menekan butang "Ruangan baharu" (atau menerima tawaran agent bila ruangan hampir penuh)
- Mesej dalam ruangan yang sama ialah susulan; tiada had bilangan mesej, hanya bahagian token ruangan
- Satu ruangan boleh membincangkan banyak topik (keputusan Faz 2026-12-21). Jika topik berubah, agent kekalkan topik aktif dan menyatakannya dalam jawapan bila tidak pasti; ia tidak memaksa ruangan baharu
- Ruangan berdaftar yang tidak aktif 120 minit ditutup dan ringkasannya disimpan. Menyambung pada hari yang sama dalam tetingkap 120 minit kekal ruangan sama; selepas itu pengguna menyambung dengan ringkasan sebagai konteks dan dikira ruangan baharu hanya jika pengguna menekan "Ruangan baharu". Pengguna awam: ruangan kekal sehingga 00:00 dan boleh diteruskan selagi token belum dicapai
- Apabila ruangan mencapai 80%, agent menawarkan "Ruangan baharu" dengan nota dibawa bersama; bila bahagian token habis, ruangan ditutup dan hanya boleh dibaca (menggunakan 1 ruangan daripada kuota bulanan bila ruangan baharu dibuka)

---

## 3. Penyimpanan ruangan dan memori

### 3.1 Pengguna berdaftar
Jadual dalam pangkalan data (AWS ap-southeast-5):
| Jadual | Medan |
|---|---|
| users | id (uuid, PK), support_id (ID sokongan, unik, 8 aksara rawak dipaparkan sebagai XXXX-XXXX daripada 32 aksara tanpa 0, O, 1, I; disimpan tanpa sengkang dan huruf besar, carian abaikan sengkang dan ruang, panjang boleh ditambah kemudian tanpa membatalkan ID lama; hanya untuk cari akaun, tidak memberi akses; keputusan Faz 2026-10-22, dibina 2026-12-21 dalam `app/auth.py`), email (unik), password_hash (hash scrypt sahaja, dibina 2026-12-21), display_name (nama pengguna) dan business_name (keputusan Faz 2026-12-21, dibina), tiada lajur jenis akaun kerana satu jenis sahaja (Faz 2026-12-23; lajur `account_type` dan `profile_completed_at` yang dibina 2026-12-22 dan 2026-12-23 dibuang), created_at, deactivated_at (dibina 2026-12-21; fungsi dalaman sahaja, belum didedahkan kepada pengguna atas arahan Faz), totp_secret_enc (rahsia TOTP disulitkan dengan Fernet, kosong jika 2FA tidak dihidupkan; dibina 2026-12-21), totp_enabled_at (tarikh 2FA aktif; rahsia yang belum disahkan tidak aktif), totp_last_step (nombor langkah kod terakhir yang diterima, supaya kod yang sama tidak dipakai dua kali; nombor sahaja), verified_at, last_active_at, last_industry, last_district, last_state (memori untuk semua pengguna berdaftar, termasuk Pengguna Baharu; hanya cadangan lalai, bukan lokasi bisnes; `last_state` dan `last_district` dibina 2026-12-21 dalam `users` dan diurus oleh `app/pilih_lokasi.py`: simpan, baca dan padam) |
| business_profiles | user_id (FK, unik), data_enc (JSON Titik mula saya, disulitkan; `app/profil.py`) |
| agent_notes | id, user_id (FK), room_id (dipadam bersama), kind (`tujuan`, `produk`, `matlamat`: satu setiap ruangan; `gaya`, `lain`: 20 setiap jenis), text_enc, shared, created_at, updated_at (`app/catatan.py`, 2026-12-24) |
| projects, saved_results, reports | projek, Hasil dan laporan; teks disulitkan (`app/db.py`, `app/projek.py`, `app/laporan.py`) |
| sales | catatan jualan, disulitkan (`app/jualan.py`) |
| consents | user_id (FK), kind (`privasi`, `simpan_perbualan`, `terma`, `audit` atau `memori`; tiga yang pertama wajib), notice_version, given_at, withdrawn_at (hanya `memori` boleh ditarik balik; ingatan dipadam) |
| settings | key, value (suis `invite_code_required`, `stop_ai` dan `web_search`; lalai mati) |
| deleted_rooms | user_id (FK), created_at (supaya padam ruangan tidak memulangkan kuota bulanan; dipadam bersama akaun) |
| invite_codes | id, code_hash (HMAC-SHA256 kod ternormal dengan subkunci daripada `MESSAGES_KEY`, unik; kod mentah tidak disimpan), label (label kelompok, bukan nama orang), status (`active`, `used` atau `revoked`), created_at, used_by_user_id (nullable), used_at (nullable), revoked_at (nullable) (satu kod untuk satu pendaftaran; dipakai hanya bila suis `invite_code_required` dihidupkan, lalai mati; dibina 2026-12-23 dalam `app/jemputan.py`: kod `XXXX-XXXX` dipulangkan sekali oleh `generate_batch`, `redeem` atom dalam transaksi `register_user`, mesej gagal sama bagi semua sebab, had 10 cubaan salah sejam bagi setiap IP dalam `limits.py`) |
| waitlist | dibatalkan Faz 2026-12-23: tiada senarai tunggu dan tiada emel minat dikumpul |
| rooms | id, user_id (FK, indeks), title (disulitkan dengan `MESSAGES_KEY` seperti mesej, dibina 2026-12-23; tulis dan baca melalui `app/access.py`, tajuk lama disulitkan semasa naik taraf jika kunci ada, dan `access.search_rooms` mencari tajuk di pelayan pada ruangan pengguna sendiri, paling banyak 100 hasil), created_at, updated_at, last_message_at (masa mesej terakhir; ruangan aktif ialah ada mesej dalam 30 minit lepas, bahagian 1 Kill Switch Global), message_count, tokens_used, clarify_count (kiraan soalan penjelasan soalan pengiraan, integer lalai 0, tiada data peribadi; pangkalan lama dinaikkan automatik dengan lajur ini; had dua soalan penjelasan `MAX_CLARIFY_PER_ROOM` dikuatkuasakan hanya pada soalan pengiraan, unjuran tiada had), status (`active` atau `closed`), note (nota ruangan, teks hingga 2,000 aksara), active_topic (topik aktif, hingga 200 aksara), location_state dan location_district (lokasi yang kekal dalam ruangan, nama sahaja), user_capital (modal yang pengguna sebut, RM, disulitkan Fernet dengan `MESSAGES_KEY`; dibina 2026-12-22); lajur nota hingga lokasi dibina 2026-12-22 (skema dalam `app/db.py`, fungsi dalam `app/messages.py`) dan pangkalan lama dinaikkan automatik. Kaunter `message_count` dan `tokens_used` kekal pada `rooms` (keputusan Faz 2026-12-22) dan dikemas kini bersama baris `messages` dalam satu transaksi; ujian pengawal memastikan jumlah token dalam `messages` sama dengan `tokens_used` |
| messages | id, room_id (FK, indeks), role (`user` atau `assistant`), text, model, figures (JSON), user_data (JSON, pilihan, label `user_entered`), suggested_questions (JSON), location_state, location_district, location_source (lokasi yang dipakai untuk menjawab mesej itu, kosong jika jawapan umum Malaysia; `location_source` ialah `question`, `room`, `profile`, `memory` atau `none` mengikut keutamaan dokumen 2 bahagian 4.4; nama daerah dan negeri sahaja, tiada koordinat; direka 2026-12-21, dibina 2026-12-22 dalam `app/messages.py`; saluran soalan menyimpan pada mesej jawapan lokasi yang benar-benar dipakai data (kosong dan `none` bagi jawapan umum Malaysia) dan mengemas kini lokasi ruangan dalam transaksi `gate.settle` (disambung 2026-12-22); lokasi, nama model dan saiz JSON disahkan (had 100 aksara bagi nama, 50,000 bagi teks dan 100,000 bagi setiap JSON, dinaikkan 2026-12-22 kerana ramalan 12 tempoh mencapai 37,027 aksara JSON; ANDAIAN belum disahkan Faz); `save_message` tidak menyemak kuota, jadi pemanggil mesti memanggil `quota.check_message` dahulu (saluran soalan melakukannya melalui `gate.precheck`); saluran soalan menyimpan soalan dan jawapan melalui `gate.settle` dalam transaksi yang sama dengan kos dan kuota (disambung 2026-12-22): hanya soalan yang ada panggilan model yang dikira disimpan, termasuk soalan tanya balik dan penolakan selepas panggilan itu, manakala penolakan oleh kod tanpa panggilan model tidak dikira dan tidak disimpan; jika penyimpanan gagal (contoh `MESSAGES_KEY` tiada), pengguna mendapat mesej ralat dan kos serta kuota tetap dicatat tanpa mesej; `text` dan `user_data` disulitkan dengan Fernet semasa disimpan (`app/sulit.py`, kunci `MESSAGES_KEY`, dibina 2026-12-22); tanpa kunci mesej tidak disimpan; nota ruangan dan lajur lain belum disulitkan), input_tokens, output_tokens, created_at |
| room_summaries | room_id (FK), user_id (FK, indeks), summary, industry, district, created_at; embedding disimpan sebagai rekod jenis `user_summary` (dokumen 6, bahagian 4.1) |
| login_tokens | id, email, token_hash, expires_at (24 jam), used_at (sekali guna; juga menandakan token dibatalkan), purpose (`login`, `verify` atau `reset`; token lama tanpa tujuan kekal sah sebagai `login`; dibina 2026-12-21) |
| recovery_codes | id, user_id (FK, padam bersama akaun), code_hash (SHA-256; kod mentah dipaparkan sekali sahaja semasa dijana), used_at (sekali guna; dibina 2026-12-21) |
| sessions | id, user_id (FK), expires_at |
| feedback | message_id (PK, dipadam bersama mesej), helpful (0 atau 1), created_at (dibina 2026-12-27) |
| web_usage | user_id, month, searches (bilangan carian sahaja) |
| daily_costs | date (PK), model, input_tokens, output_tokens, cost_micro_usd (integer mikro-USD supaya ambang kill switch tepat; dibina 2026-10-22) |
| daily_metrics | date (PK), active_users, anonymous_sessions, rooms_created, messages, helpful_count, not_helpful_count (kiraan sahaja, tiada identiti pengguna) |
| topic_counts | date, industry_id, topic, count (agregat kata kunci dan industri, tiada identiti) |
| unanswered_log | date, topic, count (soalan tanpa padanan KB, agregat) |
| daily_seen | date, source, h (pengecam rawak pelayar yang tetap, disimpan sebagai HMAC; untuk mengira pengguna aktif harian dan mingguan unik; rekod lebih 90 hari dipadam, andaian) |
| secret | id, value (rahsia pelayan untuk HMAC; dijana sekali, tidak masuk repo) |

Kiraan kapasiti pengguna berdaftar (Faz setuju 2026-12-22, `app/kapasiti.py`): pengguna berbeza yang menghantar soalan sehari, puncak, unik tujuh hari dan jumlah akaun, dikira daripada `messages` dan `rooms` tanpa jadual baharu dan tanpa identiti dalam keluaran; dipaparkan dalam bilik kerja melalui `GET /api/admin/kapasiti` (token admin; pelayan prototaip mengambilnya hanya bila `--akaun-db` diberi, jika tidak papar "belum ada"). Ia untuk menilai bila pelayan perlu dibesarkan, manakala had yang sampai dahulu ialah bajet token.

Prototaip dashboard dalaman (dibina 2026-10-02, `app/metrics.py` dan `app/server.py`, SQLite, pustaka standard Python, tiada API luar): jadual `daily_metrics`, `topic_counts` dan `unanswered_log` mempunyai lajur `source` (`public` atau `internal`) supaya ujian dalam bilik kerja tidak bercampur dengan data awam. Hanya kiraan, topik pendek yang dibersihkan (huruf, nombor, maksimum 40 aksara) dan industri disimpan; teks soalan penuh dan emel tidak disimpan. Titik akhir prototaip: `POST /api/event` (kiraan, had saiz 2 KB dan 60 peristiwa seminit setiap IP) dan `GET /api/admin/metrics` (misi: `/api/admin/misi`; token admin dalam pemboleh ubah `ADMIN_TOKEN`; tanpa token hanya localhost; hos bukan localhost memerlukan token). Keputusan Faz 2026-10-02: guna pengecam tetap (macam ID pengguna tanpa emel) supaya pengguna aktif mingguan unik boleh dikira. Pengecam mentah tidak disimpan, hanya HMAC dengan rahsia pelayan; rekod dipadam selepas 90 hari (andaian permulaan, belum disahkan peguam). Kesan: pengecam boleh dipautkan antara hari, jadi notis privasi mesti menyebutnya dan ia dibawa ke peguam (dokumen 4 soalan 14). Selepas akaun wujud, ID akaun (users.id) menggantikan pengecam pelayar.

Pangkalan data: PostgreSQL dengan pgvector. Jadual bnm_statistics dan dosm_statistics: lajur ditakrif semasa fail sebenar dimuatkan (contoh lajur mentah dataset hies_district, dipetakan ke nama logik dokumen 6 bahagian 4.3: date, state, district, income_mean, income_median, expenditure_mean, gini, poverty; lihat dokumen 6).

Peraturan:
- Simpan automatik apabila persetujuan conversation_saving ialah benar (diberi semasa mendaftar)
- Perbualan hanya boleh dimasukkan dalam set audit kualiti jika quality_audit benar; set audit dieksport tanpa emel dan nama; menarik balik persetujuan mengeluarkan perbualan itu daripada set audit
- Emel hanya wujud dalam jadual `users` (dan `login_tokens` untuk pautan sementara); tiada jadual lain atau log menyimpan emel; teks yang dihantar kepada Claude tidak mengandungi emel atau identiti
- Penyulitan semasa disimpan bagi jadual `messages` dan `room_summaries`
- Padam ruangan: padam baris `rooms`, `messages`, `room_summaries` dan rekod vektor berkaitan. Padam akaun: padam semua baris pengguna itu dalam semua jadual. Tiada pemulihan
- Memory Agent: ambil business_profiles dan 2 hingga 3 room_summaries paling relevan untuk pengguna itu; penapis `user_id` wajib dikuatkuasakan dalam kod pada lapisan data, bukan dalam prompt; tulis ringkasan bila ruangan ditutup atau tiada aktiviti; kemas kini last_industry dan last_district
- Had bilangan ruangan disimpan (100), tempoh padam akaun tidak aktif (12 bulan), tempoh pengekalan sandaran (30 hari): nilai permulaan dalam bahagian 6

### 3.2 Pengguna awam
- Kunci sesi (kuki dan IP atau peranti); kandungan ruangan dalam Redis dengan TTL sehingga 00:00 waktu Malaysia
- Dipadam pada reset atau bila pengguna menekan "Padam ruangan"
- Tiada pangkalan data, tiada ringkasan, tiada Memory Agent
- Salin atau muat turun tersedia; tiada simpanan di pelayan selepas reset

### 3.3 Data masukan pengguna
- Teks dan nombor yang pengguna masukkan disimpan dalam jadual `messages`; untuk pengiraan, nilai disimpan dalam objek `user_data` (`name`, `value`, `unit`, label `user_entered`)
- Validation Agent menerima nilai dalam `user_data` sebagai sumber yang sah tetapi berlabel `user_entered`, bukan `sourced`
- Data ini tidak ditulis ke KB kongsi atau indeks kongsi. Satu-satunya pengecualian ialah laporan pengguna tanpa identiti dalam stor berasingan (Fasa 2, dokumen 10 bahagian harga daripada pengguna), untuk kajian dalaman sahaja dan tidak dipaparkan kepada pengguna lain

---

## 4. API dan aliran skrin

### 4.1 Titik akhir API (reka bentuk permulaan; developer boleh memperhalusi)
| Kaedah dan laluan | Kegunaan | Input | Output |
|---|---|---|---|
| POST /api/register | Mula pendaftaran | `email`, `password`, `display_name`, `invite_code`, `terms_consent`, `privacy_consent`, `saving_consent`, `audit_consent` (pilihan) | 202, emel pengesahan dihantar |
| GET, PUT, DELETE /api/profile | Titik mula saya | semua medan pilihan | profile, options |
| GET, DELETE /api/memory; PATCH, DELETE /api/memory/{nota, ringkasan atau kawasan}; POST /api/memory/nota; DELETE /api/memory/folder/{id} | Memori agent | `text`, `folder` | on, folders |
| GET, POST /api/projects; GET, PATCH, DELETE /api/projects/{id} | Projek | `name` | dokumen 2 bahagian 4.9 |
| POST /api/projects/{id}/reports; GET /api/reports; GET, DELETE /api/reports/{id} | Laporan | `title`, `result_ids`, `open_items` | id |
| POST /api/results; GET, DELETE /api/results/{id} | Hasil | `project_id`, `message_id` | id |
| POST /api/verify | Sahkan emel | `token` | Akaun aktif; pengguna log masuk selepas itu |
| POST /api/login | Log masuk (emel dan kata laluan; keputusan Faz 2026-10-22) | `email`, `password`, `code` (jika 2FA aktif) | 200, sesi bermula dalam kuki |
| POST /api/logout | Tamat sesi | (sesi) | 204 |
| GET /api/quota | Baki ruangan | (sesi atau IP) | rooms_remaining, rooms_total, resets_at (berdaftar: reset bulanan) |
| GET /api/rooms | Senarai ruangan (berdaftar: pangkalan data; awam: Redis) | (sesi) | senarai ruangan |
| POST /api/rooms | Cipta ruangan baharu | `title`, `project_id` (pilihan) | room_id, rooms_remaining; ditolak jika kuota habis |
| GET /api/rooms/{id} | Baca ruangan | (sesi) | mesej, ringkasan dan `usage_percent` (peratus ruangan sudah penuh, untuk meter) |
| POST /api/rooms/{id}/messages | Hantar mesej | `text`, `mode` (`normal` atau `explain_more`), `user_data` (pilihan) | jawapan (lihat 4.2) |
| POST /api/rooms/{id}/report | Jana laporan 9 bahagian | (kosong, guna konteks ruangan) | laporan berstruktur (dokumen 9) |
| POST /api/rooms/{id}/close | Tutup ruangan; tulis ringkasan (berdaftar) | (kosong) | 204 |
| GET /api/rooms/{id}/export, /api/projects/{id}/export | Muat turun | (sesi) | title, sections |
| GET /api/sales; PATCH, DELETE /api/sales/{id} | Catatan jualan | `item`, `units` | sales |
| DELETE /api/rooms/{id} | Padam ruangan | (sesi) | 204 |
| DELETE /api/account | Padam akaun dan semua data | (sesi) | 204 |
| POST /api/feedback | Maklum balas jawapan | `message_id`, `helpful` (true, false atau null untuk buang) | 204 |
| GET /api/admin/panel | Akaun, kos, suis dan status kod (dalaman) | token admin dalam pengepala | users, cost, switches, codes |
| POST /api/admin/codes | Jana kod jemputan | `count`, `label` | 201, kod dipaparkan sekali |
| POST /api/admin/codes/revoke | Batalkan satu kod atau satu kelompok | `code` atau `label` | revoked |
| POST /api/admin/switches | Suis kod jemputan atau henti kecemasan AI | `name`, `on` | 200 |
| GET /api/admin/metrics | Metrik produk (dalaman, tanpa data peribadi) | token admin, `from`, `to` | active_users, anonymous_sessions, rooms_created, messages, helpful_rate, cost_per_day |

Setiap laluan {id} mesti menyemak ruangan itu milik pengguna sesi; jika tidak, pulangkan 403.

Dibina dalam peringkat 1b (2026-12-24, `app/api.py`, dipasang dengan `python3 -m app.server --akaun-db`): semua laluan di atas kecuali laporan, eksport dan metrik (metrik kekal prototaip lama), serta `GET /api/config`, `POST /api/verify/resend`, `POST /api/password/forgot`, `POST /api/password/reset`, `POST /api/2fa/setup` (perlu kata laluan), `/enable`, `/disable`, `GET /api/rooms?q=` dan `PATCH /api/rooms/{id}` (`title`, `pinned`, `project_id`). Kuki sesi `HttpOnly`, `Secure`, `SameSite=Strict`; permintaan yang mengubah data mesti JSON. Model belum disambung: mesej dijawab 503 tanpa mengira kuota. Tutup ruangan menulis ringkasan bila model ada dan `memori` dibenarkan. `GET /api/account` dan `POST /api/account/memory` untuk skrin (dokumen 11 bahagian 7.10). Emel ditulis ke fail ujian sahaja (`--outbox`). Di belakang proksi, jalankan dengan `--percaya-proksi` supaya had cubaan dikira mengikut IP pelanggan.

Belum selesai daripada semakan bebas 1b: sebelum model disambung, tempah bajet dan token sebelum panggilan serta hadkan kadar mesej; sebelum pelancaran awam, pautan pengesahan boleh diklik tanpa kata laluan, suis kod yang hidup boleh mendedahkan emel berdaftar, dan set semula kata laluan tidak membuang 2FA. Terbuka (Faz): padam akaun dan daftar semula memulangkan 8 ruangan.

### 4.2 Bentuk jawapan mesej
```json
{
  "message_id": "m_123",
  "text": "...",
  "model_used": "haiku | sonnet",
  "figures": [
    {"value": "RM8,210", "source": "DOSM HIES 2024", "data_year_month": "2024-12", "status": "sourced"},
    {"value": "RM6", "source": "Pengguna", "data_year_month": null, "status": "user_entered"}
  ],
  "charts": [],
  "disclaimer": "teks tetap daripada sistem",
  "suggested_questions": ["Kira modal mula", "Bandingkan dengan Klang"],
  "can_explain_more": true,
  "rooms_remaining": 2,
  "room_percent_remaining": 70
}
```
Bentuk satu item dalam `charts` (laluan B, `app/analysis_b.py`; sedia untuk Chart.js): `{"title", "type" (bar, pie atau line), "unit" (RM, % atau kosong), "items": [{"label", "value", "figure_id"}], "sources", "data_as_of"}`. Nilai diambil kod daripada `figures`, bukan ditaip model (dokumen 7 bahagian 3.4). `disclaimer` memuatkan disclaimer unjuran sekali bila jawapan ada unjuran.

Skrin dan ralat tidak boleh memaparkan mesej ralat mentah; gunakan mesej manusiawi (dokumen 9, Failed State Handling).

### 4.3 Skrin (mobile-first, lebar minimum 360 px)
Senarai skrin dan kategori yang terkini ada dalam dokumen 11 bahagian 4. Senarai di bawah memperincikan elemen skrin teras. Perbandingan industri, senarai semak, semakan modal, unjuran dan Risk Checker ialah jawapan dalam sembang, bukan skrin atau kad.
1. Skrin pembuka: sapaan, ruang taip dan notis privasi ringkas ("Jangan masukkan data peribadi"); tiada kad baki (dokumen 11 bahagian 4)
2. Ruangan sembang: gelembung mesej tanpa label dalaman (jawapan mengalir, kotak angka bersumber kekal), butang "Terangkan lebih lanjut" pada jawapan Haiku, "Simpan jawapan terakhir" dalam menu tiga titik, butang maklum balas "Membantu" dan "Tidak Membantu"; kotak taip sentiasa sedia di atas bar bawah (Faz 2026-12-23)
3. Dokumen (tab): semua hasil agent, termasuk laporan akhir projek 9 bahagian, carta boleh dibaca pada skrin telefon, disclaimer di hujung, serta simpan, salin, muat turun PDF atau teks dan pautan kongsi peribadi yang boleh dibatalkan
4. Pintu masuk, Daftar, Semak emel dan Log masuk: kod jemputan (hanya jika suis dihidupkan), emel, kata laluan, nama pengguna, satu baris persetujuan bagi Dasar Privasi dan simpanan perbualan, satu kotak pilihan bagi memori agent, dan kod 2FA jika dihidupkan; tiada pilihan jenis pengguna dan tiada langkah wajib selepas log masuk
5. Projek (tab): setiap projek ada Ruangan dan Hasil (jawapan sembang yang disimpan). Butiran menu sisi, Titik mula saya dan Memori agent: dokumen 11 bahagian 4
6. Kuota habis: awam "Kuota harian percuma anda dah habis. Cuba semula esok, atau daftar akaun untuk kuota lebih."; berdaftar "Kuota ruangan bulan ini sudah habis. Ia dikemas kini pada hari pertama bulan depan."
7. Bajet global penuh (pengguna awam baharu): "RoumLab sedang sibuk, cuba lagi nanti"; beta penuh: "Pendaftaran beta sudah penuh buat masa ini. Sila cuba lagi kemudian."
8. Setiap skrin: label sumber dan tarikh data pada angka, kenyataan disclaimer ringkas

---

## 5. Keselamatan sistem dan data
Prinsip: keselamatan dibina melalui kod, konfigurasi dan reka bentuk, bukan melalui agent AI. Anggap model boleh diperdaya, dan hadkan apa yang boleh dilakukan model. Safety & Guardrail Agent hanyalah satu lapisan kandungan. Tiada sistem yang selamat 100%; keselamatan perlu dikemas kini dan dipantau berterusan.

### 5.1 Rangkaian dan firewall
- Firewall web (WAF) di hadapan aplikasi: Cloudflare Free (diputuskan Faz 2026-10-01; AWS WAF ialah alternatif tetapi perlu ALB), bukan bina sendiri. Sekat DDoS, bot, serangan biasa (SQL injection, XSS) dan had kadar bagi setiap IP
- Pangkalan data dan Redis tidak boleh diakses dari internet; hanya dari pelayan aplikasi melalui peraturan security group
- Buka hanya port yang perlu; TLS di mana-mana
- Cloudflare Free USD 0 dan hanya membenarkan satu peraturan had kadar; had kuota aplikasi kekal di Redis. Naik ke Pro (USD 20 hingga 25) jika perlu lebih
- Semakan dokumen rasmi Cloudflare 2026-10-02: had kadar Free ialah 1 peraturan, tempoh tetap 10 saat, kiraan ikut IP sahaja (lemah terhadap bot perlahan atau yang bertukar IP, jadi kuota Redis dan kod jemputan menanggung kerja sebenar); Bot Fight Mode (Free) tidak boleh disesuaikan atau dikecualikan dengan peraturan, jadi mesti diuji supaya tidak mencabar panggilan sah aplikasi sendiri; Turnstile Free: cabaran tanpa had, sehingga 20 widget, analitik 7 hari sahaja (itu had penyimpanan data analitik, bukan had penggunaan), tidak boleh buang jenama Cloudflare. Syarat pelan boleh berubah, semak semula sebelum bergantung

### 5.2 Pengesahan dan sesi
- Pautan emel sekali guna dan tamat tempoh (24 jam) untuk pengesahan emel dan set semula kata laluan; simpan token sebagai hash
- Kata laluan dihash dengan scrypt (pustaka standard Python); hash, parameter dan garam sahaja disimpan, jadi parameter boleh dinaikkan kemudian
- Kekuatan kata laluan (keputusan Faz 2026-12-21, kiraan dalam `app/kekuatan.py` dan ujian `test_kata_laluan.py`; sumber OWASP Password Storage Cheat Sheet dan NIST SP 800-63B-4, disemak 2026-12-21):
  - scrypt N 2^17, r 8, p 1 (minimum OWASP apabila Argon2id tiada; Argon2id pilihan pertama OWASP tetapi bukan pustaka standard Python, jadi perlu kelulusan pustaka luar di bahagian 5.8b). Memori setiap hash 128 x N x r bait: 16 MiB pada N 2^14 (nilai lama), 128 MiB pada N 2^17. Satu hash kira-kira 0.3 saat pada mesin ujian (2 teras, bukan ukuran hos sebenar)
  - Contoh siling hash serentak mengikut RAM, bukan keputusan hos dan tidak termasuk memori aplikasi: 512 MiB muat 4, 1 GiB muat 8, 2 GiB muat 16. RAM hos belum diputuskan, jadi had cubaan log masuk wajib kekal dan saiz hos disemak sebelum deploy
  - Panjang kata laluan 15 hingga 128 aksara (NIST: 15 jika kata laluan satu-satunya faktor, 8 jika ada MFA; pengesah patut menerima sekurang-kurangnya 64). Ruang carian teori kata laluan rawak dari 94 aksara boleh cetak: 8 aksara kira-kira 52.4 bit, 15 aksara kira-kira 98.3 bit. Ini siling teori; kata laluan pilihan manusia jauh kurang rawak
  - Kuantum: algoritma Grover hanya menghalakan carian paksa kasar kepada separuh bit pada kertas (98.3 menjadi kira-kira 49.2), manakala kunci awam (HTTPS) yang terjejas teruk dikendalikan hos. Tiada kerja kod; kata laluan panjang adalah pertahanan kita
  - 2FA TOTP (aplikasi pengesah) dibina 2026-12-21 (`app/totp.py`, `app/auth.py`, ujian `test_totp.py` dan `test_dua_faktor.py`; Faz luluskan medan baharu dan peraturan 5 dikemas kini). Pilihan bagi pengguna berdaftar, bukan wajib (Faz 2026-12-23: kekal pilihan untuk semua pengguna, termasuk akaun Faz sendiri), jadi minimum kata laluan kekal 15 (turun ke 8 hanya jika 2FA dijadikan wajib). Kod 6 digit, 30 saat, HMAC-SHA1 (RFC 6238; vektor ujian rasmi lulus), tetingkap satu langkah sebelum dan selepas, dan kod yang sama tidak diterima dua kali (kemas kini atom `totp_last_step`)
  - Rahsia TOTP mesti boleh dibaca balik, jadi disimpan disulitkan dengan Fernet (pustaka `cryptography` 50.0.1, lesen Apache-2.0 atau BSD, berjalan tempatan tanpa panggilan keluar; versi dikunci dalam `requirements.txt`). Kunci dalam pembolehubah persekitaran `TOTP_KEY` (bahagian 5.5). Jika kunci tiada atau salah, log masuk bagi akaun 2FA gagal tertutup dan lapisan web memaparkan mesej manusiawi
  - Log masuk dua langkah: kata laluan betul tetapi kod belum diberi memulangkan status `perlu_kod`; kata laluan salah tidak mendedahkan sama ada akaun ada 2FA. `login_with_password` hanya pulang user_id bila log masuk lengkap, jadi tidak boleh memintas 2FA. Cubaan kod dihadkan (andaian 5 bagi setiap akaun sejam) dan set semula kata laluan tidak memintas 2FA
  - 10 kod pemulihan sekali guna (hash sahaja) untuk telefon hilang; matikan 2FA dan jana semula kod pemulihan perlu kata laluan dan kod, dan pemilik diberitahu melalui emel apabila 2FA dimatikan. Pengguna tanpa telefon dan tanpa kod pemulihan perlu bantuan dalaman melalui ID sokongan; cara mengesahkan identiti belum diputuskan
- Kuki sesi: Secure, HttpOnly, SameSite; tempoh sesi 30 hari (`login_session_expiry`, bahagian 6)
- Had cubaan log masuk dan pendaftaran bagi setiap IP dan emel

### 5.3 Kawalan akses antara pengguna
- Setiap pertanyaan pangkalan data dan carian vektor ditapis `user_id` pada lapisan data (kod), bukan dalam prompt
- Semak pemilikan ruangan pada setiap API; jika bukan milik pengguna sesi, pulangkan 403
- Ujian wajib: pengguna A tidak dapat membaca ruangan pengguna B walaupun mengubah ID

### 5.4 Perlindungan data
- Penyulitan semasa dihantar (TLS) dan semasa disimpan
- Emel dipisahkan daripada perbualan; log tidak mengandungi emel atau isi perbualan
- Sandaran disulitkan; proses padam sebenar (lihat bahagian 3 dokumen ini)
- Teks dihantar ke Claude tanpa emel atau identiti
- Kedudukan kuantum (disemak 2026-12-22): penyulitan simpanan Fernet (AES-128-CBC dengan HMAC-SHA256) kekal digunakan. NIST menyatakan aplikasi semasa boleh terus memakai AES 128, 192 atau 256 bit, dan panduan peralihan pasca-kuantumnya tertumpu pada algoritma kunci awam. Serangan Grover ke atas AES-128 sukar dijalankan kerana ia tidak boleh dibahagikan kepada banyak mesin kuantum. Hanya sistem keselamatan negara AS (CNSA 2.0) mewajibkan AES-256, dan itu bukan skop kita. Risiko kuantum sebenar ialah pertukaran kunci awam dalam TLS (rakam sekarang, buka kemudian), yang diurus hos; semak sokongan TLS pasca-kuantum hos sebelum deploy. Simpanan hanya sekuat penyimpanan kunci, jadi `MESSAGES_KEY` dan `TOTP_KEY` kekal sebagai pembolehubah persekitaran sahaja. Jika polisi berubah, tukar ke AES-256 memerlukan `app/sulit.py` dan `app/totp.py` ditulis semula serta laluan penyulitan semula

### 5.5 Kunci dan rahsia
- Kunci API Claude hanya di pelayan (Railway proxy), disimpan sebagai pembolehubah persekitaran atau rahsia; tidak pernah dalam kod frontend, log atau respons
- Kunci penyulitan 2FA `TOTP_KEY` (kunci Fernet) disimpan sebagai pembolehubah persekitaran di Railway, tidak dalam fail atau repo; Faz menyediakannya semasa deploy (`totp.generate_key()` menjananya). Jika kunci hilang, semua rahsia 2FA tidak boleh dibuka dan pengguna perlu kod pemulihan, jadi simpan salinan kunci di tempat selamat. Menukar kunci memerlukan menyulit semula semua rahsia (belum dibina)
- Kunci penyulitan mesej `MESSAGES_KEY` (kunci Fernet, berasingan daripada `TOTP_KEY`) disimpan sebagai pembolehubah persekitaran di Railway, tidak dalam fail atau repo; Faz menyediakannya semasa deploy (`sulit.generate_key()` menjananya). Jika kunci hilang, mesej yang disimpan tidak boleh dibaca lagi, jadi simpan salinan kunci di tempat selamat. Menukar kunci memerlukan menyulit semula semua mesej (belum dibina)
- Kunci boleh ditukar tanpa mengubah kod; akses minimum (least privilege) untuk peranan AWS dan Railway

### 5.6 Penyalahgunaan dan kos
- Had kadar bagi setiap IP dan akaun; perlindungan bot semasa pendaftaran (CAPTCHA); sekatan emel pakai buang
- Kuota ruangan, had token dan kill switch kos (bahagian 1) menghadkan kerugian jika diserang
- Pertahanan bot luar tanpa kos (disahkan Faz 2026-10-02, kos dibincang kemudian): kod jemputan semasa beta, kuota ikut IP, peranti dan sesi dalam Redis, medan perangkap (honeypot), semakan masa penghantaran borang, token sesi bertempoh pendek dan pengesahan emel. Kaedah reka sendiri hanya menghalang bot ringkas, bukan penyerang yang gigih; tujuannya menjadikan serangan mahal dan menghadkan kerugian
- Semasa beta tertutup (awam ditutup): pengesanan bot berat tidak diperlukan; cukup Cloudflare Free, had cubaan kod jemputan bagi setiap IP (elak meneka kod), serta kuota dan kill switch kos (disahkan Faz 2026-10-02)
- Cabaran bot untuk pengguna awam selepas beta: Turnstile percuma ialah pilihan (disahkan percuma dalam dokumen rasmi); keputusan akhir dibuat bila awam dibuka
- Pengesanan penggodam: tiada agent AI untuk ini dalam Fasa 1. Pengesanan berasaskan peraturan kod dan amaran (bahagian 5.9); lebih murah dan boleh diramal, dan tidak berisiko tersalah sekat pengguna sebenar

### 5.6b Perlindungan daripada disalin (cadangan, dicatat 2026-10-16, belum diputuskan)
Asal: perbincangan Faz dalam chat lain "Blocking reverse engineering" pada 2026-10-16. Tiada cara menghalang salinan sepenuhnya; matlamat ialah menjadikan salinan mahal dan mudah dibuktikan. Produk berasaskan perbualan, jadi tiada kod pelayar bernilai untuk dikaburkan; yang paling mudah disalin ialah data `kb-data`, prompt dan logik jawapan.
1. Simpan di pelayan sahaja: data KB, prompt dan logik jawapan; pengguna hanya nampak jawapan. Kuota ruangan dan had kadar (bahagian 1 dan 5.6, langkah 3 dan 7 dalam `docs/feature_list.json`) ialah garis pertahanan utama terhadap sedutan data melalui soalan berulang. Eksport (bahagian 4.1) kekal bagi satu ruangan sahaja, tiada eksport KB penuh. Repo kekal peribadi dan tiada kunci rahsia dalam kod
2. Jejak yang patuh peraturan (dikaji lebih dalam 2026-10-16; Faz memilih "Lapisan Bukti Jawapan" untuk dibina pada langkah 4 dalam `docs/feature_list.json`, tiada perubahan pada senarai itu):
   - Fasa 1: kod lekatkan `record_id` dan versi pada setiap angka dalam `figures`, dan catat jadual agregat `record_usage` (tarikh, `record_id`, bilangan guna, bilangan "Tidak Membantu") tanpa identiti. Tiada kos token tambahan. Kuota ruangan dan kod jemputan ialah pertahanan utama terhadap sedutan data
   - Selepas awam dibuka (belum diputuskan): satu kaunter bagi setiap akaun, iaitu bilangan rekod berbeza yang disentuh (nombor sahaja, bukan senarai rekod), dengan ID legap (HMAC, bukan emel, peraturan tetap 5), tempoh simpan pendek, dipadam bersama akaun dan disebut dalam notis privasi. Ambang amaran ditetapkan daripada data beta sebenar, bukan angka reka. Sebabnya: mencatat rekod bagi setiap akaun ialah data tingkah laku
   - Tanda air pada ayat "maksud" kata sendiri dalam dokumen 10: keutamaan rendah, hanya berguna jika teks KB bocor; jawapan dijana semula oleh model setiap kali, jadi tanda air tidak bertahan pada jawapan
   - Bukti pemilikan: sejarah commit repo peribadi ialah cap masa penciptaan KB; tag bertanda tangan pada versi KB utama ialah pilihan murah
3. Undang-undang dan akses: syarat penggunaan melarang scraping, jual semula dan reverse engineering; perjanjian kerahsiaan bagi sesiapa yang diberi akses; beta kekal berkod jemputan. Soalan IP untuk peguam (belum ditambah ke senarai soalan dokumen 4; tambah bila cadangan ini diputuskan, kerana bilangan soalan disemak ujian di semua dokumen): sama ada kompilasi dan semakan KB boleh dilindungi di Malaysia dan perkataan syarat yang sesuai. Dokumen 4 sudah menyatakan fakta dan angka biasanya bukan hak cipta, jadi kontrak dan kerahsiaan lebih penting. Ini nota penyelidikan, bukan nasihat undang-undang
- Ditolak: data umpan berupa entri atau angka palsu dalam KB, kerana melanggar peraturan tetap 2 (tiada angka atau sumber direka) dan menjejaskan nilai jualan "setiap angka bersumber"
- Parit sebenar ialah kualiti, kesegaran dan pengesahan bebas data, bukan kerahsiaannya

### 5.7 Keselamatan AI (prompt injection)
- Input pengguna dan kandungan RAG dianggap data, bukan arahan; prompt memisahkan arahan sistem daripada DATA
- Model tiada alat atau kuasa: tidak boleh menulis ke pangkalan data, tiada akses kepada kunci, tidak boleh melakukan tindakan sampingan; ia hanya memulangkan teks
- Model hanya menerima data pengguna yang sedang log masuk (dikuatkuasakan oleh kod)
- Output disemak oleh kod: semakan angka, disclaimer tetap, penapis dash, tapis HTML dan skrip sebelum dipaparkan
- Safety Agent menapis permintaan yang jelas berbahaya; ia bukan jaminan, hanya satu lapisan
- Set ujian serangan (red team): arahan "abaikan peraturan", cuba dapatkan prompt sistem atau data pengguna lain; dijalankan sebelum pelancaran dan selepas perubahan besar

### 5.8 Kod dan input
- Pertanyaan pangkalan data berparameter (elak SQL injection); sahkan dan hadkan panjang input; escape output (elak XSS dalam teks dan carta)
- Kemas kini pergantungan (dependency) berkala dan imbasan kerentanan

### 5.8b Semakan pustaka luar (disahkan Faz 2026-10-09; React dan Tailwind untuk skrin awam diluluskan Faz 2026-12-23 tertakluk pada semakan ini)
Pustaka sumber terbuka hanya dipakai untuk kerja sensitif seperti log masuk, sesi, penyulitan dan pangkalan data; selebihnya ditulis sendiri. Sebelum pustaka dipakai:
- Berjalan sepenuhnya di server kita, tanpa panggilan keluar. Jika ada telemetri atau panggilan luar, matikan atau jangan pakai; jika perlu juga, penerima baharu mesti dinyatakan dalam notis privasi (peraturan 5)
- Semak penyelenggara, kali terakhir dikemas kini, bilangan pengguna dan kerentanan diketahui
- Lesen MIT atau Apache 2.0; lesen lain (contoh GPL) perlu persetujuan Faz
- Versi dikunci dalam `requirements.txt` dan setiap pustaka baharu dicatat dalam log dokumen 16
- Pustaka tidak dibenarkan mengikis laman atau memintas log masuk atau sekatan teknikal (peraturan 1)

### 5.9 Pemantauan dan tindak balas
- Log teknikal tanpa isi perbualan; amaran untuk lonjakan trafik, kegagalan log masuk berulang dan kos luar biasa
- Pelan kebocoran data: siapa mengetuai, bagaimana mengasingkan sistem, siapa dimaklumkan (pengguna dan pihak berkuasa) dan bila; butiran kewajipan disemak peguam (dokumen 4); pemegang dan peta eskalasi dalam dokumen 12 Lampiran A

### 5.10 Semakan sebelum pelancaran
- Semak berdasarkan OWASP Top 10 dan OWASP Top 10 untuk aplikasi LLM
- Ujian penembusan jika bajet membenarkan
- Ujian penerimaan keselamatan dalam dokumen 9

---

## 6. Nilai konfigurasi
Semua nilai di bawah disimpan sebagai konfigurasi (bukan ditulis tetap dalam kod) supaya boleh dilaraskan selepas seminggu data sebenar.
| Kunci | Nilai permulaan | Status |
|---|---|---|
| public_rooms_per_day | 3 | Disahkan |
| password_min_length | 15 | Disahkan (Faz 2026-12-21; NIST SP 800-63B-4 bagi kata laluan satu faktor) |
| scrypt_n | 131072 | Disahkan (Faz 2026-12-21; 2^17 dengan r 8, p 1, minimum OWASP) |
| registrations_per_ip_per_day | 3 | Nilai permulaan (bahagian 2.3), dibina |
| link_requests_per_email_per_hour | 3 | ANDAIAN belum disahkan Faz (daftar, hantar semula pautan dan set semula) |
| totp_attempts_per_user_per_hour | 5 | ANDAIAN belum disahkan Faz (kod 2FA bagi setiap akaun, log masuk dan tindakan sensitif) |
| totp_window_steps | 1 (langkah 30 saat sebelum dan selepas) | ANDAIAN belum disahkan Faz |
| recovery_code_count | 10 | ANDAIAN belum disahkan Faz |
| registered_rooms_per_month | 8 | Disahkan (Faz 2026-12-21; menggantikan 5 sehari dan 40 seminggu) |
| monthly_tokens_per_account | 500,000 | Disahkan (Faz 2026-12-21; nilai permulaan untuk mengkaji harga) |
| beta_user_cap | 50 | Disahkan Faz 2026-12-23: 50 kod jemputan termasuk satu untuk Faz (49 untuk orang lain), bentuk `XXXX-XXXX` rawak sekali guna dengan label kelompok (cadangan, menunggu jawapan Faz); had bilangan pengguna berdaftar semasa beta tertutup; dikuatkuasakan 2026-12-22 dalam `auth.register_user` (`limits.BETA_USER_CAP`): bila penuh, `RegistrationFull` dengan mesej sopan dan jawapan sama untuk semua emel |
| invite_code_required | false | Faz 2026-12-23: lalai mati (daftar terus sehingga `beta_user_cap`); hidupkan bila perlu kod jemputan; boleh ditukar bila-bila masa dalam panel admin |
| room_meter_warning_percent | 80 | Disahkan (nilai permulaan, 2026-10-02) |
| messages_per_public_room | 4 | Disahkan (nilai permulaan) |
| tokens_per_public_room | 15,000 | Disahkan (nilai permulaan) |
| tokens_per_registered_room | 62,500 | Disahkan (Faz 2026-12-21; 500,000 dibahagi 8; sebelum ini 30,000) |
| tokens_full_report | Lebih tinggi daripada token ruangan biasa; nilai diukur semasa ujian | Belum diputuskan |
| max_tokens_answer | 2,000 | Disahkan (nilai permulaan) |
| max_tokens_report | 5,000 output (andaian pengiraan kos; ditetapkan semula selepas ukuran) | Belum diputuskan (diukur semasa ujian) |
| max_tokens_extract | 300 (ekstraksi input unjuran oleh Haiku) | ANDAIAN belum diukur |
| max_tokens_claims | 500 (semakan dakwaan laporan penuh oleh Haiku) | ANDAIAN belum diukur |
| chars_per_token_estimate | 4 (anggaran token input bila panggilan model tamat masa: aksara dibahagi nilai ini) | ANDAIAN belum diukur |
| compare_min_common_fields | 3 daripada 7 medan sepunya (modal, margin, persaingan, risiko, pelanggan, saluran, peraturan); kurang daripada ini, Perbandingan Dua Industri dijawab "data belum cukup untuk membandingkan" tanpa model | ANDAIAN belum disahkan Faz |
| rag_chunks_per_question | 3 (2 hingga 3) | Disahkan (nilai permulaan) |
| scenario_multiplier_conservative | 0.7 | Disahkan (nilai permulaan) |
| scenario_multiplier_optimistic | 1.3 | Disahkan (nilai permulaan) |
| claude_monthly_budget_usd | 100 | Disahkan (dinaikkan daripada 30 untuk beta, 2026-10-03) |
| warning_threshold | 60% | Disahkan |
| all_haiku_threshold | 80% | Disahkan |
| block_new_public_threshold | 100% | Disahkan |
| sonnet_daily_cost_limit_usd | 1.30 (julat 1.20 hingga 1.80); semua panggilan Sonnet dikira | Disahkan (nilai permulaan) |
| kill_switch_hard_ceiling_pct | 110 (USD 110) | Disahkan (nilai permulaan) |
| active_room_window_minutes | 30 (pengguna berdaftar dalam ruangan aktif masih dilayan Haiku antara 100% dan 110%) | Disahkan (nilai permulaan) |
| public_quota_ttl | Sehingga 00:00 waktu Malaysia | Disahkan |
| public_room_ttl | Sehingga 00:00 waktu Malaysia | Disahkan |
| quota_reset_time | 00:00 waktu Malaysia | Disahkan |
| verification_link_expiry | 24 jam | Disahkan (nilai permulaan) |
| stale_data_threshold | 12 bulan | Disahkan (nilai permulaan) |
| kb_review_cycle_months | 3 | Disahkan (nilai permulaan) |
| kb_review_cycle_months_regulatory | 1 (bagi rekod `risk_level` = `regulatory`) | Disahkan (nilai permulaan) |
| exchange_rate_load_frequency | Bulanan | Disahkan (nilai permulaan) |
| api_retry_count | 1 kali | Disahkan (nilai permulaan) |
| api_call_timeout | 60 saat; sasaran jawapan 10 hingga 30 saat | Disahkan (nilai permulaan) |
| faq_answer_cache_ttl | 24 jam | Disahkan (nilai permulaan) |
| saved_rooms_limit_per_user | 100 | Disahkan (nilai permulaan) |
| inactive_account_delete_period | 12 bulan tanpa log masuk (amaran emel sebelum padam) | Disahkan (nilai permulaan) |
| summaries_carried_to_new_room | 2 hingga 3 ringkasan | Disahkan (nilai permulaan) |
| login_session_expiry | 30 hari | Disahkan (nilai permulaan) |
| rate_limit_per_ip | 60 permintaan seminit; laras semasa ujian | Disahkan (nilai permulaan) |
| signups_per_ip_per_day | 3 | Disahkan (nilai permulaan) |
| backup_retention_period | 30 hari | Disahkan (nilai permulaan) |

---

## 7. Kos dan pengoptimuman

### Data Live / API Carian
- Fasa 1: carian web rasmi Claude, dengan had (Faz 2026-12-25; dokumen 7 bahagian 3.10)
- Data DOSM/BNM dan data kerajaan lain percuma, dimuat turun berkala
- Fasa 2: cache 24 hingga 48 jam dan kongsi satu carian untuk soalan sama (penjimatan belum diukur)

### Claude API
- Model routing jimat 50%+ kos
- Hadkan panjang context yang dihantar, buang info tidak relevan
- Bajet Fasa 1: USD 100 sebulan, Haiku default (Haiku 5.5, Faz setuju 2026-12-22; kualiti diuji semasa pembinaan) dan Sonnet untuk laporan dan analisis berat; Opus untuk pengguna syarikat tidak termasuk dalam bajet ini; Fable ditutup

#### Harga Claude API (sumber rasmi)
*Sumber: halaman pricing Anthropic (platform.claude.com/docs/en/about-claude/pricing), status Rasmi, disemak 2026-12-22; Haiku 5.5 dan Sonnet 5.6 pada 2026-12-26 (halaman tidak memaparkan tarikh kemas kini sendiri). Harga boleh berubah, verify sebelum guna untuk keputusan kewangan.*

| Model | Input / 1M token | Output / 1M token | Baca cache / 1M token | Batch API (tolak 50%) |
|---|---|---|---|---|
| Haiku 4.5 | USD 1 | USD 5 | USD 0.10 | USD 0.50 / 2.50 |
| Haiku 5.5 (prompt sehingga 100,000 token) | USD 0.10 | USD 0.50 | USD 0.01 | USD 0.05 / 0.25 |
| Haiku 5.5 (prompt melebihi 100,000 token) | USD 0.50 | USD 2.50 | USD 0.05 | USD 0.25 / 1.25 |
| Sonnet 5.6 | USD 2 | USD 10 | USD 0.10 | USD 1 / 5 |
| Opus 5.6 | USD 4 | USD 20 | USD 0.20 | USD 2 / 10 |
| Fable 5.2 | USD 8 | USD 40 | USD 0.20 | USD 4 / 20 |

- Mythos 5.2 berharga sama dengan Fable 5.2. Fable 5.1 dan Mythos 5.1 (versi lama) berharga USD 10 input dan USD 50 output. Fable ditutup dalam Fasa 1.
- Haiku 5.5 dihargai mengikut panjang prompt setiap permintaan; prompt melebihi 100,000 token dikenakan harga lebih tinggi untuk semua kategori.
- Prompt caching: tulis cache 1.25× harga input (5 minit) atau 2× (1 jam); baca cache ikut lajur Baca cache di atas (0.1× harga input bagi Haiku, 0.05× bagi Sonnet dan Opus, 0.025× bagi Fable 5.2)
- Web search tool: USD 10 per 1,000 carian, tambah kos token (dokumen 7, 3.10)
- Token berfikir termasuk dalam kiraan output (dokumen 6)
- Output 5× lebih mahal daripada input → hadkan `max_tokens` dan panjang laporan

#### Anggaran Kos per Soalan (ANDAIAN: belum disahkan dengan data sebenar)
- Andaian: 1 soalan ≈ 5,000 token input + 1,500 output (≈ 6,500 token); laporan penuh ≈ 8,000 input + 5,000 output
- Haiku 5.5: ≈ USD 0.00125 per soalan (~RM0.005); Haiku 4.5: ≈ USD 0.0125 per soalan (~RM0.05); Sonnet 5.6: ≈ USD 0.025 per soalan (~RM0.10); laporan penuh Haiku 5.5 ≈ USD 0.0033 (~RM0.013), laporan penuh Sonnet ≈ USD 0.066 (~RM0.27); kadar USD 1 = RM4.07 (BNM, purata 1 Sep 2026)
- Flow multi-agent boleh ganda 2 hingga 3× token (10 hingga 20k/soalan), kos sebenar perlu diukur dari log `usage` sebenar
- Semua angka ini akan dikira semula bila ada data penggunaan sebenar (lihat bahagian 7)

#### Strategi Prompt Caching
- Cache bahagian statik yang dihantar setiap soalan: system prompt, peraturan Marketing Tools, piagam agent dan format jawapan. KB industri TIDAK dihantar penuh; hanya 2 hingga 3 chunk RAG dihantar dan ia kekal dinamik
- Letak bahagian statik di AWAL prompt dan bahagian dinamik (soalan user, chunk RAG) di akhir supaya cache hit
- Cache 5 minit cukup untuk trafik biasa; guna 1 jam jika trafik jarang tapi konsisten
- Kesan dijangka: input berulang jimat sehingga ~90% (andaian belum diukur), tapi perlu ada trafik yang cukup, ukur cache hit rate dalam metrics
- Kombinasi: Haiku sebagai default + caching + cache jawapan soalan lazim (Redis) + Batch API untuk kerja bukan real-time (contoh kemas kini KB berkala)

### Storage (AWS ap-southeast-5)
- Fasa 1: 20 hingga 50 GB, USD 5 hingga 10/bulan
- Fasa 2: 500 GB hingga 2 TB, USD 50 hingga 200/bulan
- Fasa matang: 10 hingga 50 TB, tapi revenue jauh melebihi kos

### Jumlah Kos Operasi Fasa 1
| Komponen | Kos Bulanan |
|---|---|
| Claude API (bajet tetap, Haiku + Sonnet) | USD 100 |
| Carian web | Dalam bajet Claude |
| AWS hosting + database + storan (Pilihan A ringan, dipilih) | USD 32 hingga 40 (anggaran, tidak disahkan) |
| WAF (Cloudflare Free, dipilih) | USD 0 |
| Model embedding (calon voyage-4, bersyarat ujian BM) | USD 0 (dalam kuota percuma 200 juta token untuk voyage-4; voyage-multilingual-2 50 juta) |
| Railway proxy (Singapore) | USD 5 hingga 10 |
| **Jumlah (Pilihan A)** | **kira-kira USD 137 hingga 150/bulan (RM ~558 hingga 611 pada RM4.07 sedolar)** |
| Jumlah jika Pilihan B (terurus penuh: Fargate, ALB, ElastiCache) | kira-kira USD 163 hingga 183/bulan (RM ~663 hingga 745) |

*Fasa 1 percuma, kos ini ditanggung sendiri sehingga Fasa 2 bermula. Bajet Claude USD 100 menampung kira-kira 30 hingga 60 pengguna aktif sehari (andaian); kos Claude API naik mengikut bilangan soalan, jadi Cost Monitor Agent dan had penggunaan harian per user perlu ada dari awal supaya kos tidak melonjak bila ramai guna percuma.*

**Semakan kos teknikal 2026-10-01:** harga WAF (Cloudflare Free USD 0, Pro USD 20 hingga 25; AWS WAF kira-kira USD 9 hingga 12 dan perlu ALB), embedding (Voyage: voyage-4 USD 0.06 per juta token dengan 200 juta token percuma; voyage-multilingual-2 USD 0.12 dengan 50 juta token percuma) dan Railway (Hobby USD 5, Pro USD 20; wilayah terdekat Singapore, tiada Malaysia) dibaca daripada halaman rasmi. Harga AWS khusus ap-southeast-5 (RDS, EC2, Fargate, ALB, ElastiCache) TIDAK DISAHKAN kerana halaman rasmi tidak memaparkan jadual rantau; angka AWS ialah anggaran dan mesti disahkan dalam AWS Pricing Calculator dengan rantau Asia Pacific (Malaysia). Kewujudan setiap perkhidmatan di ap-southeast-5 juga mesti disahkan di console sebelum membina. Pilihan A (EC2 t4g.small untuk aplikasi dan Redis, RDS micro, Cloudflare Free tanpa ALB) dipilih Faz; Pilihan B melebihi USD 50 untuk hosting.

**Belum termasuk dalam anggaran di atas:** panggilan Haiku tambahan (ringkasan memori, semakan laporan) dan storan perbualan pengguna berdaftar. Perlu diukur.

## 8. Tambahan untuk developer (disahkan sebagai nilai permulaan, boleh dilaras semasa pembinaan)

### 8.1 Endpoint dan kod ralat tambahan
- PATCH /api/profile: sunting profil
- DELETE /api/consents/saving: tarik balik persetujuan simpan (ruangan sedia ada dipadam atau ditanya)
- DELETE /api/consents/audit: tarik balik persetujuan audit kualiti; POST /api/consents/audit untuk memberi persetujuan kemudian
- POST /api/rooms/{id}/continue: sambung ruangan lama dengan ringkasan bawa-ke-depan (dikira 1 ruangan baharu)
- Mod `explain_more` memerlukan medan `message_id` sasaran
- Kod ralat: 400 input tidak sah, 401 belum log masuk, 403 bukan pemilik ruangan, 404 tiada, 429 kuota atau had kos, 503 Marketing Tools sibuk (kill switch)
- Admin: akses melalui token admin dalam pembolehubah persekitaran, tidak pernah dalam kod, ditambah Cloudflare Access yang hanya membenarkan emel Faz; akaun pengguna Faz ialah akaun biasa tanpa peranan admin (Faz 2026-12-23)

### 8.2 Nilai konfigurasi lalai untuk mula membina
Had ruangan disimpan (100) dan tempoh padam akaun tidak aktif (12 bulan) sudah ada dalam bahagian 6; tidak diulang di sini.
| Kunci | Nilai lalai | Status |
|---|---|---|
| inactive_room_close_minutes | 120 | Disahkan (nilai permulaan) |
| max_input_length_chars | 2000 | Disahkan (nilai permulaan) |
| model_haiku, model_sonnet | ID model dari dokumen 8 bahagian kos, ditetapkan dalam konfigurasi | Disahkan (nilai permulaan) |

### 8.3 Perkara terkawal ruang lingkup
- Persetujuan simpan perbualan wajib untuk mendaftar; jika ditolak, pendaftaran tidak diteruskan dan tiada akses (mod awam ditutup semasa beta)
- Embedding diproses oleh penyedia luar (calon: Voyage AI voyage-4, bersyarat ujian soalan Bahasa Melayu); teks ringkasan dihantar kepadanya, maka penyedia mesti disenaraikan dalam notis privasi
- Hosting: pgvector dalam pangkalan data yang sama (AWS ap-southeast-5); Railway proxy berada di wilayah Singapore (Railway tiada wilayah Malaysia) dan mesti didedahkan dalam notis privasi
