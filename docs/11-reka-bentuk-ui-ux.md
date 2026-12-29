# Marketing Tools 11: Reka Bentuk UI/UX Awam

Dokumen ini menyimpan asas cara mereka bentuk UI awam. Skrin contoh ada dalam satu Artifact, dan skrin sebenar dibina dalam `web/` (bahagian 7.10). Nama jenama ialah RoumLab (2026-12-23). Peraturan binaan skrin dan warna yang dikunci ada dalam bahagian 7. Senarai skrin Fasa 1 yang sah ada dalam bahagian 4 dokumen ini (dokumen 8 bahagian 4.3 memperincikan elemen skrin teras).

## 1. Sumber
Templat prompt "Opus 5.5 UI Design Prompting Guide" (gambar yang diberi Faz pada 2026-10-03). Dokumen ini hanya merekod kaedahnya. Ia belum digunakan dan keberkesanannya belum diuji untuk produk kita.

## 2. Templat prompt (isi bahagian dalam kurungan)
**Tujuan**
- Reka antara muka lengkap dan sedia produksi untuk [PRODUK].
- Selesaikan [MASALAH UTAMA] untuk [PENGGUNA] dalam satu aliran yang jelas, bukan timbunan skrin.
- Setiap skrin mesti terasa perlu, bukan hiasan.

**Sistem reka bentuk**
- Tentukan 6 warna dengan nilai hex, satu fon paparan dan satu fon UI.
- Grid jarak 4px, 3 saiz sudut, 2 aras bayang.
- Setiap komponen ada 5 keadaan: biasa, hover, fokus, mati, ralat.
- Tulis `tokens.json` sebelum melukis sebarang skrin.
- Kontras WCAG AA atau lebih pada setiap lapisan teks.

**Proses**
- Ringkaskan produk kepada satu kerja yang pengguna upah ia untuk buat.
- Buat lima skrin: masuk, keadaan kosong, tindakan utama, berjaya dan tetapan. Setiap skrin mesti menggerakkan pengguna lebih dekat kepada kerja itu.
- Untuk setiap skrin nyatakan: matlamat pengguna, susun atur (grid, hierarki, tindakan utama, apa yang disembunyikan), teks sebenar (butang dinamakan mengikut apa yang dibuat), keadaan (memuat, kosong, ralat, berjaya) dan gerakan (apa bergerak, kenapa, berapa lama, 120 hingga 240ms).
- Tiada lorem ipsum, tiada ikon pemegang tempat, tiada pautan mati.
- Satu tindakan utama setiap skrin. Ruang kosong membawa hierarki.
- Ralat menerangkan apa berlaku dan cara membaikinya.
- Keadaan kosong mengajak bertindak, bukan meminta maaf.

**Penghantaran**
- Peta aliran, token reka bentuk, helaian komponen dan semua skrin.
- Kemudian bina antara muka penuh dalam React dan Tailwind, responsif hingga 360px, dengan fokus papan kekunci pada setiap kawalan.
- Jangan berhenti pada wireframe, papan suasana atau satu imej utama.

**Suara**
- Bertindak sebagai pereka produk, penulis UX dan jurutera frontend yang kanan.
- Kuat pendirian dalam citarasa, tegas dalam konsistensi, pantas dalam pelaksanaan.
- Hasilkan sesuatu yang pengguna sebenar boleh klik hari ini.

## 3. Padanan dengan keperluan sedia ada
| Templat | Keperluan Marketing Tools | Rujukan |
|---|---|---|
| Responsif hingga 360px | Mobile-first, lebar minimum 360 px; mesej, carta dan laporan boleh dibaca tanpa skrol mendatar | Doc 8 bahagian 4.3, doc 9 ujian 15 |
| Ralat menerangkan cara baiki | Tiada mesej ralat mentah; mesej manusiawi | Doc 8 bahagian 4.2, doc 9 Failed State Handling |
| Keadaan kosong mengajak bertindak | Skrin pembuka dengan sapaan sahaja (bahagian skrin pembuka di bawah) | Doc 2 bahagian 3.1, doc 7 |
| Satu tindakan utama setiap skrin | Satu soalan satu masa | Doc 2 bahagian 4.7 |
| Teks sebenar, tiada pemegang tempat | Setiap angka ada sumber, tarikh dan status | Doc 1 |

