# Nota Command Room untuk Chat Baharu

Tarikh: 2026-10-21. Ditulis oleh Claude atas permintaan Faz supaya chat khas untuk command room (bilik kerja dalaman) bermula dengan fakta yang betul. Ini nota rujukan, bukan dokumen keputusan. Sumber kebenaran ialah dokumen 2 bahagian 7 dan dokumen 12; status semasa dalam "Papan status" dokumen 1.

## 1. Apa itu command room (menurut dokumen, disemak 2026-10-21)
- Satu fail HTML dalam repo: `internal/command-room.html`. Ia ruang kerja dalaman untuk pasukan syarikat (Roum Sdn Bhd), bukan untuk pengguna awam.
- Asalnya fail "super agent" lama yang dipakai semula; kandungan ZAKAT.AI dibuang, jabatan dan prompt ditulis semula (dokumen 2 bahagian 7).
- Sebelas jabatan (HR dan Accounting ditambah 2026-10-22): CEO, CTO, Compliance dan Risk, Finance, Legal, Marketing dan Research, Security, Product, Customer Support, HR, Accounting. Tugas setiap jabatan ada dalam dokumen 12; bilik kerja memaparkannya daripada dokumen itu.
- Ia pintu pertama kepada enjin market research yang sama dengan produk pengguna (satu enjin, satu pangkalan data). Fasa 1: versi dalaman dahulu, Faz seorang, tanpa pendaftaran dan tanpa model; model ditambah kemudian.
- Skrip `app/build_command_room.py` menjana fail ini dan menyuntik data KB serta enjin (`python3 -m app.build_command_room`). Skrin amaran keselamatan Security ialah peraturan kod, bukan agent AI.

## 2. Keadaan semasa (disemak 2026-10-21)
- Salinan data dalam fail itu bertarikh 2026-10-04. Penyemak bebas mendapati ia tiada baris data Fesyen dan tiada alias kategori baharu; saya sahkan tarikh 2026-10-04 dan hanya satu sebutan "fashion" dalam fail. Ia basi sebelum 2026-10-21 dan tidak menjejas jawapan produk awam. Dibetulkan 2026-10-22: data dan enjin kini dijana (log dokumen 1).
- Command room tidak memanggil agent atau model. Panggilan rangkaian dalam fail hanya untuk log peristiwa dan metrik admin (`/api/event`, `/api/admin/metrics`). Agent penyemak yang Faz minta dijalankan dari sesi Claude Code, bukan dari command room.
- Kunci API tidak pernah disimpan dalam fail command room; akses melalui token admin (dokumen 8).

## 3. Soalan terbuka untuk chat command room
1. Apa sebenarnya yang Faz mahu command room lakukan setiap hari? (Faz kata ia penting kerana "menjalankan kerja saya"; fakta ini belum dijelaskan dalam dokumen.)
2. Perlukah command room dikemas kini dahulu (jana semula dengan data terkini), atau reka bentuk fungsinya dahulu?
3. Bila model ditambah, bagaimana command room memanggil agent (dokumen 7 dan 12)?
4. Jabatan HR untuk agent sementara (idea Faz, dokumen 1 bahagian 2.3) kena masuk command room atau diputuskan dalam sesi hab pusat dahulu?

## 4. Cara mula chat baharu
0. Mulakan chat ini selepas chat hab pusat (Faz putuskan 2026-10-21 hab dahulu); jawapan soalan 1 hab mempengaruhi command room.
1. Baca `claude/00-mula-di-sini.md`, bahagian "Papan status" dalam dokumen 1, nota ini, dokumen 2 bahagian 7 dan dokumen 12.
2. Chat dalam Project tidak nampak repo. Ia sesuai untuk berbincang dan merancang. Mengubah `internal/command-room.html` atau menjana semula fail itu perlu Claude Code.
3. Tanya satu soalan sahaja: soalan 1 di atas. Jangan bina atau ubah apa-apa sebelum Faz memutuskan.
4. Ditahan oleh Faz (jangan teruskan): pemantau luar dan saluran amaran (skrin amaran Security berkait dengan ini); cara jual dan jejak leads; harga Haiku 5.5 belum disahkan.
5. Satu topik, satu soalan, dua pilihan, cadangan pilihan pertama. Bahasa Melayu ringkas, tiada sengkang em atau en.
