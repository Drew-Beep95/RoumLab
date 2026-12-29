# Marketing Tools 02: Pengguna dan Skop Fasa 1

Dokumen ini menerangkan siapa pengguna Marketing Tools, apa yang Marketing Tools buat dalam Fasa 1 dan apa yang tidak.

## 3. Pengguna

### 3.1 Pengguna Baharu
- Belum ada bisnes, sedang meneroka niche; umur 18 hingga 35, pelajar atau pekerja baharu; bajet terhad
- Pembukaan: sapaan sahaja, "Hai <nama>! Jom mulakan perjalanan bisnes awak sekarang." bagi pengguna baharu dan ayat ikut masa atau perayaan selepas itu (dokumen 11 bahagian 7.1), tanpa soalan contoh (Faz 2026-12-27). Marketing Tools mengesan niat dan menjawab mengikut keperluan, tiada skrip tetap
- Mendapat: niche finder, pengesah permintaan (daripada data DOSM dan KB industri), panduan langkah pertama. "Trending now" masa nyata ialah Fasa 2
- Akses semasa beta: hanya akaun berdaftar emel yang disahkan, sehingga had 50; kod jemputan hanya jika suis dihidupkan (8 ruangan sebulan). Mod awam tanpa akaun (3 ruangan sehari) ditutup dan dibuka semula selepas beta (keputusan Faz 2026-10-04)

### 3.2 Pemilik Bisnes
- Sudah ada bisnes
- Pengesahan dua faktor (2FA) dengan aplikasi pengesah ialah pilihan bagi pengguna berdaftar, dengan 10 kod pemulihan sekali guna (keputusan Faz 2026-12-21; dibina, skrin belum). Pengguna yang hilang telefon dan kod pemulihan perlu bantuan dalaman melalui ID sokongan (cara pengesahan identiti belum diputuskan)
- Daftar ringkas dengan emel, kata laluan dan nama pengguna (Faz 2026-12-23); profil bisnes (tujuan, nama bisnes, industri, lokasi, jenis jualan, produk, harga dan kos yang pengguna beri, matlamat, saluran jualan, tempoh berniaga, jenis entiti dan nombor SSM yang pengguna taip sendiri, bertanda tidak disahkan) diisi secara pilihan bila-bila masa selepas daftar, bukan langkah wajib, dan agent belajar tentang pengguna secara beransur dalam sembang (Faz 2026-12-23, dengan peraturan 5 dilonggarkan: dokumen 4); nombor SSM yang pengguna taip sendiri dibenarkan sebagai pilihan (Faz 2026-12-23) tetapi tidak disahkan; tiada pengesahan SSM dalam Fasa 1
- Medan profil: industri, negeri, online/fizikal/kedua-dua, target pelanggan (B40/M40/T20), tempoh berniaga
- Mendapat: penyelidikan penuh, laporan, risk checker. Sejarah ruangan disimpan automatik untuk pengguna berdaftar (Fasa 1); nota dan bookmark ialah Fasa 2
- Fasa 1 percuma; Fasa 2 berbayar

### 3.3 Pendaftaran akaun (Fasa 1)
- Semua pengguna boleh mendaftar dengan emel untuk kuota berdaftar 8 ruangan sebulan
- Satu jenis akaun untuk semua pengguna (Faz 2026-12-23, menggantikan empat jenis New User, Student, Enterprise dan Sdn Bhd yang diputuskan 2026-12-22): semua pengguna sama dari segi konsep, rupa, keupayaan, watak dan manfaat, tiada langkah wajib selepas log masuk pertama, dan Titik mula saya pilihan dan boleh diisi atau dikemas kini bila-bila masa (bahagian 4.9). Pembezaan untuk syarikat, jika perlu, ditimbang dalam Fasa 2. Data pengajian ditangguh
- Kuota sama untuk semua pengguna berdaftar; profil hanya menyesuaikan jawapan
- Pengesahan emel melalui pautan sebelum kuota diaktifkan 
- Beta tertutup (disahkan Faz 2026-10-02): pendaftaran dihadkan kepada 50 akaun (Faz 2026-12-23: daftar terus sehingga had itu tercapai, kemudian skrin Beta penuh; had dikira daripada akaun yang sudah mengesahkan emel; suis `invite_code_required` boleh dihidupkan atau dimatikan bila-bila masa dalam panel admin untuk memerlukan kod jemputan rawak sekali guna, 50 kod dijana sekali gus dan Faz guna satu) supaya kos dan kualiti boleh diukur sebelum dibuka lebih luas
- Mod awam (3 ruangan sehari tanpa daftar) ditutup semasa beta: pengunjung nampak halaman pelancaran dengan pilihan Daftar dan Log masuk (medan kod jemputan hanya muncul jika suis dihidupkan). Mod awam dibuka selepas beta (disahkan Faz 2026-10-02)
- Senarai tunggu dibatalkan (Faz 2026-12-23, menggantikan keputusan 2026-10-02): tiada emel minat dikumpul. Pendaftaran dibuka terus sehingga 50 akaun dan Faz memantau bilangan pendaftar melalui panel admin; kos kekal dilindungi oleh suis henti bajet
- Dashboard dalaman (disahkan Faz 2026-10-02 dan dibina sebagai prototaip): dalam fail super agent yang dipakai semula (`internal/command-room.html`, alamat `/internal`), kiraan disimpan di pelayan Python kecil dengan fail SQLite dalam `app/` (percuma, tiada API luar). Pengguna aktif mingguan unik dikira guna pengecam tetap (macam ID pengguna tanpa emel, disahkan Faz 2026-10-02; dokumen 8): satu kod rawak setiap pelayar, hanya bentuk HMAC disimpan, dipadam selepas 90 hari (andaian, perlu disahkan peguam); kiraan sahaja, tiada emel dan tiada teks soalan penuh. Pengecam ini perlu dinyatakan dalam notis privasi. Selepas akaun wujud, ID akaun menggantikannya. Data ujian Faz ditanda "ujian" supaya tidak bercampur dengan data beta sebenar
- Data pendaftaran disimpan di Malaysia (PDPA). Perbualan penyelidikan pengguna berdaftar disimpan automatik dalam akaun dengan persetujuan jelas semasa mendaftar (lihat 4.9 dan dokumen 4)

### 3.4 Pengesahan identiti perniagaan
- Fasa 1: self-declare sahaja (jenis entiti dan nombor SSM pilihan yang pengguna taip sendiri, bertanda tidak disahkan; Faz 2026-12-23)
- Fasa 2: lencana "SSM Verified" pilihan, pengguna muat naik sijil SSM secara manual
- Fasa 3: pengesahan automatik melalui API SSM

---

## 4. Ciri Fasa 1

### 4.1 Penyelidikan pasaran
- Pengiraan saiz pasaran (anggaran daripada KB dan data DOSM)
- Landskap pesaing daripada KB industri: jenis pesaing biasa, bukan senarai pesaing masa nyata
- Analisis trend daripada KB dan data DOSM; trend media sosial masa nyata ialah Fasa 2
- Tingkah laku pembeli daripada bahagian profil pembeli dalam KB

### 4.2 Maklumat harga
- Julat harga pasaran daripada KB (anggaran berlabel); harga pesaing masa nyata ialah Fasa 2
- Julat harga yang disyorkan
- Kepekaan harga mengikut B40, M40 dan T20

### 4.3 Data demografi dan kuasa beli
- Sumber DOSM: penduduk, pendapatan isi rumah (min dan median), perbelanjaan isi rumah (jumlah), kadar kemiskinan dan Gini peringkat negeri (16 negeri dan Wilayah Persekutuan) dan peringkat daerah (160 daerah hingga 2024, 166 dari 2025) bila ada dalam data DOSM
- Taburan umur dan bandar berbanding luar bandar, setakat yang tersedia dalam data DOSM
- Kumpulan pendapatan mengikut kawasan (contoh B40, M40, T20) hanya dipaparkan jika ada dalam data DOSM yang dimuatkan; jika tiada, Marketing Tools tidak menganggarkannya
- Jika data terlalu kasar, Marketing Tools berterus terang: "data rasmi hanya sampai peringkat daerah, kawasan anda mungkin berbeza"