## 4. Kategori skrin Fasa 1 (dipersetujui Faz, 2026-10-03)
Prinsip (Faz, 2026-10-03): produk ini berasaskan perbualan. Alat Fasa 1 (perbandingan, unjuran, semakan modal dan lain-lain) bukan skrin atau tab sendiri; tab Sembang, Projek dan Dokumen ialah navigasi, bukan alat (Faz 2026-12-23; nama 2026-12-24); ia dijawab dalam sembang biasa (tiada kad khas) bila pengguna bertanya atau Marketing Tools mencadangkannya. Penjanaan keluaran seperti slaid, dashboard atau graf hanya berlaku bila pengguna sendiri menekan butang "Jana" (Faz, 2026-10-23; spesifikasi format dalam dokumen 7), bukan sebagai kad yang muncul sendiri. Hanya satu jenis pengguna (Faz 2026-12-23), jadi tiada pilihan jenis pengguna di mana-mana skrin. Susun atur ialah tiga bahagian (Faz 2026-12-23): menu sisi tepi, bar bawah tiga tab dan skrin penuh. Projek, Hasil dan Dokumen ialah cara menyusun kerja pengguna, bukan alat; tiada skrin atau kad untuk alat Fasa 1, kecuali skrin besar simulasi yang dibuka daripada sembang (Faz 2026-12-25, dokumen 2 bahagian 4.13b):

**A. Teras (dibina dahulu, untuk menetapkan sistem reka bentuk)**
- Skrin pembuka (Faz 2026-12-26, menggantikan 2026-12-24): sapaan, ruang taip, notis privasi dan penafian sahaja. Tiada soalan contoh dan tiada butang cadangan di bawah jawapan, kerana pengguna mula dengan soalan sendiri. Tiada kad baki (baki ada dalam menu sisi) dan tiada ruangan terkini. Pilihan cara jawab (Auto, Ringkas, Fikir dalam, Kira, Banding) dan pilihan model ada dalam kotak taip bagi akaun ujian; cara jawab kekal bagi setiap ruangan. Skill menyusul dalam menu cara jawab yang sama (peringkat 2)
- Membaca perbualan panjang (Faz 2026-12-27, menggantikan 2026-12-26): skrol ke bawah menyorok tajuk, meter, kotak taip dan bar bawah; skrol ke atas sedikit memunculkan semuanya di tempat yang sama. Skrin tidak melompat semasa menaip atau apabila jawapan sampai; ia turun ke hujung hanya selepas menghantar. Butang bulat di tepi kanan membawa ke mesej terkini. Kotak tidak disorok jika pengguna sedang menaip. Ujian skrin `aliran_saiz` menyemak sembilan saiz, daripada 320 hingga 844 piksel lebar, termasuk iPhone 13 dan 13 mini
- Ubah mesej terakhir (Faz 2026-12-27, akaun ujian): "Ubah mesej" di bawah soalan terakhir membawa teks dan gambarnya ke kotak taip. Jawapan baharu menggantikan yang lama hanya apabila ia siap (`gate.settle`); jika gagal, yang lama kekal
- Di bawah jawapan terakhir sahaja (Faz 2026-12-27): ikon dengar, membantu dan tidak membantu. Dengar memakai suara tempatan dalam peranti (`web/src/dengar.js`), jadi teks tidak dihantar ke mana-mana. Suara Indonesia tidak dipakai sebagai ganti; jika telefon tiada suara Melayu, skrin menyatakannya
- Projek ada butang "Sembang baharu"; ruangan yang dicipta terus masuk ke projek itu (Faz 2026-12-27)
- Tiada butang salin atau simpan di bawah jawapan (Faz 2026-12-27): "Simpan jawapan terakhir" ada dalam menu tiga titik ruangan, dan butang salin hanya dalam halaman Hasil
- Lampir gambar (Faz 2026-12-27, akaun ujian; `web/src/gambar.js`, `app/gambar.py`): satu butang gambar dalam kotak taip, satu gambar setiap mesej. Telefon mengecilkannya kepada 1,800 piksel, dan pelayan membuang maklumat lokasi serta komen tersembunyi. Agent mencatat apa yang dibaca melalui alat `catat_gambar`, kemudian menjawab dengan kad pereka (`app/kemahiran.py`). Pelayan tidak menyimpan gambar; salinannya kekal dalam pelayar telefon itu sahaja (paling banyak 60) dan dibuang bila ruangan dipadam atau pengguna log keluar. Catatan agent, tanpa IC, telefon atau emel, ada di belakang butang Sumber dan dibawa ke mesej seterusnya. Harga daripada gambar yang tidak dicatat ditolak oleh semakan angka. Peringkat 2 (membaiki foto dan menyusun poster) belum dibina
- Cara agent bertanya (Faz 2026-12-24): jawab soalan dahulu; jika butiran belum diisi, tanya satu soalan pendek dalam sembang biasa mengikut keadaan (contoh: "Awak berminat nak berniaga apa?", "Awak ada produk sendiri untuk dijual?"), tanpa kad atau butang dan tanpa mendesak; jika sudah diisi, terus jawab ikut latar pengguna. Agent tidak bertanya gaji atau hutang; modal ditanya hanya bila perlu untuk kiraan.
- Titik mula saya (nama baharu bagi Butiran saya, Faz 2026-12-27; dibina 2026-12-24): skrin sendiri dari menu sisi; medan dalam dokumen 2 bahagian 4.9.
- Catatan jualan (menu sisi) dan halaman muat turun sembang serta projek (Faz 2026-12-27): dokumen 2 bahagian 4.9
- Kotak taip sembang sentiasa sedia di bahagian bawah skrin, di atas bar bawah, seperti dalam app sembang biasa (Faz 2026-12-23)
- Bar bawah dengan tiga tab: Sembang, Projek dan Dokumen (Faz 2026-12-24, nama baharu bagi Folder dan Laporan)
- Sembang: ruangan sembang; meter ruangan dipaparkan
- Projek: setiap projek ada senarai Ruangan dan bahagian Hasil, iaitu jawapan penting yang pengguna simpan daripada sembang (jadual, kiraan, perbandingan). Hasil ialah himpunan jawapan sembang, bukan alat dan bukan kad (Faz 2026-12-23). Muat naik fail dipilih Faz 2026-12-24 tetapi belum dirancang (privasi dan kos).
- Dokumen: semua hasil agent, termasuk laporan akhir projek yang disusun daripada blok yang agent pilih mengikut perbincangan (dokumen 7, bukan format tetap) dan ditulis oleh satu panggilan Sonnet daripada Hasil projek (dikira 1 ruangan, Faz 2026-12-23) dan boleh disimpan, disalin, dimuat turun (PDF atau teks) dan dikongsi melalui pautan peribadi yang boleh dibatalkan (Faz 2026-12-23; pautan kongsi dibuka kepada pengguna selepas semakan peguam, dokumen 4 soalan 2)
- Menu sisi tepi (Faz 2026-12-24): butang menu kecil di kiri, sebaris dengan nama RoumLab atau tajuk ruangan, dan panel keluar dari kiri (dicuba di kanan 2026-12-27, dikembalikan hari yang sama). Satu butang menu untuk buka dan tutup, dan tekan luar menu pun tutup; setiap baris ada ikon. Di atas ialah Ruangan baharu, Cari (tajuk ruangan sahaja kerana mesej disulitkan) dan baki ruangan dengan bar, kemudian kumpulan Ruangan (disemat dan terkini, dengan butang padam bagi setiap satu), Tentang saya (Titik mula saya) dan Akaun (Tetapan akaun, Kenali RoumLab semula, Log keluar). Memori agent, ID sokongan, 2FA, persetujuan, padam akaun, Terma, Privasi dan Disclaimer berada dalam Tetapan akaun.
- Skrin minimum (Faz 2026-12-23): satu skrin satu tugas; ayat sasaran paling banyak lapan perkataan; daftar tiga medan dan satu baris persetujuan; Titik mula saya tiga medan dahulu; menu sisi pendek. Logo A dan nama RoumLab pada Pintu masuk, Daftar, Log masuk dan skrin pembuka. Penafian kekal penuh walaupun lebih lapan perkataan.
- Daftar dan log masuk: tiada pilihan jenis pengguna; persetujuan memori agent ialah kotak pilihan berasingan (peraturan 5)

