# app (prototaip dalaman, tanpa model dan tanpa API)

Langkah pertama pembinaan: carian KB berasaskan kata kunci. Keluaran ialah rekod dan baris data, bukan kad atau jadual perbandingan; jawapan ayat ialah kerja model kelak (keputusan Faz 2026-10-03). Menggunakan pemuat dalam `../kb-loader` untuk membaca dokumen 10.

| Fail | Fungsi |
|---|---|
| `kb.py` | Muat rekod KB dan nama industri |
| `search.py` | Padan industri dan bahagian (alias dan kata kunci awal, tambah daripada log soalan tak terjawab) |
| `record.py` | Bina rekod bersih daripada rekod KB: angka, sumber, tarikh, Status; medan kosong jadi "tiada data" (menggantikan kad) |
| `kbdata.py` | Baca `kb-data/**/*.csv` dan padan baris dengan soalan (kategori atau jenis kos); had 15 baris dan jumlah sebenar dilapor |
| `kamus/` | Kamus produk (`kamus.json`, Melayu dan Inggeris sahaja), pembaca `baca.py`, pengecam nombor dan kad identiti nombor `nombor.py` (pintu angka, ekstraksi unjuran, nilai carta) dan semakan dokumen `dokumen.py`; alias kategori, nama bulan, frasa basi dan istilah sah penapis nasihat tinggal di sini sahaja |
| `context.py` | Bungkus rekod dan baris data menjadi teks bersih (status, sumber, tarikh) untuk model kelak |
| `build_page.py`, `page_template.html` | Jana halaman cuba satu fail HTML (data KB tertanam) |
| `tests/test_kamus.py`, `tests/test_nombor.py`, `tests/test_semakan_dokumen.py` | Ujian kamus, pengecam nombor dan semakan dokumen |
| `tests/test_search.py`, `tests/test_kbdata_engine.py` | Ujian carian, perbandingan bahagian sama, baris kb-data dan teks konteks |

## Guna
```
python3 -m unittest discover -s app/tests -t . -v
python3 -m app.build_page out/page.html
```

## Nota
- Carian ialah padanan kata kunci, bukan carian semantik (embedding perlukan kunci API, ditangguh).
- Alias industri dan kata kunci bahagian ialah padanan awal yang ditulis semasa pembinaan; belum disahkan dengan soalan sebenar.
- Logik carian dalam halaman cuba ialah salinan JS bagi `search.py`; versi Python yang diuji ialah sumber kebenaran.
- Bahagian yang memerlukan model (ringkasan, analisis, brainstorming, "Terangkan lebih lanjut") belum ada; ditambah kemudian.


## Aliran tiga dimensi (F&B dahulu)
`app/flow.py`: soalan "nak buka" bertanya cara jual (model daripada bahagian 13), papar kad modal model itu sahaja, lesen dan risiko, kemudian tambah rekod negeri bila lokasi diketahui. Laman dalaman (command room) menawarkan senarai negeri dan daerah serta butang GPS (`app/pilih_tempat.py`, titik akhir `/api/lokasi/gps` bagi admin; negeri tanpa baris KB jadi jawapan umum Malaysia); saluran soalan (`app/channel.py`) bertanya negeri sebagai soalan biasa dalam sembang, sekali pada mesej pertama ruangan, dan mengambil lokasi daripada `app/pilih_lokasi.py` (nama negeri KB dipadankan oleh `flow.negeri_kb`, negeri tanpa baris dianggap langkau). `app/amaran.py` mengira tahap amaran (risiko, boleh ditangani, kesesuaian) daripada kod sahaja dan disambung ke saluran soalan oleh `app/channel.py` (`_teks_amaran`): modal dikenal `app/modal_pengguna.py` dan disimpan disulitkan dalam `rooms.user_capital`; amaran hanya untuk aliran F&B dengan model dipilih. Industri lain ditambah dalam `FLOW_INDUSTRIES` selepas format senarai model bahagian 13 disahkan.


## Pelayan dashboard (SQLite)
`python3 -m app.server` (lalai 127.0.0.1:8765; halaman awam di `/`, bilik kerja di `/internal`, data dalam `data/metrics.db` yang diabaikan git). Token admin hanya dalam pemboleh ubah `ADMIN_TOKEN`; hos bukan localhost memerlukan token sekurang-kurangnya 20 aksara dan satu daripada `--percaya-proksi` atau `--tanpa-proksi`. Bilik kerja dibuka dengan log masuk di `/internal`. Hanya kiraan disimpan (lihat dokumen 8). Ujian: `tests/test_metrics.py`, `tests/test_server.py`, `tests/test_docs.py`.