### 4.4 Lokasi
- Pengguna memilih daerah atau negeri daripada senarai, atau menekan "guna lokasi saya" (GPS, keputusan Faz 2026-12-20; modul `app/lokasi.py` dibina 2026-12-21 dengan sempadan geoBoundaries, koordinat tidak disimpan, hasil sentiasa disahkan pengguna yang boleh memilih daerah lain daripada senarai 166 daerah; senarai pilihan negeri dan daerah, padanan GPS dan simpanan pilihan dibina 2026-12-22 dalam `app/pilih_tempat.py`, dengan butang dan senarai dalam bilik kerja sahaja dan titik akhir `/api/lokasi/gps` bagi admin; GPS menolak jika persetujuan tiada; pintu awam dan skrin pendaftaran ditutup sehingga teks persetujuan PDPA disemak peguam); IP, kuki dan pengecam peranti digunakan untuk kuota awam; pengecam pelayar tetap (HMAC sahaja) dipakai untuk kiraan pengguna aktif (bahagian 3.3 dan dokumen 8) (lihat dokumen 8 dan notis privasi)
- Satu lokasi bagi setiap soalan (keputusan Faz 2026-12-21): lokasi pengguna sekarang, lokasi bisnes sedia ada dan tempat yang mahu diteroka ialah tiga perkara berbeza, kerana pengguna boleh bertanya tentang kawasan yang sama atau daerah dan negeri lain. Keutamaan: (1) tempat yang disebut dalam soalan, (2) daerah atau negeri yang dipilih atau disahkan dalam ruangan (GPS atau senarai), (3) lokasi bisnes dalam profil, sebagai cadangan lalai sahaja, (4) tiada lokasi: jawapan umum Malaysia, dan agent bertanya "Di negeri mana?" sekali dalam sembang pada mesej pertama ruangan (Faz 2026-12-22). GPS hanya memberi titik mula dan tidak dianggap tempat berniaga tanpa pengesahan pengguna; Pengesanan lokasi (GPS) dicadangkan hanya semasa daftar dan pilihan pengguna (Faz 2026-12-22; belum dibina). Bila lokasi datang daripada profil atau ingatan, jawapan menyatakan lokasi yang dipakai dan sumbernya supaya tiada tekaan senyap, dan lokasi dalam ruangan kekal untuk soalan susulan sehingga pengguna menyebut tempat lain (satu tempat sahaja; bandingan beberapa tempat tidak menukar lokasi ruangan). Dibina 2026-12-21 dalam `app/pilih_lokasi.py`: pengecaman nama daerah dan negeri dalam soalan (bandar belum; nama yang juga perkataan biasa seperti Bau dan Pekan hanya dikenali selepas kata penunjuk seperti "di"), pemilihan lokasi ikut keutamaan, dan ingatan akaun (`users.last_state`, `users.last_district`, boleh ditukar atau dipadam). Bagi cadangan lalai, profil didahulukan daripada ingatan (disahkan Faz 2026-12-21). Disambung ke saluran soalan 2026-12-22 (`app/channel.py`): lokasi dipilih bagi setiap soalan daripada soalan, lokasi ruangan, profil dan ingatan akaun (nilai tersilap diabaikan), dan tiada lokasi bermakna jawapan umum Malaysia serta satu soalan negeri dalam sembang, ditanya sekali pada mesej pertama ruangan (`pilih_lokasi.perlu_tanya`); jawapan pengguna dikenal sebagai tempat dalam soalan biasa dan menjadi lokasi ruangan. KB hanya ada baris negeri dalam aliran F&B (8 negeri; KL dan Penang dipadankan dengan W.P. Kuala Lumpur dan Pulau Pinang) dan Fesyen (baris bergabung seperti KL/Selangor, Faz 2026-12-22), jadi jawapan menyatakan apa yang data benar-benar pakai: negeri tanpa baris, daerah dan industri lain dinyatakan tiada data tanpa meminjam jadual negeri lain. Lokasi yang dipakai disimpan pada mesej jawapan (`messages.location_*`, dokumen 8 bahagian 3.1; kosong dan `none` bagi jawapan umum) dan tempat yang pengguna sebut menjadi lokasi ruangan untuk soalan susulan; profil dan ingatan tidak mengubah lokasi ruangan. Senarai pilihan dan butang GPS dibina 2026-12-22 dalam bilik kerja sahaja (`app/pilih_tempat.py`); skrin awam dan teks persetujuan yang disemak peguam belum
- Maklumat pasaran khusus negeri dan daerah untuk seluruh Malaysia (keputusan Faz 2026-12-20); jika data daerah tiada, beri data negeri dan nyatakan "Tiada data" untuk daerah
- Bandingkan daerah dalam negeri yang sama (contoh Petaling, Klang, Sabak Bernam di Selangor)

### 4.5 Pasaran serantau
- Pengetahuan tentang Indonesia, Singapura, Brunei, Thailand, Filipina dan Timur Tengah, daripada perspektif peniaga Malaysia yang mahu berkembang atau membandingkan
- Fasa 1: bahan rujukan dalam KB, bukan analisis serantau mendalam

### 4.6 Risk Checker asas
- Risiko masuk pasaran, tahap persaingan, risiko masa, skor kesesuaian pasaran
- Bahasa wajib: "petunjuk risiko berdasarkan data" dan "skor kesesuaian pasaran". Jangan guna "nasihat", "jaminan", "pasti untung" atau "pasti rugi"
- Sentiasa papar sumber data, tarikh dan had skor
- Tahap amaran (Faz setuju 2026-12-22, modul `app/amaran.py` dibina dan disambung ke saluran soalan 2026-12-22): kod mengira tiga petunjuk, iaitu tahap risiko (rendah, sederhana, tinggi), boleh ditangani (boleh, perlu tambah sumber, belum) dan kesesuaian (sesuai, kurang sesuai), setiap satu dengan satu ayat sebab; model tidak menulis angka. Isyarat: status angka KB, modal yang pengguna beri dalam ruangan (tidak disimpan dalam profil), julat modal model jualan, sama ada keputusan sukar dipulihkan dan sama ada lesen diperlukan. Nilai permulaan (mudah diundur): modal di bawah julat ialah risiko tinggi, dalam julat sederhana, melebihi rendah; sukar dipulihkan menaikkan satu tahap; modal sekurang-kurangnya separuh minimum ialah perlu tambah sumber, kurang daripada itu belum. Jika separuh atau lebih angka tiada data atau lapuk, atau modal atau model tiada, paparan ialah "belum cukup maklumat". Sambungan ke saluran soalan (Faz setuju 2026-12-22): modal dikenal oleh kod `app/modal_pengguna.py` (perlu kata modal atau bajet di sebelah angka; dua modal berbeza dianggap kabur; tiada panggilan model dan tiada kos token), disimpan disulitkan dalam lajur `rooms.user_capital` dengan `MESSAGES_KEY` (bukan dalam profil atau ingatan akaun) dan soalan susulan dalam ruangan yang sama memakai modal terakhir. Amaran (tiga baris dan satu cadangan tindakan, ditaip kod, selepas jawapan dan sebelum disclaimer) hanya untuk aliran F&B dengan model jualan dipilih dan modal diketahui; industri lain tiada sehingga bahagian 13 mereka ada format senarai model (F&B dan Fesyen sudah ada). Tiada modal disebut bermakna tiada amaran. Modal dalam soalan dibuang daripada carian data sahaja supaya perkataan modal tidak menyingkirkan aliran.

### 4.7 Gaya perbualan
- Kesinambungan topik (keputusan Faz 2026-12-21): satu ruangan boleh membincangkan banyak topik mengikut keselesaan pengguna, dan Context Agent memegang topik aktif (industri, cara jual, modal dan lokasi) serta nota bagi setiap topik dalam ruangan itu. Soalan susulan mewarisi topik aktif dan hanya bertukar bila pengguna sendiri menyatakan perkara lain. Pengguna boleh membuka semula ruangan lama sendiri dan melihat mesej penuh; agent tidak membaca ruangan lama sendiri, ia menyediakan nota dan memakainya hanya bila pengguna meminta (dokumen 7). Agent tidak bertanya semula perkara yang sudah diketahui, tidak meneka perkara yang belum disebut (beri jawapan umum atau nyatakan andaian) dan tidak bercanggah dengan jawapan terdahulu dalam ruangan yang sama. Setakat ini hanya lokasi dibina (`app/pilih_lokasi.py`); industri, cara jual dan modal menyusul
- Bahasa Melayu; satu soalan satu masa; jawab terus jika soalan jelas
- Haiku: jawapan senarai ringkas untuk soalan mudah; Sonnet: penerangan terperinci dan cadangan
- Setiap analisis diakhiri cadangan tindakan yang boleh dibuat minggu ini
- Marketing Tools mencadangkan 2 hingga 3 soalan seterusnya sebagai butang (Recommendation Agent), supaya pengguna baharu tahu apa lagi yang boleh ditanya

