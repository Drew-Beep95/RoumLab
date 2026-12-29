# Nota: bilik dalaman baharu, jabatan dan detector (2026-12-27)

Keputusan Faz dalam perbincangan 21:22 hingga 21:54. Lakaran disetujui dan lima skrin dibina 2026-12-27 (keadaan sebenar dalam dokumen 2 bahagian 7). Belum dibina: penjaga luar, notis dan borang bantuan dalam app pengguna, detector jabatan bercanggah (semua jabatan membaca rekod yang sama, jadi belum perlu).

Lakaran: Artifact Design berasingan daripada skrin awam, slug `91bf7238-1acb-483d-a928-910d792cffdb`. Semua angka di dalamnya contoh.

## Arah
- Bilik sekarang terlalu banyak benda yang perlu diisi tangan. Yang baharu mesti lebih automatik, sudah disediakan dan berjalan 24 jam.
- Semua jabatan kekal. Setiap skrin ialah tempat; semua 11 jabatan boleh muncul di setiap skrin, dan laporannya berbeza mengikut tempat. Rekod asalnya satu.
- Jabatan yang tiada apa-apa untuk dilaporkan tidak muncul. Jabatan hanya bercakap bila ada masalah sebenar.

## Skrin
1. Hari ini: satu ayat daripada jabatan yang memerlukan Faz, laporan pagi dan tiga kerja paling penting.
2. Bilik Jabatan: semua jabatan dalam satu skrin seperti sembang kumpulan. Setiap masalah satu benang: siapa jumpa, siapa pegang, punca, cadangan, keputusan. Faz tekan Setuju atau Tolak.
3. Ujian automatik: 20 atau 100 soalan (Faz menahan 1,000 buat masa ini). Kod menyemak dahulu, agent penyemak berasingan menilai, kegagalan dikumpul ikut punca, setiap punca menjadi satu pengajaran, soalan sama diuji semula, dan perubahan hanya dipakai bila markah naik, tiada yang lain rosak dan Faz tekan Setuju. Belajar bermaksud arahan, skill dan detector dibaiki; model tidak dilatih. Faz menanda kira-kira 10 contoh dahulu supaya penyemak mengikut citarasanya. Had kos bagi setiap pusingan.
4. Data: apa lama, apa kurang, apa perlu dikaji. Cari KB dan Kata yang kerap dibuang daripada skrin.
5. Profil jabatan (latar belakang jabatan disorok di sini): status, kerja, dibaiki, disimpan, folder laporan dan hasil, Skill saya, Untuk pengguna, dan Tentang (daripada dokumen 12).
- Sembang ujian Faz kekal. Misi masuk ke Hari ini; borang tampal laporan dan borang isu dibuang.

## Sambungan kepada pengguna
- Masuk: isyarat dan bilangan sahaja, tanpa nama dan tanpa ayat pengguna (peraturan 5). Pengecualian: mesej yang pengguna sendiri hantar kepada bantuan (borang belum ada).
- Keluar: skill dan data yang lebih baik, notis dalam aplikasi, draf balasan bantuan dan tip. Semua yang sampai kepada pengguna perlu Setuju Faz dahulu, kecuali notis pembaikan semasa kecemasan. Pengguna tidak nampak jabatan.
- Agent menjawab pengguna terus; jabatan bekerja di belakang supaya jawapan kekal cepat.

## Skill dan detector
- Pemilik setiap skill ada dalam `kemahiran.PEMILIK` (siap). Empat skill baharu siap: Mendengar cerita, Stok dan pembekal, Aduan pelanggan, Pekerja. Lesen dan permit menunggu peguam. CEO, CTO, Security serta Compliance dan Risk tiada skill untuk menjawab pengguna.
- Satu detector, lima bahagian: soalan, keywords, keypoint, jawapan (keempat-empatnya sudah ada, berasingan) dan masalah (baharu). Hasilnya dihantar kepada jabatan pemilik.
- Detector masalah: mutu jatuh, kos luar biasa, data lama, kerja tersekat, jabatan bercanggah, sentuhan peraturan, pengguna keliru (mengulang atau mengedit soalan), jawapan putus. Penyemak detector mengira yang berbunyi tanpa sebab dan yang terlepas.
- Jabatan belajar daripada ujian automatik, sembang ujian Faz, kata yang dipakai sekurang-kurangnya tiga pengguna berbeza, dan bilangan jawapan yang tidak membantu.

## Alert dan kecemasan
- Rendah masuk laporan pagi; Sederhana masuk "Perlu Faz"; Kritikal dalam bilik juga. Emel hanya bila di luar kawalan atau pengguna tidak boleh buat apa-apa: laman tidak boleh dibuka, log masuk rosak, agent gagal untuk semua, kos melepasi had dan masih naik, tanda data bocor atau akaun diceroboh, data hilang atau sandaran gagal. Satu emel setiap masalah dan satu bila pulih.
- Tindakan selamat tanpa menunggu Faz (Faz setuju): hentikan panggilan AI, tutup carian internet agent, tunjuk notis pembaikan. Direkod dan boleh dibatalkan dengan satu tekan. Tidak boleh memadam data, mengubah kod, deploy atau menghantar mesej lain.
- Penjaga di luar pelayan yang menyemak laman setiap beberapa minit: diperlukan kerana pelayan yang mati tidak boleh menghantar emel. Pilihan percuma dikaji dan ditunjukkan kepada Faz dahulu.