**B. Pintu beta**
- Halaman pelancaran: Daftar dan Log masuk, medan kod jemputan hanya jika suis dihidupkan, Terma, Privasi dan Disclaimer (tiada senarai tunggu, Faz 2026-12-23)

**C. Skrin sisi dan had**
- Skrin kuota habis, beta penuh dan Marketing Tools sibuk (bajet global penuh)
- Semak emel anda dengan butang hantar semula pautan

**Bukan skrin dan bukan kad (dijawab dalam sembang biasa)**
- Perbandingan industri
- Senarai semak mula bisnes 9 langkah (tanpa status)
- Semakan modal dan pilihan model jualan
- Unjuran pendapatan
- Risk Checker
- Data masukan pengguna

Dashboard utama ialah untuk bilik kerja dalaman, bukan UI awam. Kategori A dibina dahulu; B dan C menggunakan semula sistem reka bentuknya.

## 5. Perkara belum diputuskan
- Arah rupa (Faz 2026-12-21): tema ungu dengan latar satu warna, tanpa pantai, gelombang atau pasir (menggantikan arah pantai 2026-10-03). Gerakan ialah sparkle kecil, kilauan chrome dan riak bila tekan, dilukis dengan kod sahaja. Fon dalam bahagian 7.2. Warna dikunci dan butiran ada dalam bahagian 7.
- Warna pantai lama digugurkan. Palet ungu yang dikunci ada dalam bahagian 7.1 dan ditulis dalam `web/src/styles.css` (menggantikan rancangan `tokens.json`).
- Sampel rujukan: Artifact "Marketing Tools, skrin awam Fasa 1" (16 skrin, bukan dalam repo) ialah pratonton visual, bukan app. Artifact sampel lama (skrin pembuka tema ungu) dipadam atas arahan Faz 2026-12-23 dan sampel pantai lama tidak dipakai lagi.
- Ditolak atau ditahan: gambar tekstur pasir, video air, shader air dan 3D (kos token dan fail lebih besar; boleh dibuka semula kemudian).
- React dan Tailwind digunakan untuk skrin awam (Faz 2026-12-23; semakan pustaka dalam bahagian 7.10); bilik kerja dalaman kekal satu fail HTML tanpa pustaka. Rupanya (Faz 2026-12-25) memakai warna jadual 7.1 dan fon Oxanium yang sama, dalam rupa cerah dan malam; susunannya dalam dokumen 2 bahagian 7.
- Rujukan rupa bergaya iOS: nota penyelidikan dalam bahagian 6; Faz belum memilih app rujukan.