### 4.8 Unjuran pendapatan dan titik pulang modal
- Berdasarkan andaian yang diberi pengguna (harga, kos seunit, jualan, kos tetap, modal), kod mengira pendapatan, untung kasar dan bersih, margin, titik pulang unit dan tempoh pulang modal
- Tiga senario: konservatif, sederhana, optimis
- Bahasa "unjuran" dan "senario", bukan jaminan; Marketing Tools tidak mereka bilangan jualan
- Hadir sebagai jawapan ringkas dan sebagai bahagian 6 laporan penuh

### 4.9 Sejarah dan memori
- **Pengguna berdaftar:** perbualan penyelidikan disimpan automatik dalam akaun. Pengguna boleh melihat semula, menyalin, memadam ruangan dan memadam akaun
- **Mengenal pengguna (Faz 2026-12-23):** jawab soalan dahulu, kemudian jika butiran belum diisi tanya satu soalan pendek dalam sembang biasa, tanpa butang (Faz 2026-12-24). Jika pengguna menanda kotak pilihan memori semasa daftar, agent mencatat apa yang pengguna sebut sendiri (jenis bisnes, produk, lokasi, matlamat), menandakannya sebagai "catatan baharu" pada baris langkah kerja, dan setiap catatan boleh dilihat, diubah dan dipadam dalam skrin "Apa yang agent tahu tentang saya". Jika "Jangan ingat", tiada apa disimpan dalam profil dan agent hanya memakai konteks ruangan itu; pilihan boleh ditukar dalam Tetapan akaun. Butiran bisnes yang pengguna isi sendiri sentiasa dibenarkan.
- **Dibina 2026-12-24 (`app/profil.py`, `app/catatan.py`, skrin `web/src/skrin/tentang.jsx`):**
  - Titik mula saya: status, apa yang dijual atau diminati, apa yang mahu dicapai dan modal (julat, atau jumlah tepat yang didahulukan); tambahan ialah keperluan, kebolehan, apa yang sudah ada, siapa membantu, jam seminggu, negeri, daerah, industri, nama bisnes, saluran jualan, jenis entiti dan nombor SSM (Faz 2026-12-27). Semua pilihan dan disulitkan. Nama bisnes dan nombor SSM tidak dihantar kepada model. Nama orang yang diperkenalkan dalam sembang ("nama saya Ali") ditutup sebelum dihantar kepada Claude, dan ayat selebihnya kekal penuh (`safety.tutup_nama`, Faz 2026-12-27). Harga dan kos belum dipaparkan kerana pengiraan belum memakainya
  - Catatan agent dibuat oleh kod, bukan model: hanya ayat pengguna tentang dirinya (status, produk, matlamat). Andaian seperti "kalau saya jual" dan perkara sensitif tidak dicatat, dan setiap catatan automatik dipaparkan dalam panel langkah kerja jawapan itu (permintaan "ingat, ..." tetap dijawab dalam sembang)
  - Jawapan pelbagai tetapi berasas (Faz 2026-12-27, `kemahiran.blok_sudut`): agent memilih satu sudut utama (duit, risiko, masa, pelanggan atau cara menang) ikut apa yang pengguna ceritakan, tidak mengulang pembukaan jawapan lepas dalam ruangan itu, dan memberi satu idea segar bagi perbandingan, bermula dengan "Satu idea:". Fakta, kiraan dan pilihan kekal sama bagi keadaan yang sama. Perbandingan modal dikira kod (`banding_modal`): jumlah dibundarkan, punca beza dan bahagian terbesar; beza bawah 10% (andaian) bermakna modal bukan penentu. Asasnya 30 unit bagi setiap pilihan melainkan pengguna menyebut bilangan lain, dan peralatan yang dia sudah ada bernilai RM0. Jika modal hampir sama dan dia belum menyebut minat, agent memberi syarat bagi setiap pilihan, bukan pemenang
  - Bila tiada data (Faz 2026-12-27): agent berterus terang, kemudian meminta pengguna menyemak satu perkara yang jelas di tempatnya, contohnya harga di tiga gerai. Angka yang dia taip dipakai dalam ruangan itu dan ditunjukkan dalam panel Sumber sebagai "Anda masukkan sendiri, belum disahkan". Dua kad kemahiran baharu: kajian lapangan dan SEO tempatan (`app/kemahiran.py`)
  - Memori setiap ruangan (Faz 2026-12-27): ruangan baharu bermula kosong. Status, produk, matlamat, perkara lain yang disebut, kawasan dan catatan jualan tanpa projek dipakai dalam ruangan asalnya sahaja. Yang dikongsi: Titik mula saya, cara jawapan, perkara lain yang ditambah pada skrin, serta Hasil dan catatan jualan dalam projek yang sama. Ringkasan ruangan lain tidak lagi ditawarkan; ia dibuka hanya bila pengguna menyebut perbualan lama. Memadam ruangan turut memadam memorinya; cara jawapan kekal
  - Soalan pendek: sekali bagi setiap ruangan, selepas jawapan, hanya jika memori dibenarkan dan status atau produk belum diketahui; ia tidak ditanya bersama soalan negeri. Balasannya tidak mengurangkan kuota
  - Memori agent dalam tiga folder (Faz 2026-12-24): Bisnes saya (status, jual atau minat, matlamat, kawasan terakhir, ringkasan ruangan), Cara jawapan (cara pengguna suka dijawab) dan Perkara lain (apa-apa yang pengguna minta agent ingat). Setiap catatan boleh diubah dan dipadam, setiap folder boleh dikosongkan, dan mematikan memori memadam semuanya
  - Cara jawapan dan Perkara lain diisi hanya atas permintaan: butang Tambah catatan, atau "ingat, ..." dalam sembang (perlu koma, titik bertindih, "ini" atau "bahawa"; "ingat nak buka kedai" dijawab sebagai soalan biasa). Permintaan sahaja dijawab kod tanpa model dan tanpa kuota; jika ada soalan bersamanya, soalan itu dijawab juga. Agent sentiasa memberitahu apa yang dicatat atau sebab ia tidak dicatat
  - Had: 20 catatan bagi setiap folder itu (Faz 2026-12-24); 120 aksara bagi cara jawapan dan 200 bagi perkara lain, serta paling banyak lima perkara lain (yang berkaitan dahulu) dihantar bersama satu soalan (ANDAIAN). Ditolak: IC, telefon, nama penuh, nombor akaun atau kad, kategori sensitif, nasihat terkawal, dan permintaan membuang sumber, tarikh atau penafian
