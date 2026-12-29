# Marketing Tools KB loader (skrip pemuat)

Keputusan Faz 2026-10-03: satu pemuat, dua laluan (dokumen 6 bahagian 4.4). Ini skrip belakang tabir, bukan skrin dan bukan otak produk; AI menaakul sendiri menggunakan data yang dimuat.
- **Laluan 1 (teks):** dokumen 10 ke pgvector. Sudah ada (huraian di bawah).
- **Laluan 2 (jadual):** CSV dalam `../kb-data/` ke jadual SQL (angka berjadual dan sejarah harga). Dibina 2026-10-08 untuk demo (SQLite); PostgreSQL belum diuji. Skema CSV dan peraturannya ada dalam `../kb-data/README.md` dan diuji dalam `app/tests/test_kbdata.py`. Fail CSV sedia ada: `fnb-cafe-kecil.csv`, `fnb-gerai-pasar-malam.csv`, `fnb-kedai-makan-kecil.csv`, `fnb-cloud-kitchen.csv`, `fnb-bahan-mentah-pricecatcher.csv`.

Peraturan utama: setiap industri mesti ada bahagian 1 hingga 16 tepat sekali; semua industri dalam daftar `kb_loader/industri.json` dan 6 negara wajib ada.

Laluan 1 membaca folder `docs/10-kb/` (atau satu fail; fail digabung ikut nama dan gabungan itu sama persis dengan dokumen 10 lama, lihat `kb_loader/source.py`), memecahkannya kepada rekod, memetakan baris cap (BM) ke medan English
(dokumen 6 bahagian 4.2 dan 4.6), menyemak peraturan, memecahkan kepada chunk (kira-kira 500 token), dan (langkah 4)
membuat embedding dan menyimpan ke PostgreSQL dengan pgvector.

## Pementasan calon setempat (belum diluluskan)
Untuk semakan manusia tanpa rangkaian atau penerbitan, gunakan pilihan khusus ini:
```
python3 -m kb_loader.cli --input ../docs/10-kb --stage-candidate staging/calon-2026-10
```
Direktori destinasi mesti belum wujud. Muatan kali kedua dengan input dan hasil sama menggunakan artifak sedia ada tanpa menulis ganti; input berlainan, artifak diubah, atau calon yang telah disunting akan ditolak dengan ralat. Hasilnya ialah `candidate-chunks.jsonl`, `candidate-report.json` dan `candidate.json`. Manifest merekod hash SHA-256 input, masa UTC, sumber yang sudah tercatat dalam input apabila ada, keputusan pengesahan, serta medan penyemak bebas dan kelulusan Faz yang kosong/tidak diluluskan.

Pementasan hanya menyediakan bahan untuk semakan. Ia tidak mengambil atau membuka sumber, tidak memanggil embedding, tidak menulis pangkalan data dan tiada arahan yang meluluskan atau menerbitkan calon. Calon mesti kekal tidak diluluskan sehingga penyemak bebas membuka semula setiap sumber dan melengkapkan semakan, kemudian Faz memberikan kelulusan secara berasingan. `--stage-candidate` tidak boleh digabungkan dengan `--embed`. Jangan anggap pementasan sebagai kebenaran untuk memasukkan data ke KB aktif.

## Status
| Langkah | Apa | Status |
|---|---|---|
| 1 | Parse dokumen 10 kepada rekod | Diuji dengan dokumen sebenar: 176 industri + 6 negara + 4 kumpulan rangka kerja = 186 rekod |
| 2 | Peta label cap BM ke medan English, kira status | Diuji (34 ujian dalam `test_loader.py`) |
| 3 | Peraturan pengesahan, chunking | Diuji (ujian 43 hingga 48, 55, 56 dalam dokumen 9 dan lain-lain) |
| 3a | Pementasan calon setempat, bukan penerbitan | Artifak berasingan dengan hash input dan gerbang kelulusan manusia; tiada embedding atau upsert |
| 4 | Embed (Voyage) dan simpan (pgvector) | DITULIS TETAPI BELUM DIUJI: tiada kunci Voyage dan pangkalan data semasa pembinaan. Hanya `plan_upserts` (logik versi) diuji |
| Laluan 2 | CSV `kb-data/` ke jadual SQL | Diuji dengan data sebenar pada SQLite (demo): pengesahan, sejarah versi, tiada pemadaman. Skema PostgreSQL `schema_tables.sql` BELUM DIUJI pada pangkalan sebenar |