## 6. Nota rujukan reka bentuk (penyelidikan 2026-10-03, belum diputuskan)
Faz mahu rupa yang cantik dan kemas seperti iOS. Bahagian ini merekod nota itu sebagai rujukan. Tiada satu pun daripadanya keputusan sehingga Faz memilih.

**Apa yang membuat iOS terasa cantik (prinsip, bukan satu gaya untuk ditiru)**
- Jarak ikut satu skala tetap (contoh 8, 16, 24 px), supaya tiada elemen yang hampir sejajar.
- Beberapa saiz dan berat huruf sahaja, dengan jarak baris selesa.
- Gerakan halus dan semula jadi: peralihan skrin perlahan, butang bertindak balas bila ditekan, skrol sedikit memantul.
- Warna terhad dengan kontras yang jelas.
- Setiap keadaan direka: memuatkan, kosong, ralat dan mod gelap.

**Had**
- Fon SF Pro dan ikon Apple hanya untuk produk Apple. Guna fon percuma (bahagian 7.2).
- Rupa, skrin atau logo satu app tertentu tidak disalin. Hanya prinsip dan gaya am dirujuk.
- Kesempurnaan datang daripada binaan dalam kod, ujian pada telefon sebenar dan pembaikan berulang. Sampel Artifact hanya menunjukkan arah rupa.

**Pemenang Apple Design Awards 2026 yang berkaitan dengan rupa dan interaksi**
- Tide Guide: Charts & Tables (Visuals and Graphics): app pasang surut dengan animasi tersuai dan tema laut. Paling dekat dengan arah pantai dan laut kita.
- Moonlitt: Moon Phase Tracker (Interaction): antara muka bulan yang kemas dengan gaya Liquid Glass.

**Tiga prinsip Liquid Glass (iOS 26) yang boleh dipinjam sebagai prinsip**
1. Hierarki: elemen penting menonjol dan yang lain mengalah kepada kandungan.
2. Harmoni: bahan dan kesan kaca lembut yang tidak bersaing dengan kandungan.
3. Konsistensi: corak sama di semua skrin supaya pengguna tidak belajar semula.
Ada kritikan bahawa kesan kaca boleh menjejaskan kebolehbacaan dan kontras (hanya tajuk artikel dilihat, belum dibaca). Jika dipinjam, kontras teks mesti diuji.

**App lain yang sering dipuji (daripada satu artikel senarai, bukan penilaian kita)**
Headspace (warna tenang), Airbnb (gambar membina kepercayaan), Robinhood (minimal dan data jelas), Todoist (keutamaan kelihatan sekilas), Pinterest, Strava, Duolingo.

**Cadangan Claude (belum disahkan Faz)**
Pinjam rupa tenang dan bersih daripada Tide Guide (laut, animasi halus), kejelasan data daripada Robinhood dan tiga prinsip Apple di atas. Arah pantai itu digugurkan pada 2026-12-21 dan prinsipnya kekal sebagai rujukan. Ia serasi dengan produk berasaskan perbualan. Tangkapan skrin app ini belum dilihat, jadi rupanya belum disahkan.

**Langkah seterusnya**
1. Faz cuba Tide Guide dan Moonlitt di App Store dan beritahu mana yang disukai.
2. Claude menyenaraikan prinsip rupa Marketing Tools untuk disahkan dahulu, kemudian ditulis sebagai token reka bentuk (`tokens.json`) apabila binaan skrin sebenar bermula.