- **Projek dan Hasil (Faz setuju 2026-12-24, dibina hari yang sama; `app/projek.py`, skrin `web/src/skrin/projek.jsx`):** pengguna mencipta, menamakan dan memadam projek (paling banyak 20), memasukkan atau mengeluarkan ruangan (satu ruangan dalam satu projek), dan menyimpan jawapan ke Hasil (paling banyak 50 setiap projek). Hasil ialah salinan jawapan dengan soalan, sumber, tarikh dan status asal. Ia kekal bila ruangan dipadam, dan dipadam bersama projek; ruangan kekal bila projek dipadam. Ruangan boleh disemat di atas dalam menu sisi. Tanda peringkat (bahagian 4.14) menunggu model sebenar
- **Laporan (Faz setuju 2026-12-24, dibina hari yang sama; `app/laporan.py`, skrin `web/src/skrin/laporan.jsx`):** pengguna memilih Hasil dalam satu projek dan kod menyusunnya menjadi laporan dengan perkara belum diputuskan yang pengguna tulis, senarai sumber dan penafian. Tiada AI dan tiada kuota. Paling banyak 20 setiap projek; boleh disalin, dimuat turun sebagai teks, disimpan sebagai PDF melalui cetakan telefon dan dipadam; dipadam bersama projek. Ringkasan, risiko dan pelan kerja menunggu model sebenar, dan pautan kongsi menunggu semakan peguam
- **Langkah kerja agent (Faz setuju 2026-12-24, dibina hari yang sama; `app/kerja.py`, skrin `web/src/skrin/langkah.jsx`):** satu baris di atas jawapan (contoh "5 langkah, 2 tiada data") membuka panel dari bawah
  - Baris fikiran (Faz 2026-12-27, agent baharu): bilangan langkah diganti satu ayat pendek seperti "Membanding modal nasi lemak dan nasi tomato", dan panelnya menunjukkan masa. Ia keluar hanya apabila agent mengira, mencari, membanding atau membaca gambar. Ayat itu ditulis kod daripada kerja sebenar (`Kerja.fikiran`), bukan fikiran yang ditulis model
  - Semakan diri atau metacognition (Faz 2026-12-27, `kemahiran.SEMAK_DIRI`): sebelum menjawab kerja yang ada andaian, agent menyemak apa yang dia tahu, andaian yang paling lemah dan sama ada kesimpulan berubah jika andaian itu salah, kemudian menulis satu ayat tentang apa yang dia kurang pasti. Ia dalam panggilan yang sama, keyakinan tidak ditulis sebagai peratus, dan ia bukan dakwaan ada minda atau kesedaran
  - Dalam panel: langkah yang kod benar-benar jalankan, data sampingan yang tiada, data seluruh Malaysia yang bukan khusus negeri itu, angka lama yang tidak dipakai dan catatan automatik
  - Kekal dalam sembang: jawapan, angka dengan sumber, tarikh dan status, penafian, data yang ditanya tetapi tiada, dan angka lama yang dipakai dalam jawapan
  - Langkah disimpan bersama mesej (disulitkan) dan disalin ke Hasil tanpa catatan memori; laporan menyenaraikan data yang tiada. Langkah dipaparkan selepas jawapan siap, bukan secara langsung
- **Dua cara kerja agent (Faz setuju 2026-12-24, dibina hari yang sama dengan model palsu; `app/niat.py`, `app/cipta.py`, `app/iklan.py`):** agent mengenal cara daripada soalan; pengguna tidak memilih
  - Fakta: soalan tentang apa yang benar. Data kita sahaja, dengan sumber, tarikh dan status; tiada data ditulis tiada data
  - Kerja: permintaan menulis, mereka, merancang, menilai atau membaiki, dan cara mengurus pelanggan. Claude menjawab dengan bebas dan berlabel "Cadangan RoumLab, bukan data"; keputusan bisnes atau wang tanpa data KB kekal "tiada data", tidak dijawab bebas
  - Angka wang dan peratus dalam cara Kerja mesti ada asal: data kita, angka pengguna, kiraan yang kod semak, atau angka cadangan yang disenaraikan. Yang lain diganti "[isi angka anda]"
  - Nombor telefon dan emel ditutup sebelum dihantar dan disimpan; iklan berisiko mendapat peringatan nama agensi. Perbualan terakhir dalam ruangan dihantar kepada model supaya "pendekkan lagi" difahami
- **Carian internet (Faz setuju 2026-12-25, dibina 2026-12-26 dengan model palsu; `app/carian.py`):** agent mencari sendiri bila soalan memerlukannya; pengguna tidak memilih. Jawapan pendek dengan nombor rujukan, dan setiap sumber boleh dibuka dari bawah jawapan. Had 30 carian setiap akaun sebulan (ANDAIAN); selepas itu soalan daripada data kita masih dijawab. Lalai mati sehingga Faz menghidupkannya dalam bilik kerja
- **Lima tetapan (Faz setuju 2026-12-24, dibina hari yang sama; `web/src/paparan.js`, `web/src/skrin/lagi.jsx`, `app/eksport.py`):** tema (ikut telefon, cerah, gelap), saiz teks (Biasa, Besar, Lebih besar), Penggunaan (baki ruangan dan tarikh kuota baharu), Muat turun data saya, dan Apa yang agent boleh buat (senarai industri dikira daripada `kb-data/`)
  - Muat turun data saya ialah satu fail teks dengan akaun, persetujuan, Titik mula saya, memori, projek, Hasil, laporan, catatan jualan dan ruangan. Ia meminta kata laluan semula dan tidak menyertakan kata laluan, kunci 2FA atau kod pemulihan
  - Muat turun sembang (menu tiga titik ruangan) dan muat turun projek (pilihan projek) sebagai PDF atau teks (Faz 2026-12-27). Fail projek mengandungi Hasil, catatan jualan dan semua sembangnya
  - Catatan jualan (Faz 2026-12-27; `app/jualan.py`): pengguna memberitahu jualan yang sudah berlaku dalam sembang, agent mencatatnya jika dia memintanya, bersetuju atau membenarkan memori, dan kod membandingkannya dengan rancangan. Ia dilihat, diubah dan dipadam dalam menu sisi
  - Tema, saiz teks dan bahasa diingat dalam pelayar sahaja. Kemudian: notifikasi, pautan kongsi, bayaran dan suara
- **Dua bahasa (Faz 2026-12-24, menggantikan keputusan 2026-10-01 bahawa English ialah Fasa 2):** semua skrin, ralat dan emel dalam English dan Bahasa Melayu dengan butang EN atau BM; lalai mengikut bahasa telefon (Bahasa Melayu jika telefon Bahasa Melayu, selainnya English) dan pilihan diingat dalam pelayar. Terjemahan dalam `web/src/en.json`, disemak `app/tests/test_bahasa.py`. Jawapan agent, KB dan arahan "ingat, ..." kekal Bahasa Melayu sehingga model sebenar disambung
- **Memory Agent:** mengingat profil bisnes, industri dan daerah terakhir, serta ringkasan ruangan lalu. Contoh: "Minggu lepas awak tanya pasal F&B di Petaling. Nak sambung?"
- **Pengguna awam:** ruangan kekal sehingga 12 tengah malam waktu Malaysia, boleh disalin atau dimuat turun, kemudian dipadam automatik
- **Pengekalan:** disimpan sehingga pengguna memadam; had 100 ruangan disimpan dan akaun tidak aktif 12 bulan dipadam automatik dengan amaran emel (nilai permulaan, dokumen 8)
- **Nilai:** pengguna yang sudah ada sejarah dalam Marketing Tools tidak mudah berpindah, kerana berpindah bermakna bermula dari kosong
- Nota dan bookmark ialah Fasa 2

### 4.10 Data masukan pengguna
- Pengguna boleh menaip data sendiri dalam ruangan, contohnya harga pesaing yang dia nampak atau kos bahan, dan Marketing Tools menggunakannya dalam pengiraan dan analisis
- Data ini dilabel "dimasukkan pengguna" dan bukan "bersumber"; Marketing Tools tidak mengesahkan kebenarannya dan menyatakan perkara ini dalam jawapan
- Ia tidak dicampur ke dalam KB kongsi dan hanya wujud dalam ruangan pengguna itu
- Data peribadi disekat dalam telefon (Faz 2026-12-27; `app/sensitif.py`, `web/src/sensitif.js`): IC, telefon, emel, akaun bank, kad dan nombor rumah mematikan butang hantar atau simpan dalam setiap kotak teks bebas, sehingga pengguna membuangnya atau menekan Sorok. Pelayan menyemak sekali lagi dengan corak yang sama. Nama jalan, bandar, harga dan nama kedai tidak disentuh; nama projek tidak dihantar kepada Claude. Gambar yang dilampirkan tidak dapat disemak

### 4.11 Format output
- Laporan 9 bahagian dengan 3 hingga 4 carta (lihat dokumen 9); laporan akhir projek disusun daripada blok yang agent pilih mengikut perbincangan (dokumen 7), ditulis satu panggilan Sonnet daripada Hasil yang pengguna simpan dan dikira 1 ruangan (Faz 2026-12-23)
- Pecahan demografi, penarafan skor risiko
- Sejarah ruangan tersimpan untuk pengguna berdaftar (lihat 4.9)
- Muat turun laporan dan jawapan sebagai teks atau PDF, percuma untuk semua pengguna dalam Fasa 1 (disahkan Faz 2026-10-01)

