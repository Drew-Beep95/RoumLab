# Nota Hab Pusat untuk Chat Baharu

Tarikh: 2026-10-21 (dikemas kini 2026-10-22). Ditulis oleh Claude atas permintaan Faz supaya agent dalam chat baharu faham idea hab pusat dan struktur gambar rujukan. Ini nota rujukan, bukan dokumen keputusan. Status: IDEA, belum diputuskan sepenuhnya; nota ringan hab ada dalam folder `hab/` dalam Project sahaja. Perkara terbuka yang sepadan ada dalam dokumen 1 bahagian 2.3.

## 1. Apa yang Faz mahu (kata Faz, diringkaskan)
- Faz mahu struktur jabatan seperti dalam gambar rujukan (sama seperti dokumen 12, 11 jabatan dalaman sejak HR dan Accounting ditambah 2026-10-22) dijadikan HUB, otak atau "BIG SIGMA" yang mengawal SEMUA projeknya, bukan Marketing Tools sahaja.
- Faz mahu GitHub Copilot dan Claude bekerja selari dan selaras: satu di belakang tadbir (backend, data, dokumen, peraturan) dan satu di depan tadbir (kerja kod kecil dan sokongan sistem). Cadangan pembahagian Claude (BELUM diputuskan): Claude pegang data KB, dokumen dan peraturan tetap; Copilot buat kerja kod kecil dalam cabang berasingan; kerja Copilot masuk `main` hanya selepas Claude semak.
- Faz tidak mahu terlalu banyak commit: peraturan baharu (diputuskan 2026-10-21, dalam `CLAUDE.md` langkah 5) ialah commit dan push sekali pada penghujung topik.

## 2. Gambar rujukan (diterangkan dengan kata-kata kerana agent baharu tidak nampak gambar)
Sumber: gambar yang Faz jumpa di Threads, carta syarikat yang dijalankan oleh ejen AI milik orang lain (labelnya menyebut pengasas bernama Daniel Raqib dari NYXT). Ia hanya rujukan bentuk struktur. Kami tidak mengesahkan dakwaan syarikat itu dan tiada data daripadanya masuk dalam KB. Angka di bawah ialah apa yang tertera pada gambar.

Susunan dari atas ke bawah:
1. Kotak paling atas (gelap): pengasas.
2. Satu kotak lebar (biru ke ungu) di bawahnya: J.A.R.V.I.S., "Chief of staff, routes every order" (ketua staf yang menghala setiap arahan). Pengasas hanya bercakap dengan kotak ini.
3. J.A.R.V.I.S. bercabang kepada 11 jabatan dalam empat baris, setiap kotak ada nama jabatan dan bilangan peranan:
   - Baris 1: Command (The Prompter, 1), Marketing (15), Production Studio (10).
   - Baris 2: Sales and Coaching (5), Learning Design (4), Product and Eng. (4).
   - Baris 3: Trading Desk (4), Finance and Admin (3), Legal and Compliance (2).
   - Baris 4: Support and Community (3), Robotics Lab (3).
4. Jumlah peranan pada gambar: 1 + 15 + 10 + 5 + 4 + 4 + 4 + 3 + 2 + 3 + 3 = 54.

Idea terasnya: satu pintu masuk (ketua staf) yang menghala arahan kepada jabatan yang sesuai, dan setiap jabatan ada peranan khusus.

## 3. Perbandingan dengan Marketing Tools (dokumen 12)
Dokumen 12 ada 11 jabatan dalaman (HR dan Accounting ditambah 2026-10-22): CEO, CTO, Compliance dan Risk, Finance, Legal, Marketing dan Research, Security, Product, Customer Support, HR, Accounting. Lampiran A dokumen 12 ada peta eskalasi, unit lapor dan serah tugas antara agent kerja. Idea juri (dokumen 1) menggunakan 11 jabatan ini tambah satu pembangkang, CEO ialah hakim, kod mengira undi dan Faz memutuskan.

Jabatan gambar yang tiada padanan dalam dokumen 12: Production Studio, Sales and Coaching, Learning Design, Trading Desk, Robotics Lab. Jabatan yang bertindih: Marketing, Product, Finance, Legal, Support.

## 4. Amaran: peraturan tetap Marketing Tools tidak boleh dibawa terus ke hab
Peraturan tetap dalam `CLAUDE.md` dan dokumen 4 ditulis untuk Marketing Tools. Hab untuk semua projek tidak boleh mewarisinya secara membuta tuli, dan sebaliknya. Contoh:
- Peraturan 5 (data pengguna minimum) dan peraturan 7 (jangan padam fail tanpa tanya Faz; jangan sentuh fail legasi `claude/zara-*`) khusus untuk Project ini.
- Jika permintaan bercanggah dengan peraturan, berhenti dan beritahu Faz (peraturan 8).

## 5. Tiga soalan untuk diputuskan (jawab satu demi satu, soalan 1 dahulu)
1. Hab ini repo berasingan atau Project claude.ai berasingan? DIJAWAB 2026-10-22 (Faz): hab bermula dalam Project Marketing Tools dahulu, dengan fail hab dalam folder sendiri (`hab/`) dan peraturan hab sendiri; dibuka kepada projek lain kemudian. Nota ringan sudah dibuat dalam Project.
3. Bagaimana peraturan setiap projek diasingkan: satu fail peraturan bagi setiap projek, dan ketua staf hanya menghala arahan tanpa melonggarkan peraturan projek? Dijawab sebahagian dalam `hab/00-peraturan-hab.md`; belum disahkan Faz sebagai soalan 3.

Idea terkait (cadangan Faz, belum diputuskan, butiran dalam dokumen 1 bahagian 2.3): jabatan HR untuk agent sementara, dan agent penyemak perubahan tetap. Command room dibincang dalam chat berasingan (`nota/nota-command-room-2026-10-21.md`).

Pandangan Faz (2026-10-21, bukan soalan dan belum diputuskan sebagai reka bentuk): chat hab pusat dimulakan dahulu, command room selepas. Command room sudah ada bahagian Marketing dan Research; hab pusat boleh membantu jabatan itu dan membolehkan jabatan lain nampak kerja yang sedang dijalankan, bermula daripada ketua jabatan sehingga agent peringkat paling bawah. Dokumen 12 Lampiran A sudah ada peta eskalasi, unit lapor dan serah tugas antara agent untuk 11 jabatan; hab boleh meluaskannya merentas jabatan dan projek.

## 6. Cara mula chat baharu
1. Baca `claude/00-mula-di-sini.md` dan `CLAUDE.md` (jika dalam repo Drew-Beep95/ProjectGILA), kemudian nota ini dan bahagian 2.3 dokumen 1.
2. Topik sesi: HAB PUSAT sahaja. Jangan sambung data KB atau F&B.
3. Balas dalam Bahasa Melayu ringkas. Satu topik, satu soalan, dua pilihan, cadangan pilihan pertama. Tiada tanda sengkang em atau en. Jangan reka angka atau sumber.
4. Tanya hanya soalan 1 dalam bahagian 5. Jangan bina apa-apa sebelum Faz menjawab ketiga-tiga soalan.
5. Ingat peraturan kerja reka bentuk: senaraikan perubahan dahulu dan dapatkan pengesahan Faz, kemudian bina sekali.

## 7. Masih ditahan oleh Faz (jangan teruskan)
Cara jual dan jejak leads; pemantau luar dan saluran amaran; harga Haiku 5.5 belum disahkan. Semakan Copilot bagi commit terkini ditangguh sehingga kira-kira 2026-11-01 dan hanya Faz yang meminta semula.
