# Nota: pelan seni bina data untuk marketing research (2026-12-28)

Status: cadangan. Faz setuju ia ditulis (2026-12-28). Peraturan, kod dan data belum diubah. Setiap pindaan dalam bahagian 6 perlu Setuju Faz secara berasingan. Visi jangka panjang ada dalam `nota/nota-visi-simulasi-2026-12-28.md`; nota ini memperincikan susunan datanya.

## 1. Matlamat
- Agent menjawab soalan marketing research tentang pasaran dan manusia dengan lengkap dan cepat.
- Sasaran sekurang-kurangnya 80% pada set soalan tetap. Angka ini sasaran, belum diukur.
- Data disimpan dalam format biasa supaya model AI boleh ditukar.

## 2. Satu label untuk semua data
Lajur sedia ada dalam `kb-data/README.md` kekal. Tambahan yang dicadangkan:

| Label | Nilai |
|---|---|
| topik | pasaran, pelanggan, peniaga, harga, kos, saluran, musim, pesaing |
| tempat | Malaysia, negeri atau daerah |
| jenis_pelanggan | senarai tetap, ditentukan semasa percubaan F&B |
| kekuatan_bukti | Kuat, Sederhana, Lemah, Andaian |

Data bersambung melalui label yang sama. Pangkalan graf berasingan tidak diperlukan sekarang.

## 3. Empat stor

| Stor | Isi | Keadaan hari ini |
|---|---|---|
| Fakta | angka dengan sumber, tarikh, status | `kb-data/` (CSV) |
| Ilmu | kaedah marketing dan psikologi | `docs/10-kb/`, nota psikologi dan ilmu marketing |
| Pengguna | profil dan nota setiap pengguna, diasingkan | dibina, ikut peraturan 5 |
| Corak | kiraan gabungan tanpa identiti | `app/belajar.py`, suis mati |

Data tingkah laku manusia disimpan sebagai corak kumpulan dengan kekuatan bukti, bukan andaian tentang seseorang. Kajian sedia ada: `nota/nota-psikologi-dan-watak-2026-12-25.md` bahagian 2 dan 3.

## 4. Aliran jawapan
1. Kod mengenal industri, topik, tempat dan jenis pelanggan daripada soalan.
2. Kod mengambil rekod berlabel sepadan sahaja.
3. Claude menjawab daripada rekod itu.
4. Kod menyemak angka, sumber dan status.
5. Soalan yang tiada data direkod sebagai jurang, dan jurang itu menentukan data yang dikumpul seterusnya.

## 5. Cara ukur 80%
Set tetap 50 soalan marketing research (cadangan), berasingan daripada ujian 20 soalan dalam `app/set_ujian.py`. Setiap jawapan dinilai:

| Nilai | Maksud |
|---|---|
| Betul | menjawab soalan dengan angka atau fakta bersumber |
| Jujur tiada data | tidak meneka, menyatakan jurang dan memberi langkah mencari |
| Salah | angka atau fakta salah, direka atau tidak menjawab soalan |

Dua angka dilaporkan: bahagian yang tidak salah, dan bahagian yang Betul. Sasaran 80% dicadangkan untuk Betul; angka direka mesti sifar. Tanpa dua angka, agent boleh nampak tepat hanya kerana kerap berkata tiada data.

## 6. Cadangan pindaan peraturan (belum diluluskan)

| No | Cadangan | Syarat |
|---|---|---|
| P1 | Pengguna boleh mencatat apa yang laku atau tidak laku beserta sebabnya | persetujuan berasingan, boleh lihat, ubah, padam |
| P2 | Peniaga boleh mencatat tingkah laku pelanggan yang diperhatikan, sebagai kumpulan | tanpa nama atau butiran pengenalan, tanpa kategori sensitif |
| P3 | Soal selidik yang responden jawab sendiri | notis dan persetujuan responden, tanpa identiti, 18 tahun ke atas, peguam |
| P4 | Hidupkan belajar tanpa identiti | peguam setuju dahulu; sekurang-kurangnya 5 pengguna berbeza |
| P5 | Agent boleh memakai corak gabungan (kini kajian dalaman sahaja) | selepas P4; dilabel laporan pengguna, belum disahkan; peguam |

Kekal ditutup: scraping dan memintas sekatan; angka direka; data peribadi pelanggan atau pekerja; IC, telefon, akaun bank atau kad; kategori sensitif. Persetujuan pengguna tidak boleh mewakili orang lain atau membatalkan terma platform. Ini nota perancangan, bukan nasihat undang-undang.

## 7. Urutan cadangan
1. F&B dahulu kerana datanya paling banyak (jumlah dalam papan status dokumen 1).
2. Tulis 50 soalan F&B dan ukur agent sekarang sebagai garis asas.
3. Tambah label topik, tempat dan jenis pelanggan.
4. Kumpul data pasaran dan pelanggan F&B mengikut jurang daripada langkah 2, dengan penyemak bebas.
5. Ukur semula. Jika berkesan, ulang untuk industri lain.

## 8. Untuk disambung dengan Faz
- Setuju atau tolak P1 hingga P5, satu per satu.
- Siapa pengguna sasaran 50 soalan itu dan soalan apa yang mereka selalu tanya.