### 4.12 Meter penggunaan dan had mingguan (disahkan Faz 2026-10-02)
- Dalam ruangan: meter menunjukkan berapa peratus ruangan sudah penuh, dengan amaran pada 80%, supaya pengguna tidak tiba-tiba diberhentikan
- Had bulanan untuk pengguna berdaftar (8 ruangan sebulan), baki ruangan bulan itu dan peratus baki ruangan semasa dipaparkan; pengguna awam kekal 3 ruangan sehari
- Token sebenar tidak dipaparkan kepada pengguna; angka teknikal dalam dokumen 8

### 4.13 Perbandingan dua industri (disahkan Faz 2026-10-02)
- Pengguna membandingkan dua industri (contoh F&B dengan perkhidmatan pembersihan) dalam sembang. Marketing Tools berfikir dan membandingkan mana-mana industri atau kategori berdasarkan data KB dan pasaran Malaysia; tiada kad, skrin, tab atau butang sendiri. Ia dimulakan apabila pengguna bertanya, atau Marketing Tools mencadangkannya semasa berbual (keputusan Faz 2026-10-03)
- Semua industri ada medan KB yang sama (modal, margin, persaingan, risiko, pelanggan, saluran, peraturan); medan itu ialah sumber data perbandingan, bukan jadual tetap yang wajib dipaparkan. Kod mengambil nilai daripada rekod KB; model berfikir dan menulis perbandingan dalam sembang, boleh guna jadual teks ringkas jika membantu. Angka hanya daripada KB (berlabel sumber, tarikh dan Status); bahagian lain dalam kotak "Pendapat Marketing Tools". Dikira dalam had ruangan dan bajet. Tiada agent baharu
- Medan kosong atau lapuk dipaparkan "tiada data"; sistem tidak meneka dan mencadangkan medan terdekat
- Setiap angka kekal berlabel sumber, tarikh dan Status
- Pendalaman (Fasa 1): butang "Terangkan lebih lanjut" pada jawapan, dan 2 hingga 3 soalan lanjutan dicadangkan oleh Recommendation Agent. Semuanya kekal dalam ruangan yang sama dan dikira dalam had serta meter
- Jawapan simpanan: soalan sama atau hampir sama menggunakan jawapan simpanan dengan tarikh luput, supaya ramai pengguna tidak menambah kos model
- Soalan yang tiada padanan dalam KB dicatat (agregat, lihat 4.16) untuk penambahbaikan KB
- Alias berbanding rekod KB baharu (disahkan Faz 2026-10-02): menambah alias (contoh "ayam" ke F&B) murah dan dibuat dahulu; rekod KB baharu dibuat hanya bila ramai bertanya dan data bersumber wujud. Padanan jauh dilabel "padanan terdekat, sila sahkan". Apabila model atau embedding ada, ia menggantikan alias manual
- Fasa 2: "Jadikan laporan penuh" untuk industri pilihan, perbandingan dua negeri

### 4.13b Skrin besar simulasi (Faz setuju 2026-12-25, belum disambung ke sembang)
- Satu-satunya pengecualian kepada prinsip tiada skrin untuk alat. Pengguna masuk melalui sembang sahaja: jawapan ringkas keluar dalam sembang dengan butang "Buka makmal"; tiada tab baharu di bar bawah
- Susunan skrin (Faz setuju 2026-12-25): tiga soalan sahaja untuk mula, iaitu apa awak pandai buat, berapa modal dan di mana (boleh langkau). Hasilnya muat satu skrin telefon tanpa scroll dan dileret ke sisi: Jawapan (satu ayat, tempat, satu perkara yang perlu dibuat dahulu), 90 hari (kalendar kecil dengan kata kunci seperti Hujan, Dibuang dan Balik kosong) dan Duit (ke mana duit pergi). Bukti dan andaian keluar dari bawah bila ditekan; semua suis, angka dan sumber berada pada skrin lain yang dibuka bila perlu. Warna, font dan bar bawah ikut app RoumLab. Bila ditutup, hasilnya kembali ke sembang dan boleh disimpan dalam Projek. Telefon: skrin penuh; komputer: sembang di sebelahnya
- Tempat: penduduk dan purata belanja isi rumah mengikut DUN atau parlimen (`geo-data/penduduk-belanja-2024.csv`, DOSM). Ia dipakai untuk membandingkan sahaja, contohnya pelanggan yang diperlukan ialah 1 daripada setiap berapa penduduk; ia tidak mengubah andaian bilangan pelanggan, kerana data orang tinggal bukan bilangan orang yang lalu
- Kiraan dibuat kod (`app/simulasi.py`), bukan model. Hasil ditunjukkan sebagai julat dan bukan peluang berjaya; setiap angka bertanda Bersumber, Anggaran atau Andaian; angka andaian menyatakan bila tiada data, dan angka yang pengguna ubah bertanda Pilihan awak. Andaian dan Pilihan awak ialah label dalam simulasi sahaja, bukan status KB
- Dibina setakat ini: enjin dan ujiannya, serta satu halaman contoh peribadi untuk trak makanan, termasuk suis perasaan (terlalu yakin, panik potong harga, sukar berhenti) dan cermin ramalan yang membandingkan tekaan jualan dengan jualan sebenar. Sambungan ke web app menunggu Faz melihat contoh. Kajian di sebalik angkanya dalam `nota/nota-ciri-makmal-2026-12-25.md`

**Ciri makmal seterusnya, selepas deploy ujian (Faz setuju 2026-12-26, belum dibina).** Mengikut urutan:
1. **Simpan, salin, banding:** setiap ujian disimpan; pengguna menyalin satu ujian, mengubah satu perkara dan melihat apa yang membezakan hasilnya. Semuanya melalui sembang.
2. **Peta titik:** satu titik bagi setiap perkara yang mempengaruhi hasil, dan saiznya mengikut kiraan sebenar (`paling_menentukan`), bukan hiasan.
3. **Belajar daripada hasil sebenar:** pemberat dibetulkan dengan jualan yang pengguna masukkan. Fakta kekal dalam data bersumber; pemberat hanya memegang corak dan bertanda Andaian sehingga ada hasil sebenar. Penggunaan data merentas pengguna belum diputuskan (peraturan 5).

### 4.13a Tiga dimensi soalan (disahkan Faz 2026-10-02)
- Setiap soalan "nak buka ..." dikenal pasti mengikut tiga dimensi: (1) apa dijual, menentukan industri; (2) cara jual, menentukan model perniagaan dalam industri (contoh gerai, jualan dari rumah, cafe kecil, cloud kitchen, yang sudah ada sebagai senarai model dalam bahagian modal KB); (3) lokasi, negeri atau kawasan
- Agent bertanya satu soalan satu masa bagi dimensi 1 dan 2. Dimensi 3 (lokasi) diambil mengikut bahagian 4.4; jika tiada, agent bertanya negeri sekali sebagai soalan biasa dalam sembang (Faz 2026-12-22), dan jawapan umum Malaysia diberi sehingga dijawab
- Maklumat modal, lesen dan risiko diberi untuk model yang dipilih sahaja, bukan semua model sekali gus
- Bajet bukan dimensi tetap: model yang melebihi bajet yang disebut pengguna ditandakan. Pelanggan sasaran kekal dalam bahagian 2 KB
- Perincian produk (contoh bahan dan kosnya) ialah hal pengguna: agent meminta pengguna menyenaraikan sendiri; tiada kalkulator berasingan dan tiada data bahan direka dalam KB
- Dibina dan diuji pada F&B dahulu, kemudian diulang untuk industri lain; Fesyen ditambah 2026-12-22 (Faz setuju), manakala industri lain menunggu bahagian 13 mereka ada format senarai model

- Paparan lalai (disahkan Faz 2026-10-02): soalan "nak buka" memaparkan modal, lesen, peluang masuk dan risiko dahulu; saiz pasaran hanya bila diminta. Soalan tanpa niat mula kekal paparan lama (sudah dalam `app/search.py`)

