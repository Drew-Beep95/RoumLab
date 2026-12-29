# Laporan semakan bulanan KB, 2026-11

Dijalankan 2026-11-01 secara berjadual. Semua calon BELUM diterima: Faz perlu meluluskan, dan penyemak bebas penuh (semua sumber dibuka semula, termasuk yang tidak dapat dibuka dalam run ini) masih diperlukan sebelum masuk `kb-data/`. Tiada fail `kb-data/`, `docs/` atau cabang `main` diubah. Fail calon: `kandidat-harga-kawalan-2026-11.csv` (10 baris, skema 15 lajur, lulus `kb_loader.tables.validate_row`).

## 1. Ringkasan dapatan

1. **Percanggahan besar tentang kawalan harga telur.** Kenyataan media KPKM bertarikh 30 Apr 2025 (dihoskan di laman KPDN) menyatakan kawalan harga telur ayam ditamatkan berkuat kuasa 1 Mei 2025, subsidi turun kepada RM0.05 sebiji dan tamat 1 Ogos 2025, tanpa angka siling. Penyemak bebas membuka PDF itu dan mengesahkan ayat dan tarikh. Tetapi Kosmo dan Sinar Harian (3 Mei 2025) melapor Menteri berkata kawalan harga masih terpakai selepas subsidi dikurangkan. Nota baris sedia ada (`fnb-bahan-mentah-pricecatcher.csv`, siling lama telur) berkata tiada kenyataan rasmi tentang tarikh tamat siling dan menganggar sekitar 1 Ogos 2025; kenyataan KPKM kini menunjukkan 1 Mei 2025. Itu perkara terbuka (a) dalam bahagian 2.3 dokumen 1.
2. **SHMMP Deepavali 2026** (4 hingga 10 Nov 2026): 11 barang, ayam dan telur tiada. Santan dan ubi kentang China ialah tambahan berbanding 9 barang tahun 2025. Tiada angka harga maksimum dalam laporan yang dapat dibuka.
3. **SHMMP Aidilfitri 2026**: bukti tambahan Kosmo (23 daripada 27 barang dinamakan, ayam dan telur tiada antaranya, empat barang tidak dinamakan). Perkara terbuka (b) kekal separa, belum selesai.
4. **Harga gula, minyak masak paket, tepung gandum dan ayam**: tiada perubahan atau kenyataan baharu yang ditemui dalam carian run ini (hasil carian gula hanya artikel lama). Baris sedia ada tidak disentuh. Ini bukan bukti harga tidak berubah.
5. Harga telur pasaran Ogos 2026 (blog ManaMurah memetik PriceCatcher): gred A RM15.05, B RM14.49, C RM13.76 sepapan, Anggaran.

## 2. Perbandingan dengan KB semasa dan angka

| Perkara | KB semasa | Calon | Sumber, tarikh, jenis, status |
|---|---|---|---|
| Tamat kawalan harga telur | tarikh tamat tiada kenyataan rasmi, Anggaran sekitar 1 Ogos 2025 | 1 Mei 2025 menurut KPKM | https://www.kpdn.gov.my/images/2025/pengumuman/umum/HALA%20TUJU%20SUBSIDI%20DAN%20KAWALAN%20HARGA%20TELUR%20AYAM/30.4.2025%20KENYATAAN%20MEDIA%20HALA%20TUJU%20HARGA%20KAWALAN%20DAN%20SUBSIDI%20TELUR%20AYAM%20FINAL%20VER.2.pdf , 2025-04-30, Rasmi, baris Tiada data (tiada angka), disahkan penyemak |
| Menteri kata masih dikawal | tiada | dua laporan bercanggah | https://www.kosmo.com.my/2025/05/03/kpdn-beri-jaminan-tiada-kenaikan-harga-telur-ayam/ dan https://www.sinarharian.com.my/article/726405/berita/nasional/harga-telur-kekal-dikawal-walaupun-subsidi-dikurangkan---kpdn , 2025-05-03, Media, Anggaran, bercanggah |
| Subsidi tamat 1 Ogos 2025 | sudah ada | pengesahan tambahan | https://berita.rtm.gov.my/nasional/senarai-berita-nasional/senarai-artikel/harga-telur-ayam-kekal-murah-tanpa-subsidi/ , 2025-08-01, Media, Anggaran |
| Telur gred A, B, C purata sepapan 17 Ogos 2026 | PriceCatcher Sep 2026 sudah ada | RM15.05, RM14.49, RM13.76 | https://manamurah.com/blog/kenapa-harga-telur-terus-naik-2026 , 2026-08-18, Blog, Anggaran. Blog tulis 30 biji sepapan dan 619 hingga 1,290 premis seminggu; tarikh kemas kini halaman bercanggah (26 Okt atau 18 Ogos 2026) |
| SHMMP Deepavali 2026 | skim 2025 sahaja | 11 barang, tiada ayam atau telur | https://berita.rtm.gov.my/nasional/senarai-berita-nasional/senarai-artikel/11-barangan-disenarai-dalam-shmmp-deepavali-mulai-4-hingga-10-nov/ , 2026-10-29, Media, Anggaran. Disokong https://utusansarawak.com.my/shmmp-deepavali-berkuat-kuasa-4-10-november-libatkan-11-jenis-barangan/ (tidak dibuka semula penyemak) |
| SHMMP Aidilfitri 2026 | satu blog sahaja | Kosmo | https://www.kosmo.com.my/?p=914410 , 2026-03-10, Media, Anggaran |
| Status barang kawalan KPDN | tiada | ayam (warta 15 Jan 1996) dan telur (warta 7 Jun 2018) barang kawalan, tiada harga maksimum dalam dokumen | https://www.kpdn.gov.my/images/2024/lain-lain/SENARAI%20BARANG%20KAWALAN.pdf , tiada tarikh terbit, Rasmi, Anggaran |
| Komisen rasmi Shopee | Tiada data | kekal Tiada data; SST 8% atas komisen berkuat kuasa 1 Feb 2026 menurut blog | https://www.bigseller.com/blog/articleDetails/shopee-marketplace-commission-fee.3391.htm , terbit 2025-06-13, Blog, Anggaran |

