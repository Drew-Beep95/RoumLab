# kb-candidates

Calon data KB daripada semakan bulanan berjadual ("Semakan KB bulanan", setiap 1 haribulan). Satu folder `YYYY-MM/` setiap bulan: fail CSV calon (skema 15 lajur `kb-data`) dan `LAPORAN.md`. Calon di sini tidak dibaca enjin. Folder ini kekal sebagai rekod; jangan dipadam.

## Peraturan status (keputusan Faz 2026-11-07)
- Sumber Rasmi, Media atau Notis platform yang bertarikh dan disahkan: letak Bersumber.
- Belum pasti, bercanggah atau belum disahkan: letak Anggaran dahulu, nyatakan sebabnya dalam nota.
- Baris tanpa angka mesti berstatus Tiada data (pemuat menolak yang lain), jadi status sumber ditulis dalam nota baris itu.
- Blog dan agregator sentiasa Anggaran (`kb-data/README.md`).

## Sumber semakan berjadual
Utama ialah status harga kerajaan: harga kawalan, subsidi, siling, SHMMP dan PriceCatcher (data terbuka DOSM dan KPDN). Harga yang pengguna laporkan tidak digunakan untuk menaik taraf data kerajaan: harga berbeza mengikut kedai, lokasi, cukai dan bungkusan, jadi ia kelak masuk sebagai jenis_sumber "Laporan pengguna" yang berasingan dan dilabel belum disahkan (`kb-data/README.md`). Run berjadual tidak boleh membuka open.dosm.gov.my kecuali laman itu dibenarkan untuk tugas itu; jika disekat, laporan mencatatnya dan tiada baris PriceCatcher baharu dicalonkan.

## Cara kemas kini KB daripada calon (keputusan Faz 2026-12-24)
1. Ambil data terkini sahaja bagi setiap perkara. Bulan yang terlepas tidak dikejar.
2. Jalankan penyemak bebas penuh (agent berasingan yang ada alat web, tidak melihat penyelidikan dan membuka semula setiap sumber, dokumen 9 bahagian 5.0c).
3. Baris yang lulus disimpan terus ke fail `kb-data/<industri>/` yang betul dalam `main`, tanpa menunggu Faz. Baris yang gagal, bercanggah atau tidak dapat dibuka kekal di sini dan dilaporkan kepada Faz.
4. Baris baharu dengan `tempoh_data` lain, jangan timpa dan jangan padam baris lama; baris lama yang tamat tempoh ditanda Lapuk.
5. Jalankan `python3 -m app.status_industri --tulis` dan kedua-dua suite ujian (`python3 -m unittest discover -s app/tests -t .` dan `python3 -m unittest discover -s kb-loader/tests`), kemudian tambah satu baris log dalam dokumen 16, commit dan push.