#### Pindaan: modal sebagai soalan pertama dan jawapan ringkasan (disahkan Faz 2026-10-02, belum dibina)
- Tiga jenis kerja dibezakan: market research (pasaran), business advisor (boleh atau tidak mula, dengan modal berapa) dan marketing advisor (cara jual dan promosi). Fasa 1 meliputi market research dan semakan kemampuan mula (business advisor asas); marketing advisor penuh ialah Fasa 2 (bantuan marketing dalam sembang dibawa ke Fasa 1 oleh Faz 2026-12-24, bahagian 4.9)
- Untuk pengguna yang mahu mula, susunan soalan: (1) modal yang ada, (2) cara jual, hanya model yang muat dengan modal ditawarkan dahulu, (3) kawasan, ditanya sekali dalam sembang jika tiada (bahagian 4.4). Jika pengguna sudah menyebut modal, model atau kawasan dalam soalan, soalan itu tidak ditanya lagi
- Semakan modal ialah perbandingan julat: RM yang pengguna ada dibandingkan dengan julat setiap model dalam bahagian 13 KB, dan model dikumpulkan sebagai muat, hampir sempadan, atau melebihi bajet. Ia semakan julat sahaja, bukan ramalan untung atau jaminan cukup
- Kawasan: KB hanya ada data peringkat negeri. Kawasan lebih kecil (contoh taman atau daerah) dinyatakan "tiada data", tidak direka
- Apa yang tidak dapat dijawab sehingga bahagian 17 (kos operasi dan pembekal) ada data bersumber: sama ada modal tertentu cukup untuk kedai tertentu, kerana sewa, gaji dan bahan bergantung pada kos operasi. Agent menyatakan had ini, tidak meneka
- Jawapan ialah satu ringkasan pendek yang menyebut situasi pengguna (modal, model, kawasan), bukan senarai rekod atau kad. Butiran penuh (modal, lesen, risiko, lokasi) diberi dalam sembang bila pengguna minta "Terangkan lebih lanjut"
- Bahagian yang tidak lazim atau di luar rekod KB dijawab model kemudian, dengan KB sebagai sumber dan disimpan sebagai jawapan simpanan; rekod KB baharu dibuat hanya untuk soalan paling kerap berdasarkan log soalan tak terjawab

### 4.14 Senarai semak mula bisnes (disahkan Faz 2026-10-02)
- Untuk Pengguna Baharu: satu senarai langkah yang sama untuk semua industri (contoh pendaftaran, lesen, modal permulaan, pemasaran pertama). Bahagian khas mengikut industri ialah Fasa 2
- Pengguna boleh bertanya atau berbincang tentang mana-mana langkah terus dalam sembang dengan agent; dikira dalam had ruangan dan meter, dan langkah lazim boleh guna jawapan simpanan
- Dipaparkan sebagai senarai langkah dalam jawapan sembang; tiada kad, skrin atau tab sendiri (keputusan Faz 2026-10-03). Kekal dalam ruangan dan boleh dibuka semula daripada Sejarah untuk pengguna berdaftar; pengguna awam hanya untuk sesi itu
- Berakhir dengan cadangan tindakan minggu ini; tiada nasihat undang-undang, "sila sahkan dengan pihak berkuasa"
- Alat perancang sahaja: pendaftaran sebenar (SSM, lesen) dibuat pengguna sendiri di agensi berkaitan
- Sembilan langkah (disahkan Faz 2026-10-02): (1) sahkan idea dan pasaran, (2) semak modal, (3) pilih bentuk perniagaan dan daftar, (4) lesen dan permit, (5) cari pembekal dan sahkan kos, (6) sediakan tempat atau saluran jual, (7) ujian jual kecil sebelum lancar penuh, (8) pemasaran pertama, (9) cadangan tindakan minggu ini
- Kerangka sama untuk semua 12 industri; isi langkah 4 dan 6 diambil daripada bahagian KB industri itu (lesen daripada bahagian 12, tempat atau saluran daripada bahagian 7 dan 8), langkah 5 daripada bahagian 17 bila ada. Langkah 1 dan 2 diisi daripada jawapan market research dan semakan modal
- Untuk pengguna yang mahu mula atau tidak tahu apa hendak tanya. Soalan terus tentang pasaran (contoh saiz pasaran, pesaing) dijawab seperti biasa tanpa soalan modal, cara jual atau kawasan. Pemilik bisnes sedia ada ialah Fasa 2 (senarai semak mengikut industri)
- Halaman projek menanda peringkat yang sudah dibincang (cari idea, kaji pasaran, kira, rancang mula; jual dan promosi Fasa 2), sama ada projek dibuka agent atau pengguna (Faz 2026-12-24, menggantikan keputusan tanpa status); perbualan kekal dalam ruang sembang. Perbincangan tentang langkah memerlukan model; dalam prototaip tanpa model ditandakan "akan datang"

### 4.15 Halaman pelancaran (disahkan Faz 2026-10-02)
- Laman utama yang menerangkan produk, apa yang boleh dan tak boleh dijawab, serta halaman Terma Penggunaan, Dasar Privasi dan Disclaimer, sebelum pengguna mendaftar
- Kandungan undang-undang disemak peguam sebelum pelancaran awam (dokumen 4)
- Fasa 1: alat perancang untuk pengguna yang merancang tarikh lancar (kira detik, senarai tugasan sebelum lancar). Pemantauan prestasi selepas lancar ialah Fasa 2

### 4.16 Pengukuran produk (dikemas kini 2026-10-02)
- Angka dalam dashboard dalaman: pengguna aktif harian dan mingguan, sesi awam, ruangan dibuat, bilangan mesej, kadar "Membantu" berbanding "Tidak Membantu" dan kos sehari
- Tambahan Fasa 1: industri paling kerap ditanya, topik atau kata kunci paling kerap, dan senarai soalan tak terjawab (tiada padanan dalam KB). Dikira oleh kod, tiada kos model, agregat topik sahaja dan bukan memantau soalan setiap pengguna; dinyatakan dalam notis privasi. Tujuan: baiki KB dan bantu Recommendation Agent mencadangkan idea lebih tepat
- Kiraan sahaja, tanpa identiti dan tanpa kandungan perbualan (jadual `daily_metrics`, dokumen 8)

---

## 5. Skop Fasa 1

### 5.1 Masuk (disahkan Faz 2026-10-01)
1. Soal jawab pasaran dalam Bahasa Melayu, satu soalan satu masa, pengesanan niat
2. Knowledge base 12 bahagian KB (format 16 bahagian), dipaparkan sebagai 10 industri (Faz 2026-12-27; `kumpulan` dalam `kb-loader/kb_loader/industri.json`): snek ialah kategori dalam Makanan dan minuman, wangian dalam Kecantikan, dan jualan online ialah cara jual, bukan industri
3. Data demografi dan kuasa beli (DOSM, sampai daerah): pendapatan, perbelanjaan, penduduk, kadar kemiskinan
4. Pengesah idea dan niche finder untuk Pengguna Baharu
5. Risk Checker asas (petunjuk risiko, skor kesesuaian, had dinyatakan)
6. Laporan penyelidikan 9 bahagian dengan carta
7. Had ruangan bulanan dan kaunter token; pendaftaran emel untuk semua pengguna (8 ruangan sebulan)
8. Disclaimer, sumber dan tarikh pada setiap angka
9. Unjuran pendapatan dan titik pulang modal untuk bisnes pengguna (kemahiran ke-9, ditambah 2026-10-01)
10. Sejarah ruangan tersimpan dan memori profil untuk pengguna berdaftar; ruangan awam kekal sehingga tengah malam
11. Data masukan pengguna sendiri dalam ruangan
12. Keselamatan sistem dan data (lihat dokumen 8)
13. 11 agent: Orchestrator, Data, Analysis, Report, Safety, Error Handler, Context, Cost Monitor, Validation, Memory, Recommendation (lihat dokumen 7)
14. Meter penggunaan dalam ruangan dan had mingguan pengguna berdaftar (4.12)
15. Perbandingan dua industri (4.13)
16. Senarai semak mula bisnes (4.14)
17. Halaman pelancaran dan halaman undang-undang (4.15)
18. Pengukuran produk (4.16)
19. Laporan akhir projek yang boleh disimpan, disalin, dimuat turun sebagai PDF atau teks dan dikongsi melalui pautan peribadi yang boleh dibatalkan (Faz 2026-12-23, menggantikan keputusan 2026-10-02 bahawa pautan kongsi ialah Fasa 2); folder projek untuk menyusun ruangan dan bahagian Hasil untuk jawapan sembang yang disimpan (dokumen 11 bahagian 4)
20. Ruang kerja dalaman versi ringkas (bahagian 7)