**Sumber**
- Apple, pemenang Apple Design Awards 2026: https://www.apple.com/newsroom/2026/06/apple-reveals-winners-of-the-2026-apple-design-awards/
- Create with Swift, Liquid Glass: https://www.createwithswift.com/liquid-glass-redefining-design-through-hierarchy-harmony-and-consistency/
- Design Studio UI/UX, contoh app 2026: https://www.designstudiouiux.com/blog/mobile-app-design-examples/
- UX Collective, kritikan terhadap reka bentuk Apple: https://uxdesign.cc/did-apple-abandoned-its-own-design-heuristics-accessibility-principles-2d616ed7ace5

## 7. Peraturan binaan skrin

Peraturan ini mesti dibaca sebelum membina atau mengubah sebarang skrin awam. Status: draf (Faz minta 2026-12-21), menunggu pengesahan Faz. Warna dikunci oleh Faz pada 2026-12-21. Bahagian ini menggantikan arah rupa pantai dalam bahagian 5.

### 7.1 Warna (dikunci)
| Peranan | Kod |
|---|---|
| Teks utama, ungu gelap | #2A1245 |
| Teks kedua | #4A2A7A |
| Ungu utama (ikon, pautan, bar aktif) | #5B2A9E |
| Ungu cerah (latar ikon) | #E6DAF7 |
| Latar skrin, satu warna sahaja | #F7F2FB |
| Ungu nude | #CDB4C9 |
| Merah jambu lembut (latar ikon) | #F5C2DF |
| Magenta lembut (hiasan, bar kemajuan) | #F08BC8 |
| Magenta kuat (tindakan utama) | #B0138A |

Chrome (kecerunan dengan jalur kilauan):
- Chrome ungu: #3B1A66, #9B7BD9, #F5EDFF, #7A4FC4, #2A1245.
- Chrome magenta: #5E0848, #E04BB5, #FFE3F5, #B0138A, #5E0848.
- Chrome nude: #7D5F76, #E7D2DE, #FFFFFF, #CDB4C9, #7D5F76.
- Universe (kad gelap): #12062A, #3B1A66, nebula #B0138A dan #F08BC8, bintang putih.

Chrome tidak dipakai dalam aplikasi sejak 2026-12-27 (Faz): butang hantar ialah ungu utama dengan anak panah putih, dan tab aktif ialah pil lilac. Warna di luar bahagian ini tidak dipakai.

Tema ditukar dengan satu butang dalam Tetapan (Faz 2026-12-28): setiap tekan membawa ke tema seterusnya dan namanya ditulis pada butang itu. Tema malam ada dua (Faz 2026-12-27): "Malam Ungu" (dahulu "Malap", di bawah; dipakai juga oleh Ikut telefon) dan "Malam Neon": warna neon yang dipudarkan (Faz 2026-12-28), latar #151020, kad #2A2140, teks #F3EEFB dan #C3B7D8, ikon dan pautan #C8B2F0, tindakan utama #E5A3CB, logo #A98BE6 ke #E58FC4, dan cahaya ungu ke merah jambu yang pudar di tengah skrin sembang.

Kotak taip dan butang hantar (Faz 2026-12-27): campuran pudar ungu ke merah jambu seperti logo dalam tema cerah dan Malam Neon; Malam Ungu kekal satu warna.

Hiasan dan ayat skrin utama (Faz 2026-12-27; `web/src/musim.js`, `web/src/hiasan.jsx`): lapan bentuk kecil jatuh perlahan dan pudar sebelum sampai ke teks, ikut musim (bintang pada hari biasa, percikan, sakura, bulan sabit dan pelita, bintang Merdeka, diya, salji, kelopak dan daun). Perayaan Malaysia didahulukan daripada musim dunia. Ia berhenti bila pengguna menaip (salji kekal semasa menaip dan pudar selepas soalan dihantar), dan ada suis dalam Tetapan. Salji (Faz 2026-12-28, `web/src/salji.jsx`) lain daripada yang lain: ia turun sepanjang skrin di belakang teks, malap apabila melepasi teks, dan terkumpul di atas kotak taip dengan juntaian kecil; sebahagiannya lalu di depan atau di belakang kotak itu, dan timbunan yang berat menggelongsor lalu jatuh dari kiri atau kanan; salji juga duduk nipis di atas huruf sapaan, dan topi Santa dipakai oleh logo serta huruf pertama sapaan. Telefon yang meminta kurang gerakan mendapat gambar diam, kecuali pengguna menghidupkan "Salji sentiasa bergerak" dalam Tetapan. Hiasan lain kini lebih terang dalam mod gelap. Warna kuning, hijau, biru dan merah hiasan bukan untuk teks. Tarikh bergerak hanya ada bagi 2027 (kabinet.gov.my) dan mesti ditambah setiap tahun. Pengguna yang belum pernah bertanya mendapat ayat "Jom mulakan perjalanan bisnes awak sekarang."; yang lain ikut perayaan atau masa.