## Enjin dikongsi dan bilik kerja dalaman
`engine.js` dan `engine.css` ialah enjin market research yang dikongsi: halaman awam (`page_template.html`, `python3 -m app.build_page`) dan bilik kerja dalaman (`internal/command-room.html`, `python3 -m app.build_command_room`). Fail bilik kerja diedit di tempat; skrip bina menyuntik data KB, enjin, CSS enjin dan senarai jabatan daripada dokumen 12. Papan membaca pangkalan akaun sebenar melalui pelayan; tiada data contoh. `misi.py` mencadang misi daripada data sebenar dan menyimpan keputusan Faz (disulitkan) dalam pangkalan `--uji-db`; ia juga memegang pembetulan Faz dan laporannya. `sandaran.py` membuat dan memulihkan satu fail disulitkan (`MESSAGES_KEY`) bagi kedua-dua pangkalan. `emel.py` menghantar emel melalui Resend dan `mula.py` ialah pintu mula di hos (`nota/nota-deploy-ujian-2026-12-25.md`). Di belakang Railway guna `--percaya-proksi --kepala-ip X-Real-IP`. Portal isu bilik kerja: `portal.py` (jadual A.1 dan teks arahan salin) dan `health_check.py` (`python3 -m app.health_check` menjalankan ujian, menulis `out/health.json` dan menjana semula bilik kerja). `ringkas.py` (`python3 -m app.ringkas`) menjana indeks ringkas setiap jabatan ke `out/indeks/` daripada dokumen 12 dan Lampiran B, dengan had 1500 aksara dan cap sumber.


## Perubahan 2026-10-03
- `card.py` dan `compare.py` dibuang. Dua industri dengan kata banding hanya memulangkan bahagian sama untuk kedua-duanya (bahagian demi bahagian), tanpa jadual ringkasan; perbandingan dalam ayat ialah kerja model.
- `kb-data/**/*.csv` kini dibaca enjin (`kbdata.py`). Soalan yang menyebut kategori (contoh "cloud kitchen") atau jenis kos (modal, sewa, komisen, lesen) mengembalikan baris data dengan label status; soalan kos tanpa bahagian dinyatakan memaparkan baris data sahaja.
- Logik carian JS (`engine.js`) kekal salinan bagi `search.py`; keputusan dibandingkan secara manual untuk 6 soalan dan sepadan.

## Saluran soalan, laluan A dan B (model palsu dalam ujian)
`channel.py` menyambung `gate.py`, `safety.py`, `orchestrator.py`, `data_agent.py`, jawapan model, `validation.py` dan `disclaimer.py`; butiran aliran ada dalam docstring modul itu dan dokumen 7. Modul laluan B: `analysis_b.py` (satu panggilan Sonnet atau Haiku, carta daripada `figure`), `projection.py` (Unjuran Pendapatan, kod), `industry_compare.py` (Perbandingan Dua Industri, kod tarik medan) dan `validation.py` (semakan kod dan semakan dakwaan Haiku untuk laporan penuh). `answer_a.py` ialah laluan A. `style.py` memegang prompt, penapis dash dan semakan bentuk soalan. Ujian model palsu dalam `tests/` (contoh `test_channel_b.py`); set soalan emas regresi dalam `tests/test_golden.py`.

## API akaun dan panel admin (peringkat 1b)
`api.py` (tiada HTTP, diuji terus), `server.py` (kuki, IP, log masuk admin), `tetapan.py` (suis), `pantau.py` (kiraan papan) dan `uji_dalaman.py` (sembang ujian). Jalankan dengan `--akaun-db data/akaun.db --uji-db data/ujian.db --outbox data/outbox.txt` serta `MESSAGES_KEY`, `TOTP_KEY` dan `ADMIN_TOKEN` dalam persekitaran; butiran dalam dokumen 8 bahagian 4.1.

## Skrin pengguna (`web/`)
Bina sekali selepas setiap perubahan: `cd web && npm ci --ignore-scripts && npm run build`. Kemudian tambah `--web web/dist` pada arahan di atas dan buka `http://localhost:8765/`; prototaip halaman lama diganti oleh skrin ini. Hanya `localhost` atau HTTPS berfungsi kerana kuki sesi `Secure`. Pautan pengesahan emel ada dalam fail `--outbox`. Senarai skrin dan yang belum ada: dokumen 11 bahagian 7.10.

Ujian skrin: `python3 web/uji/skrin.py` selepas binaan (arahan dan pilihan di awal fail itu).

## Peraturan tetap sebagai ujian
`tests/test_rules.py` menguatkuasakan sebahagian peraturan tetap (dokumen 4 dan `CLAUDE.md` di akar repo): tiada alat pengikis atau rangkaian luar dalam kod, enjin hanya hantar ke pelayan sendiri, sumber platform hanya sebagai notis rasmi, kb-data tiada emel atau IC, halaman awam ada disclaimer. Jangan lemahkan ujian untuk meluluskan kod.
