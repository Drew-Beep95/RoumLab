# Nota: simulasi 3D, gerak tangan dan projektor (2026-12-28)

Status: eksperimen, belum masuk skop Fasa 1. Matlamat jangka panjang ada dalam `nota/nota-visi-simulasi-2026-12-28.md`.

## Idea Faz
Bahagian simulasi dimajukan kepada 3D yang boleh dipancar projektor, disentuh seperti hologram, dan alat di dalamnya dikawal dengan gerak tangan.

## Peringkat yang dicadangkan
1. 3D pada skrin laptop.
2. Kawalan tangan melalui kamera.
3. Projektor.
4. Cermin mata AR atau VR.

Hologram yang boleh disentuh di udara belum praktikal untuk kita.

## Ujian kesan tangan (lulus)
- Laptop Faz (8 GB RAM, Intel), MediaPipe dalam Chrome: GPU 11 bingkai sesaat (91 ms), CPU 7 bingkai sesaat (142 ms).
- Halaman ujian `ujian-tangan.html` dihantar kepada Faz dan tidak disimpan dalam repo.
- Panel pratonton aplikasi Claude menyekat kamera dan muat turun model, jadi fail mesti dibuka dalam pelayar biasa.
- Gambar kamera diproses dalam peranti sahaja. Dokumen 11 bahagian 7.5 menolak 3D pada skrin awam, jadi demo berasingan daripada app.

## Perkara berkaitan yang dibincang
- Banyak otak AI (idea daripada BoxCompute): Claude kekal menjawab pengguna; model lain hanya untuk dicuba pada kerja tanpa data pengguna. Menambahnya perlu keputusan Faz (peraturan 1 dan 5).
- NVIDIA (disemak melalui carian): API di build.nvidia.com ialah model AI yang dihoskan untuk penilaian dan prototaip, bukan komputer untuk simulasi 3D. NVIDIA Brev menyewakan GPU dengan bayaran ikut jam. Tidak diperlukan untuk demo ini.

## Demo yang dibina (diterima Faz)
- `eksperimen/gerai-hologram.html`: ruang grid 360 darjah, gerai nasi lemak bergaris cahaya, hujan, angka terapung. Buka dalam pelayar biasa; pustaka three.js (lesen MIT) dimuat daripada jsDelivr.
- Empat jenis pembeli (orang pergi kerja, pelajar, keluarga, pelanggan tetap) dengan barisan, butang harga dan kad bila diklik. Semua perangai ialah andaian, dan semua angka contoh.
- `eksperimen/ujian-tangan.html`: ujian kesan tangan. Kawalan tangan belum disambung kepada scene 3D.
- Versi kartun pertama tidak disimpan kerana Faz mahu rupa hologram.

## Seterusnya
Data sebenar untuk scene menunggu KB data dan kiraan pengguna sendiri. Faz memutuskan menguatkan KB data dan kb-loader dahulu.