Tema gelap "Malap" (Faz 2026-12-27, menggantikan ungu dan merah jambu gelap 2026-12-24): mod cerah yang dimalapkan. Latar #2D2937, kad dan medan #3D384A, teks utama #F4F0FA, teks kedua #C8BFD8, ikon, pautan, tindakan utama dan butang hantar #CDBBF0 (teks di atasnya #2D2937), garis #6A6280, latar amaran #54434F, teks amaran #F3B3D3, logo #A992DC ke #DDB3D6. Bilik kerja dalaman memakai warna yang sama dalam rupa malam (Faz 2026-12-27), dan peta titiknya disusun semula mengikut ruang supaya besar pada komputer. Cetakan dan PDF sentiasa cerah.

### 7.2 Taip dan jarak
- Fon (Faz 2026-12-27, menggantikan Nunito untuk semua): Pixelify Sans bagi nama RoumLab sahaja, dan Oxanium bagi semua teks lain. Suis "Fon robot" dalam Tetapan hidup dari awal; apabila dimatikan, semua teks kecuali nama memakai Nunito. Bilik kerja memakai Oxanium tanpa suis. Skrin contoh dalam Artifact masih memakai fon lama.
- Ikon pixel robot (Faz 2026-12-27, `web/src/pixel.jsx`, dilukis sendiri): folder projek, PDF, fail teks dan robot profil dengan empat warna yang dipilih dalam Tetapan dan diingat dalam pelayar sahaja. Butang kecil dan bar bawah kekal ikon garis; warna ikon ikut tema dan mudah ditambah dalam `styles.css`.
- Tajuk 28/34, badan 14 hingga 15, label tidak kurang 12 px.
- Jarak guna 4, 8, 12, 16, 20 dan 24 sahaja. Padding sisi skrin 20.
- Sasaran sentuh tidak kurang 44 px.

### 7.3 Susun atur
- Lebar rujukan 390, mesti baik pada 360. Mobile-first.
- Kandungan disusun dalam aliran menegak (flex column dengan jarak), bukan kedudukan mutlak. Punca tindih teks pada 2026-12-21 ialah teks dan kad diletak dengan nombor tetap, jadi teks yang membungkus satu baris lagi bertindih.
- Kedudukan mutlak hanya untuk hiasan, bar bawah dan lapisan riak.
- Navigasi (Faz 2026-12-23): setiap tab bar bawah sentiasa membuka skrinnya sendiri (Sembang, Projek, Dokumen) dan tidak pernah membuka Tetapan; Tetapan dan Titik mula saya hanya dibuka melalui menu sisi tepi, dan butang kembali membawa pengguna ke skrin sebelumnya. Susunan aliran masuk: Pintu masuk, Daftar, Semak emel, Log masuk, Sembang.
- Satu tindakan utama setiap skrin. Ralat menerangkan cara membaiki. Keadaan kosong mengajak bertindak.
- Setiap skrin ada keadaan memuat, kosong, ralat dan berjaya.

### 7.4 Gerakan
- Sparkle kecil berkelip di tepi, kilauan chrome, dan riak cahaya serta sparkle di titik tekan.
- Gerakan antara muka 120 hingga 240 ms; hiasan boleh perlahan.
- Kotak taip dan bar bawah (Faz 2026-12-27): kotak pil terapung dengan garis nipis dan bayang lembut, butang "+" di kiri untuk gambar, butang hantar menyala bila boleh dihantar, dan kotak membesar perlahan. Kandungan memudar di atasnya tanpa garis pemisah. Pil tab aktif meluncur dari tab sebelumnya dan nama tab kekal. Empat titik bergerak semasa agent bekerja.
- Panel dari bawah (Faz 2026-12-27): tajuk dan butang tutup kecil kekal di atas semasa diskrol, dan tajuk menerima fokus pertama supaya butang tutup tidak bergelang tebal. Butang ke mesej terkini duduk di ruang yang memudar.
- Jawapan baharu (Faz 2026-12-27, "65/35": lebih tenang daripada pantas): sebaris demi sebaris dari atas, 0.45 saat sebaris dan selang 0.12 saat, paling lama 2 saat; sumber, penafian dan butang menyusul. Jawapan lama tidak bergerak. Jawapan yang lebih tinggi daripada skrin dibuka dari permulaannya. Rentaknya dalam `web/src/komponen.jsx`.
- Semua gerakan mati bila telefon menetapkan "kurangkan gerakan".
- Sparkle tidak lebih kira-kira 10 sekali pada satu skrin.