## Guna Laluan 1 (langkah 1 hingga 3, tiada rangkaian)
```
python3 -m kb_loader.cli --input ../docs/10-kb --out out --as-of 2026-10-01
python3 -m unittest discover -s tests -v      # tetapkan APP_DOC10=/laluan/ke/dokumen10.md jika fail tiada di ../
```
Hasil: `out/chunks.jsonl` (satu chunk setiap baris) dan `out/report.json` (ringkasan, ralat, amaran).
Jika ada ralat, kod keluar 1 dan tiada apa dimuat.

## Guna Laluan 2 (CSV ke SQLite, demo, tiada rangkaian)
```
python3 -m kb_loader.cli --load-tables ../kb-data --sqlite demo-kb.sqlite --as-of 2026-10-08
```
Pengesahan sama seperti `app/tests/test_kbdata.py` (lajur, status, jenis sumber, Bersumber hanya sumber kukuh bertarikh, Tiada data tanpa nilai, tiada sengkang em atau en, kunci tidak berganda). Jika ada satu ralat, kod keluar 1 dan tiada apa dimuat. Kunci baris ialah item, jenis_kos, peringkat, industri, kategori, menu dan tempoh_data, jadi bulan atau harga baharu ialah baris baharu. Baris yang kandungannya berubah mendapat versi baharu, versi lama kekal (`superseded_by`), dan jadual `kb_cost_current` hanya menunjukkan versi terkini. Pemuat tidak pernah memadam baris; baris dalam pangkalan yang tiada dalam CSV hanya dilapor (`missing_in_csv_not_deleted`). Menjalankannya dua kali dengan CSV yang sama tidak mengubah apa-apa. PostgreSQL: `--load-tables` belum menyokongnya; skema ada dalam `schema_tables.sql`.

## Langkah 4 (apabila ada kunci dan pangkalan data)
1. `psql "$APP_DB_URL" -f schema.sql`
2. `export VOYAGE_API_KEY=...` dan `export APP_DB_URL=postgresql://...`
3. `python3 -m kb_loader.cli --input ../docs/10-kb --embed`
Hanya rekod yang kandungannya berubah akan di-embed semula. Versi lama kekal dan `superseded_by` menunjuk kepada versi baharu;
carian mesti menapis `superseded_by IS NULL`.

## Perkara yang developer mesti sahkan
- Bilangan token ialah anggaran (`CHARS_PER_TOKEN = 3.5`), bukan pengira token sebenar. Semak had chunk dengan tokenizer Voyage jika perlu.
- Panggilan `voyageai.Client.embed` mengikut dokumentasi rasmi (2026-10-01) tetapi belum dijalankan.
- Ujian embedding 20 hingga 30 soalan Bahasa Melayu (dokumen 1 bahagian 2.3) mesti dibuat sebelum model dikunci (lalai kini `voyage-4`; tukar dengan pembolehubah `APP_EMBEDDING_MODEL`; `voyage-multilingual-2` tidak menyokong parameter dimensi, jadi buang `output_dimension` jika menggunakannya).
- `as_of` mempengaruhi status `stale`: jalankan semula pemuat setiap bulan supaya rekod lapuk ditandakan.

## Peraturan utama (ringkas)
- Rekod tanpa Data setakat, Jenis sumber, atau (Semak seterusnya atau Tarikh semakan) ditolak.
- Tarikh tidak diketahui kekal `unknown` dan status `estimate`; tarikh tidak pernah direka.
- Angka dalam baris Maksud dan Implikasi mesti wujud dalam bahagian itu. Salinan 12 perkataan berturut-turut ialah amaran (ralat dengan `--strict-copy`).
- Rekod `regulatory` disemak setiap bulan, lain-lain setiap 3 bulan; jika Tarikh semakan ada, `next_review` dikira, bukan dibaca.
- Rangka kerja dikecualikan daripada keperluan cap tarikh.
