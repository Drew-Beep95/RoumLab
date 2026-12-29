# Nota serah terima: sesi 2026-12-21

Untuk chat baharu. Ini nota rujukan, bukan keputusan; keputusan ada dalam dokumen 14. Repo ialah sumber dan Project ialah salinan.

## Keadaan sebenar (2026-12-21; commit terakhir ada dalam `git log`)
- Ujian: 1060 ujian app dan 60 ujian kb-loader lulus.
- Chat kerja terakhir sebelum jeda ialah 2026-11-30 (KB industri 3 Kecantikan dan 4 Wangian siap). Selepas itu: 2026-12-01 semak status, 2026-12-07 Faz tanya sama ada pelan ini pelan mula yang sebenar (cadangan: tunjuk jawapan contoh kepada 3 hingga 5 pemilik PKS; Faz tangguhkan), 2026-12-20 soalan akaun GitHub sahaja. Kerja besar berlaku pada 2026-12-21.
- Hala tuju yang Faz putuskan 2026-12-21: web app mobile-first, terbuka kepada seluruh Malaysia (pengguna tunggal), harga RM39 (tunggal) dan kira-kira RM1,199 (syarikat) ditahan, akaun pelajar Fasa 2, tema ungu dikunci (dokumen 11 bahagian 7).

## Siap pada 2026-12-21 (semua dalam repo, diuji)
1. Akaun: emel, kata laluan (hash scrypt), nama pengguna, ID pengguna, nama bisnes, pengesahan emel, set semula kata laluan (`app/auth.py`). Peraturan 5 diubah.
2. 2FA TOTP pilihan dengan rahsia disulitkan Fernet dan 10 kod pemulihan (`app/totp.py`).
3. GPS dan lokasi: modul sempadan geoBoundaries dengan 166 daerah DOSM, satu lokasi bagi setiap soalan (`app/lokasi.py`, `app/pilih_lokasi.py`), draf teks persetujuan lokasi (dokumen 4, belum disemak peguam); senarai pilihan dan butang GPS dibina dalam bilik kerja sahaja (`app/pilih_tempat.py`), pintu awam ditutup.
4. Nota perpustakaan kaedah berfikir, disemak bebas sekali (`nota/nota-perpustakaan-kaedah-2026-12-21.md`).
5. Kuota baharu: 8 ruangan sebulan dalam 500,000 token sebulan (kira-kira 62,500 setiap ruangan), tiada had bilangan mesej, reset bulan kalendar waktu Malaysia (lalai, mudah diundur). Satu ruangan boleh banyak topik. Kod `app/limits.py`, `app/quota.py`, `app/gate.py` dan ujian sudah ikut; dokumen 2, 7, 8 sudah ikut.
6. Struktur agent: agent besar (satu bagi setiap akaun, konteks akaun) dan agent ruangan (satu bagi setiap slot) ditulis dalam dokumen 7. Pengguna boleh buka semula ruangan lama sendiri; agent tidak membaca ruangan lama sendiri dan memakai nota ruangan hanya bila pengguna minta. Memanggil agent tertentu: ditangguh.

## Belum siap
- Lajur nota, topik aktif dan lokasi dalam jadual `rooms`, jadual `messages` dan `business_profiles`: dibina 2026-12-22 (`app/messages.py`, `app/profil.py`); sambungan ke saluran soalan belum.
- Saluran soalan sudah memakai `app/pilih_lokasi.py` dan tidak bertanya lokasi (disambung 2026-12-22, dokumen 16).
- Skrin, penghantar emel sebenar dan notis privasi.
- Tugas Faz: kunci `TOTP_KEY` dan `MESSAGES_KEY` di Railway, kunci API Claude, hosting AWS, nama produk dan domain, semak draf persetujuan lokasi, cara bantuan bila telefon dan kod pemulihan hilang.
- Tahap amaran (`app/amaran.py`) disambung ke saluran soalan 2026-12-22: modal dikenal kod (`app/modal_pengguna.py`), disimpan disulitkan dalam `rooms.user_capital`, amaran hanya untuk aliran F&B. Belum diputuskan: sama ada jawapan kewangan pengguna boleh disimpan dalam profil (peraturan 5).
- KB: industri 5 hingga 11 belum ada data kos; konflik yuran Shopee (3.78 peratus atau 2.16 peratus) dan alias "salon" masih terbuka.
- Diparkir atas arahan Faz: ujian dengan 3 hingga 5 pemilik PKS dan 29 soalan peguam. Jangan tanya.

## Salinan Project (selesai 2026-12-21)
Semua dokumen dan nota dalam Project sudah selaras dengan repo (45 fail, `python3 -m app.sync_manifest` memberi 0 perlu disalin). Dokumen 1, 2, 3, 6, 7, 8 dan 14 dikemas kini melalui edit blok; dokumen 4, 11, 12 dan nota developer sudah terkini. Ingat: `project_write` dengan edit hanya boleh jika teks penuh dokumen sudah dibaca dengan `project_read` dalam sesi yang sama.

## Mesej pembuka cadangan untuk chat baharu
"Baca claude/nota-serah-terima-2026-12-21.md dahulu, kemudian claude/00-mula-di-sini.md. Topik hari ini: sambung struktur agent (lajur nota ruangan dan topik aktif), atau sambung keadaan topik ke saluran soalan."

## Soalan seterusnya untuk Faz
Mahu mula dengan (1) bina lajur nota ruangan dan topik aktif atau (2) sambung `app/pilih_lokasi.py` ke saluran soalan? Cadangan: pilihan 1.