### 7.5 Dilarang
- Gambar, video, shader, 3D dan tekstur (kos token dan berat).
- Tema pantai, gelombang dan pasir (digugurkan 2026-12-21).
- Chrome pada teks, dan teks putih di atas jalur kilauan terang.
- Warna di luar jadual 7.1, kecuali robot biru dan kuning (bahagian 7.2).
- Emoji dalam UI. Ikon guna garisan seragam, atau ikon pixel robot bagi folder, fail dan profil (bahagian 7.2).
- Angka, sumber atau statistik direka dalam skrin contoh; guna contoh yang jelas berlabel.
- Menyalin rupa atau logo satu app tertentu; hanya prinsip (rujuk bahagian 6).
- Kad atau tab khas untuk alat; produk berasaskan perbualan (bahagian 4).
- Meminta IC, telefon atau nama penuh dalam borang (peraturan tetap 5; nama pengguna, nama bisnes, jenis entiti dan nombor SSM pilihan bertanda tidak disahkan dibenarkan sejak 2026-12-23).
- Ayat yang memberi nasihat kewangan, pelaburan, undang-undang atau cukai (peraturan tetap 4); notis penafian kekal pada skrin pembuka.
- Sengkang em atau en dan salah eja dalam teks yang pengguna nampak (peraturan tetap 9).
- Mengumpul lokasi tanpa persetujuan; koordinat dibuang selepas dipadankan dengan daerah.
- Menggunakan plugin, sambungan atau subagent tanpa diminta Faz (token terhad).

### 7.6 Cara kerja
1. Senaraikan perubahan dan Faz sahkan dahulu.
2. Satu skrin contoh dinilai Faz sebelum skrin lain (sudah dibuat untuk skrin pembuka).
3. Skrin lain dibina sekali gus: sembang, laporan, daftar dan log masuk, sejarah.
4. Semak sebelum lapor siap: lebar 360 dan 390, teks satu baris lebih panjang, kontras 4.5 untuk teks, gerakan dimatikan, tab papan kekunci, tekan butang. Katakan jika semakan hanya membaca kod dan belum dilihat.
5. Faz lihat di telefon sebenar. Teks terpotong atau bertindih dibetulkan sebelum skrin seterusnya.
6. Selepas rupa dikunci, kod sebenar dibina dalam Claude Code pada repo dengan React dan Tailwind (Faz 2026-12-23).

### 7.7 Alat dan skill
- Reka bentuk skrin: Artifact jenis Design dalam Claude. Tiada plugin atau sambungan tambahan. Semua skrin awam berada dalam satu Artifact sahaja, "Marketing Tools, skrin awam Fasa 1" (slug `321eab2d-7fc7-45b1-a0b9-97d89c6fbd53`), dan sentiasa diedit di situ; jangan cipta Artifact baharu (Faz 2026-12-23).
- Selepas setiap keputusan: skill `kb-selepas-keputusan` (kemas kini dokumen, log, ujian dan Project).
- Hanya bila Faz minta: skill `frontend-design` (rupa), `design:accessibility-review` (WCAG) dan `design:design-critique` (semakan reka bentuk).
- Kod sebenar: Claude Code dengan agent Pembina kemudian Penyemak (dokumen 12), pada cabang `agent/<topik>`.
- Tidak dipakai: Figma, Canva dan Adobe.

### 7.8 Terbuka
- Mod gelap: dibina 2026-12-24 (bahagian 7.1 dan 7.10); belum dilihat pada telefon sebenar.
- Telefon lama (Faz 2026-12-24): app mesti jalan di iOS dan Android, termasuk telefon lama. Tailwind v4 perlukan Safari 16.4, Chrome 111 atau Firefox 128, dan laman rasminya menyarankan v3.4 untuk pelayar lebih lama (tailwindcss.com/docs/upgrade-guide, dilihat 2026-12-24). Faz pilih v4 (2026-12-24): iPhone 8 ke atas dan Android dengan Chrome 111 ke atas; iPhone 7 dan lebih lama tidak disokong. Belum diuji pada telefon sebenar.
- Artifact kekal rujukan rupa; skrin sebenar ada dalam `web/` (bahagian 7.10).