## 3. Bercanggah atau belum pasti

- Kenyataan KPKM (kawalan tamat 1 Mei 2025) lawan Menteri dalam Kosmo dan Sinar Harian 3 Mei 2025 (masih terikat harga kawalan). Mungkin "kawalan" dalam laporan media merujuk pemantauan di bawah Akta 2011, tetapi itu tafsiran, bukan dalam sumber. Tidak diputuskan; kedua-duanya dicatat.
- Kosmo Aidilfitri 2026 menulis 13 turun dan 9 kekal, tetapi senarai dalam artikel hanya 12 turun dan 10 kekal.
- RTM 1 Ogos 2025 tidak konsisten tentang sama ada telur gred khas sudah diperkenalkan.
- Utusan Sarawak (Deepavali 2026) menyebut bawang merah besar dalam dua senarai Sabah.

## 4. Tidak dapat dicapai

- **PriceCatcher terkini (skop 2):** WebFetch ke open.dosm.gov.my gagal dua kali (kebenaran capaian tidak dijawab kerana run tanpa pengguna). Mengikut peraturan dua kali gagal, berhenti; tiada curl atau muat turun lain. Fail `fnb-bahan-mentah-pricecatcher.csv` tidak dikemas kini; data Sep 2026 sedia ada kekal dan tiada baris Okt 2026 dicalonkan. Satu-satunya angka terkini ialah blog ManaMurah (Anggaran).
- Halaman rasmi Shopee Seller Education Hub (artikel 6799 dan 16038) tidak memaparkan kandungan (hanya metadata); komisen rasmi kekal Tiada data. Tiada pintasan dicuba.
- Sabah Media 10 Sep 2025 (perkara terbuka c) tidak dicuba semula. Senarai penuh SHMMP Krismas 2025 tidak ditemui; senarai penuh Aidilfitri 2026 dengan empat barang tidak dinamakan tidak ditemui. Status siling ayam standard 2026 kekal Tiada data.
- DOSM Perdagangan Borong dan Runcit Ogos 2026 (siaran 2026-10-09): jumlah RM173.0 bilion, runcit RM71.7 bilion. Tiada pecahan pakaian atau makanan, jadi jurang Fesyen "jualan runcit pakaian DOSM" kekal Tiada data. Tidak dicalonkan kerana di luar had kedalaman data. Atribusi jika dipakai kelak: DOSM, https://www.dosm.gov.my/uploads/release-content/file_20261009103626.pdf .

## 5. Penyemak bebas

Satu subagent membuka semula setiap URL sumber tanpa melihat proses penyelidikan. Tiada isu Kritikal, tiada angka direka, tiada salinan 12 perkataan atau lebih. Pembetulan yang dipakai pada CSV: bacaan KPKM disahkan; gred khas telur tidak konsisten; telur sepapan 30 biji dan tarikh halaman bercanggah; Utusan Sarawak dan RTM Aidilfitri diberi URL dan ditanda tidak dibuka semula; kiraan 13/9 lawan 12/10; skop senarai barang kawalan; tarikh terbit BigSeller 2025-06-13; "pakaian muslim" dibuang kerana blog tidak menyebutnya. Tidak dapat disahkan: halaman Shopee rasmi (kosong), Utusan Sarawak dan RTM Aidilfitri (tidak dibuka). Penyemak ini ialah semakan awal; semakan penuh sebelum masuk KB masih wajib.

## 6. Keputusan Faz (2026-11-07) dan baki

1. Status: Bersumber bila sumbernya Bersumber, Anggaran dahulu bila belum pasti. Dipakai pada CSV: kenyataan KPKM, laporan RTM 1 Ogos 2025 dan senarai SHMMP Deepavali 2026 kini bernota status sumber Bersumber (baris tanpa angka kekal Tiada data dalam lajur status kerana pemuat mewajibkannya); laporan Menteri, Aidilfitri 2026 separa, senarai KPDN tanpa tarikh, blog ManaMurah dan Shopee kekal Anggaran.
2. Semakan berjadual untuk status harga kerajaan ialah keutamaan; harga laporan pengguna tidak bercampur dengan data kerajaan. PriceCatcher Okt 2026 masih tidak dikemas kini kerana capaian open.dosm.gov.my disekat dalam run berjadual; Faz perlu membenarkan laman itu untuk tugas berjadual.
3. Baki: terima atau tolak setiap calon selepas penyemak bebas penuh; cara kemas kini ada dalam `kb-candidates/README.md`.