### 5.2 Tak masuk (Fasa 2 atau lebih)
Data live daripada platform (harga pesaing, trend TikTok, produk laris), data komuniti peringkat taman, sejarah perbualan bagi pengguna awam (ruangan awam hanya kekal sehingga tengah malam), nota dan bookmark, intel serantau mendalam (kekal sebagai KB), perbandingan dua negeri (perbandingan daerah dalam satu negeri masuk Fasa 1), jawapan agent dalam Bahasa Inggeris (skrin sudah dua bahasa, bahagian 4.9), tier berbayar, Opus, serta agent Competitor, Alert dan Trend.

### 5.3 Apa Marketing Tools boleh dan tak boleh jawab dalam Fasa 1
| Jenis soalan | Fasa 1 | Cara jawab |
|---|---|---|
| Saiz dan trend industri, struktur kos, modal permulaan, margin biasa | Boleh | KB industri dan data DOSM atau SME Corp, label anggaran, sumber dan tarikh |
| Kuasa beli dan perbelanjaan isi rumah ikut negeri atau daerah (seluruh Malaysia, daerah bila ada data) | Boleh | Data DOSM CC BY 4.0, atribusi DOSM |
| Unjuran pendapatan, untung dan titik pulang modal bagi bisnes pengguna | Boleh | Kod mengira daripada andaian yang pengguna beri; hanya senario, bukan jaminan |
| Analisis menggunakan data yang pengguna masukkan sendiri (contoh harga pesaing yang dilihat) | Boleh | Dilabel "dimasukkan pengguna", tidak dikira bersumber |
| Musim jualan, peraturan dan lesen umum, risiko biasa | Boleh | KB industri, "sila sahkan dengan pihak berkuasa" |
| Cuaca, berita dan trend bisnes, atau soalan bisnes yang tiada dalam data kita | Boleh selepas Claude disambung (Faz 2026-12-25) | Carian internet dengan pautan sumber, tarikh dan status (dokumen 7 bahagian 3.10); jika tiada sumber jelas, tiada data |
| Harga pesaing hari ini, produk laris minggu ini, jualan sebenar pesaing | Tak boleh | Berterus terang tiada data; beri panduan semak manual di platform |
| Trend TikTok, hashtag, viral, senarai pesaing tempatan | Tak boleh | Sama seperti atas; Fasa 2 (data berlesen atau API rasmi) |
| Demografi peringkat taman perumahan | Tak boleh | Data rasmi hanya sampai daerah; Fasa 2 data komuniti |

### 5.4 Fasa 2 dan Fasa 3
Lihat dokumen 5.

---

## 6. Posisi dan prinsip kualiti

### 6.1 Siapa Marketing Tools
Marketing Tools ialah pembantu penyelidikan pasaran dan penasihat asas perniagaan untuk SME dan bakal usahawan Malaysia yang belum mampu membayar konsultan. Ia memberi gambaran awal pasaran berasaskan data awam dan KB industri. Marketing Tools bukan pengganti konsultan berlesen, juruaudit, penasihat kewangan atau kajian primer (tinjauan dan temu bual pelanggan sebenar).

### 6.2 Kenapa Marketing Tools berbeza
- Faham konteks Malaysia: harga, musim, daerah, bahasa dan perilaku pembeli, berdasarkan KB industri dan data DOSM
- Nombor konkrit dengan sumber, tarikh dan Status, bukan teori semata
- Bertanya hanya apa yang perlu sebelum menjawab
- Mengakhiri setiap analisis dengan cadangan tindakan yang jelas
- Jujur tentang had: bila data tiada, Marketing Tools berterus terang

### 6.3 Cara Marketing Tools memastikan hasil boleh dipercayai
1. Tanya hanya apa yang perlu: jika soalan jelas, jawab terus
2. Setiap angka ada sumber (DOSM, BNM, SME Corp) supaya pengguna boleh menyemak sendiri
3. Setiap angka berlabel Status: bersumber, anggaran atau lapuk
4. Hasil dalam format boleh terus guna: senarai semak, pecahan kos, jadual perbandingan, langkah 1, 2, 3
5. Konteks Malaysia: harga bahan mentah, kadar upah minimum, perilaku pembeli
6. Bukan esei panjang

### 6.4 Bagaimana penyelidikan pasaran berjalan
1. Tangkap: cari dan kumpul data (RAG, DOSM dan BNM yang disimpan; carian internet selepas Claude disambung)
2. Analisis: cari corak, bandingkan, tapis, bina insight
3. Tindakan: jadikan insight keputusan bisnes yang boleh dilaksanakan

Marketing Tools memendekkan tiga peringkat ini kepada beberapa minit untuk gambaran awal. Ia tidak menggantikan kajian primer.

### 6.5 Penambahbaikan berterusan
Pasukan Marketing Tools menyemak log teknikal tanpa identiti dan maklum balas pengguna untuk membaiki KB dan prompt. Ini bukan pembelajaran automatik daripada setiap soalan.

---

## 7. Ruang kerja dalaman (command room)
Dikemas kini 2026-12-25. Ruang kerja untuk pasukan syarikat (Roum Sdn Bhd), berasingan daripada produk pengguna dan bukan untuk pengguna awam.
- **Keadaan sekarang (Faz setuju 2026-12-24, dibina hari yang sama; `internal/`, `app/uji_dalaman.py`, `app/pantau.py`):**
  - Log masuk dengan token admin di `/internal`; token ditukar kepada kuki 12 jam dan tidak lagi dalam alamat web. Lima cubaan salah menyekat satu IP selama 15 minit
  - Sembang ujian: Faz bertanya kepada agent Fakta dan Kerja tanpa akaun, dan nampak cara, langkah, sumber, token dan kos. Ia memakai pangkalan berasingan (`--uji-db`), jadi tidak masuk kiraan pengguna; kosnya tetap masuk bajet Claude. Sebelum Claude disambung, ia memaparkan laluan dan data yang ditemui sahaja
  - Butang "Ulang soalan sama" (Faz 2026-12-28) menjalankan semula 20 soalan pusingan terakhir, supaya perubahan agent dibandingkan pada soalan yang sama
  - Ujian 20 soalan (Faz 2026-12-27, `app/set_ujian.py`): satu tekan menjalankan 20 soalan tetap kepada agent baharu dengan Haiku. Kod memutuskan lulus atau gagal bagi kiraan, sumber dan penolakan; mutu ayat ditanda Perlu dibaca dan diputuskan Faz, dan tanda Faz mengatasi kod. Agent dikira siap bila semua kiraan betul, tiada angka direka dan sekurang-kurangnya 18 daripada 20 lulus
  - Ujian 5 pengguna (Faz 2026-12-27, `app/set_ujian.py`): soalan yang sama daripada lima orang yang berbeza keadaan, kemudian orang pertama ditanya semula. Kod menggagalkan jawapan yang hampir sama antara orang, dan pilihan yang bertukar bagi orang yang sama; selebihnya dibaca Faz (tiada butang dalam skrin baharu; kodnya masih ada)
  - Tanda "Bagus" atau "Tak kena" dengan nota, disulitkan, untuk membaiki agent dan ujian buta
  - Papan: akaun, pengguna, soalan, kos, industri, topik dan soalan tak terjawab daripada pangkalan akaun; tiada angka contoh. Topik datang daripada senarai tetap, jadi teks soalan dan identiti tidak disimpan
  - Corak soalan (Faz 2026-12-27, `app/pantau.py`): jenis soalan mengikut `app/kunci.py` termasuk "Belum dikenal", berapa yang dibetulkan titik semak, berapa ditanda tidak membantu, dan kata yang kerap. Kata disimpan sebagai cincangan sehingga tiga pengguna berbeza memakainya; kiraan sahaja, 90 hari. Dipakai untuk menambah keywords dan keypoint, bukan melatih model
  - Data daripada pengguna (Faz 2026-12-27, `app/belajar.py`; suis lalai mati sehingga peguam menjawab dokumen 4 soalan 14): kod mengambil harga jual, kos bahan, sewa, yuran lesen, cara menjual, peringkat bisnes dan jenis barang daripada mesej pengguna yang bersetuju, dan mengabaikan borak, rancangan, andaian dan wang peribadi. Barang dan tempat datang daripada senarai tetap; setiap butir disimpan berasingan mengikut suku tahun tanpa nama, akaun, ruangan atau ayat asal. Satu baris hanya muncul selepas 5 pengguna berbeza, sebagai "laporan pengguna, belum disahkan" untuk kajian dalaman sahaja: agent tidak memakainya dan ia tidak masuk `kb-data/` tanpa sumber dan penyemak bebas
  - Keselamatan: bilangan log masuk gagal, kod jemputan salah, token salah, had cubaan dan kos luar biasa. Ambang dan tempoh simpan 90 hari ialah ANDAIAN
  - Rupa baharu (Faz setuju lakaran 2026-12-27; `nota/nota-bilik-dalaman-baharu-2026-12-27.md`): Hari ini, Jabatan, Ujian, Data dan Sembang; menu di bawah pada telefon dan di kiri pada desktop, cerah dan malam. Peta hidup, Syarikat, portal isu, Cari KB dan borang tampal laporan dibuang daripada skrin
  - Bilik Jabatan (`app/jabatan.py`): detector masalah berjalan setiap jam; setiap masalah satu benang yang ayatnya dijana kod daripada bilangan sebenar, tanpa model. Semua 11 jabatan ada profil: Kerja, Dibaiki, Disimpan, Folder, Skill saya, Untuk pengguna dan Tentang (dokumen 12). Faz menekan Setuju, Tolak atau Bukan masalah; yang terakhir dikira silap detector
  - Kecemasan: disemak setiap lima minit. Agent gagal lima kali berturut-turut, sepuluh ralat pelayan dalam 30 minit, kos USD 10 sehari di luar ujian, sandaran gagal atau cubaan token (semuanya ANDAIAN) menghantar satu emel, dan satu lagi bila pulih. Sistem boleh menutup carian internet atau menghentikan AI sendiri; Faz membatalkannya dengan satu tekan. Pelayan yang mati belum ada penjaga luar
  - Ujian automatik (`app/latih.py`, `app/bank_soalan.py`): 20 atau 100 soalan yang dijana kod (1,000 ditahan Faz buat masa ini), dijawab agent sebenar, disemak kod dan kemudian penyemak Haiku berasingan. Punca terbesar menjadi satu pengajaran yang diuji A/B, dan dipakai hanya jika sekurang-kurangnya dua lagi lulus, tiada yang merosot dan Faz setuju. 20 soalan berjalan setiap malam (2 hingga 6 pagi; boleh dimatikan). Had kos USD 0.50 dan 2
  - Kematangan agent: lima tahap daripada bukti ujian (Baru, Belajar, Stabil, Matang, Dipercayai), boleh turun; ambang 80, 90 dan 95 peratus ialah ANDAIAN
  - Misi (`app/misi.py`): kod mencadang kerja daripada isyarat keselamatan, jawapan Tak kena, soalan tanpa data, data lapuk dan industri kosong. Paling banyak dua kerja data menunggu Faz serentak. Selepas Setuju, arahannya disalin ke chat Claude kerana bilik tidak mengubah kod atau data; yang ditolak disorok 30 hari (ANDAIAN)
  - Sandaran (Faz setuju 2026-12-25; `app/sandaran.py`): satu fail disulitkan dengan semua akaun dan data bilik kerja, dimuat turun dan dipulihkan dalam Data, Akaun dan kawalan. Keadaan sebelum setiap pemulihan disimpan (lima salinan, 30 hari)
  - Sambungan dengan app pengguna: bilik kerja membaca bilangan dan topik sahaja. Sambungan luar lain (penghantar emel, data.gov.my, amaran) dibuat satu demi satu selepas ini