### 7.9 Avatar agent dan tur pertama (Faz 2026-12-24)
- Robot bervisor berupa 3D (Faz 2026-12-24, menggantikan versi berjari pada hari yang sama): kepala bujur, visor gelap bermata merah jambu, dua telinga bulat, badan kecil dan dua tangan bola terapung tanpa jari. Rupa 3D datang daripada gradasi dan bayang SVG, bukan model 3D (bahagian 7.5 kekal). Warna daripada jadual 7.1 sahaja.
- Selepas daftar, avatar menyapa, kemudian menunjuk Sembang, Projek, Dokumen dan menu satu demi satu. Pengguna tekan OK untuk ke langkah seterusnya; Langkau sentiasa ada, dan tur boleh diulang pada langkah akhir.
- Skrin contoh: "Sapaan agent" dalam Artifact yang sama. Belum dilihat pada telefon sebenar, dan belum dipakai pada skrin lain.

### 7.10 Skrin sebenar dalam repo (Faz setuju 2026-12-24, dibina hari yang sama)
- Kod dalam `web/` (React 19 dan Tailwind v4, dibina dengan Vite), dihidang oleh pelayan sendiri daripada `web/dist` (`--web`, app/README.md).
- Skrin: Pintu masuk, Daftar, Semak emel (dan Sahkan emel), Log masuk (dengan kod 2FA), Lupa kata laluan (dan set semula), Sembang, Bilik sembang (meter, salin, tukar tajuk, padam), Menu sisi, Tetapan akaun (ID sokongan, memori agent, 2FA, log keluar, padam akaun), Titik mula saya, Memori agent dengan tiga folder (Bisnes saya, Cara jawapan, Perkara lain; dokumen 2 bahagian 4.9) dan mesej had (kuota habis, beta penuh, sibuk).
- Projek (senarai, isi projek, Hasil), Simpan ke Hasil dan semat ruangan dibina 2026-12-24 (dokumen 2 bahagian 4.9). Dokumen (senarai dan laporan) serta butang EN dan BM dibina hari yang sama. Belum ada kerana pelayannya belum wujud: Terangkan lebih lanjut, tur dan avatar (7.9), dan suis simpan perbualan serta semakan kualiti. Terma dan Dasar Privasi memaparkan draf dalam Bahasa Melayu dan Bahasa Inggeris (dokumen 4). Mematikan memori meminta pengesahan kerana ringkasan dan kawasan yang diingat dipadam.
- Panel langkah kerja, tema gelap, saiz teks, Penggunaan, Apa yang agent boleh buat dan Muat turun data saya dibina 2026-12-24 (dokumen 2 bahagian 4.9). Saiz huruf dalam kod memakai rem supaya semua skrin membesar bersama. Ujian skrin mengukur kontras teks dalam kedua-dua tema (sekurang-kurangnya 4.5, atau 3 bagi teks besar), kecuali teks di atas gradasi.
- ID sokongan disorok dalam Tetapan akaun; ia dibuka dengan kata laluan dan disorok semula bila skrin ditinggalkan (Faz 2026-12-27).
- Gambar contoh skrin mesti memakai XXXX bagi kod pemulihan, kunci 2FA dan ID sokongan, bukan kod yang nampak sebenar (Faz 2026-12-24).
- Beza daripada Artifact: butang atas kanan Bilik sembang membuka pilihan ruangan (bukan Projek), dan ruangan dicipta apabila soalan pertama dihantar. Ruangan yang masih kosong dipakai semula (`reuse_empty`), jadi soalan yang gagal tidak menghabiskan kuota.
- Pustaka (dokumen 8 bahagian 5.8b, disemak 2026-12-24): yang sampai ke pengguna hanya React (MIT) dan fon Nunito, Oxanium serta Pixelify Sans (OFL-1.1, dihidang sendiri, tiada panggilan ke Google). Alat binaan sahaja: Vite dan Tailwind (MIT), dengan lightningcss (MPL-2.0) di bawahnya. Versi dikunci dalam `web/package-lock.json`, `npm audit` tiada kelemahan, tiada panggilan luar semasa diuji. Faz memilih Nunito selepas diberitahu lesennya OFL (2026-12-24); lesen MPL bagi alat binaan menunggu persetujuan Faz.
- Semakan bebas (Penyemak, 2026-12-24): tiada isu Kritikal, dan isu yang boleh dibaiki sudah dibaiki. Persetujuan `memori` kini disemak dalam `ingatan.py` dan `pilih_lokasi.py` (2026-12-24). Baki sebelum pengguna pertama: senarai dalam dokumen 4 bagi Terma dan Dasar Privasi.
- Diuji dalam Chrome pada lebar 390 dan 360 dengan pelayan sebenar dan jawapan ujian melalui `web/uji/skrin.py` (Faz 2026-12-24; Playwright 1.63.0, Apache-2.0, alat ujian sahaja dan halaman dihadkan ke localhost); belum diuji pada telefon sebenar atau Safari.