- Asas: fail super agent lama dipakai semula sebagai bilik kerja aktif di `internal/command-room.html` (asalnya daripada folder rujukan lama yang dibuang 2026-11-14): struktur, susun atur, orkestrasi dan kaedah kerja diambil; hanya data dan kandungan ZAKAT.AI dibuang
- 11 jabatan (HR dan Accounting ditambah 2026-10-22): CEO, CTO, Compliance dan Risk (PDPA, SSM, MyIPO serta risiko bisnes; menggantikan Shariah), Finance (merancang, menetapkan had kos), Legal, Marketing dan Research (digabung, termasuk komuniti dan sosial), Security (ancaman siber), Product, Customer Support, HR, Accounting (merekod kos sebenar)
- Satu enjin, dua pintu masuk: jabatan Marketing dan Research menggunakan enjin, KB dan RAG yang sama dengan produk pengguna, melalui akaun admin tanpa had kuota
- Bilik kerja dalaman ialah fail super agent lama yang dipakai semula untuk syarikat (Roum Sdn Bhd): rupa dan susun atur kekal, semua kandungan dan pengetahuan ZAKAT.AI (token, Shariah, halal, crypto, harga, berita, mesej, emel, telefon, nama domain) dibuang. Peranan dan kemahiran setiap jabatan kekal tetapi prompt ditulis semula untuk syarikat dan produk market research kita, jabatan demi jabatan (disahkan Faz 2026-10-02)
- Pemetaan nama: Shariah Board jadi Compliance dan Risk; CMO jadi Marketing dan Research (komuniti dan sosial masuk sini; menulis kandungan marketing untuk produk sendiri kekal Fasa 2); Customer Intelligence jadi Customer Support; CFO jadi Finance; Chief Design Officer jadi Product (Faz setuju 2026-10-22, CMO kekal Marketing dan Research); Chief Digital Officer digabung ke CTO; Security / Risk dipisahkan, Security kekal ancaman siber manakala Risk (kos melebihi bajet, kebergantungan pembekal model, jawapan salah yang menyesatkan, risiko data dan undang-undang) digabung dengan Compliance
- Dua pintu masuk untuk enjin market research yang sama: bilik kerja dalaman (jabatan Marketing dan Research) dan UI awam dengan reka bentuk UI/UX sendiri untuk pengguna; satu enjin dan satu pangkalan data, bukan satu halaman
- Tugas terperinci setiap jabatan (peranan, tugas Fasa 1, tugas bila model ada, data masuk, hasil, had) ada dalam dokumen 12 (disahkan Faz 2026-10-02); bilik kerja memaparkannya daripada dokumen itu
- Fasa 1: versi ringkas dahulu (jabatan dan jenama diselaraskan; untuk merancang dan menyelaras kerja membina). Urutan yang Faz setuju: versi dalaman dahulu (Faz seorang, tanpa pendaftaran, kod jemputan atau kuota, model ditambah kemudian), kemudian pintu awam; bilik kerja tidak menggantikan produk pengguna, ia pintu pertama kepada enjin yang sama (dokumen 9 bahagian 5.0a)
- Butang Salin arahan jabatan ada dalam Profil jabatan, Tentang (butiran dalam dokumen 12 A.9).
- Fungsi harian bilik kerja Fasa 1 (Faz putuskan 2026-10-22): ruang kerja jabatan, iaitu Faz memberi tugas kepada jabatan untuk merancang dan menyelaras kerja membina serta membuat kajian pasaran daripada KB yang sama. Papan harian pasukan (skrin utama dashboard, papan kos dan urus KB di bawah) diutamakan kemudian, kerana ia memerlukan pengguna dan kos sebenar
- Skrin utama dashboard: bilangan pengguna (aktif hari ini dan minggu ini, berdaftar berbanding awam), graf kecil trend 7 hari, serta baris ringkas ruangan dibuat dan kos Claude bulan ini berbanding bajet; bahagian bawah kata kunci dan soalan tak terjawab; satu klik ke jabatan Marketing dan Research
- Tugas pertama jabatan Marketing dan Research (Fasa 1): kajian pasaran industri guna KB yang sama; penulisan kandungan marketing untuk produk sendiri ialah Fasa 2
- Ciri dalaman yang lebih berat dibina bersama produk pengguna kerana berkongsi data: papan kos (kos API harian dan bulanan berbanding bajet USD 100, amaran 60, 80 dan 100%, kill switch), urus KB (tambah dan kemas kini industri, semak data lapuk), semak maklum balas "Tidak Membantu" dan papan metrik produk
- Skrin amaran keselamatan (jabatan Security): memaparkan amaran berasaskan peraturan kod (lonjakan trafik, log masuk gagal berulang, kos luar biasa, cubaan kod jemputan salah); bukan agent AI
- Papan kos dan metrik untuk pasukan sahaja; pengguna hanya nampak baki ruangan dan meter ruangan
- Kunci API tidak pernah disimpan dalam fail command room, hanya di pelayan
