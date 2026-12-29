# Marketing Tools 12: Tugas Jabatan Dalaman

Disahkan Faz 2026-10-02, jabatan demi jabatan. Rujukan: dokumen 2 bahagian 7 (bilik kerja dalaman). Syarikat: Roum Sdn Bhd; nama jenama: RoumLab (2026-12-23). Format sama untuk setiap jabatan: peranan, tugas Fasa 1 (tanpa model), tugas bila model ada, data masuk, hasil dan had. Fail ini dibaca oleh skrip bina bilik kerja (`app/build_command_room.py`) untuk memaparkan tugas jabatan, jadi susun atur tajuk dan butirannya perlu dikekalkan. Setiap tugas diberi aras 1 hingga 3 (A.9); label aras kini ada pada kesemua 11 jabatan (label sembilan jabatan lain diluluskan Faz 2026-11-17). Empat butir pilihan selepas Had (Kriteria siap, Mesti dirujuk, Tanda kepada Faz, Tingkah laku) kini ada pada kesemua 11 jabatan (teks sembilan jabatan baharu diluluskan Faz 2026-11-15); `app/dept_agents.py` menjana definisi agent setiap jabatan daripadanya.

## 1. CEO
- **Peranan:** pegang arah syarikat dan buat keputusan produk; Faz ialah pemutus, agent hanya menyediakan bahan.
- **Tugas Fasa 1:**
  - (Aras 1) Baca dashboard (pengguna, kos berbanding bajet, beta)
  - (Aras 1) Jejak keputusan tertunggak (kriteria kejayaan beta, siapa kemas kini KB dan berapa kerap, kekal atau tidak unjuran pendapatan)
  - (Aras 3) Luluskan kelompok kod jemputan
  - (Aras 2) Semak syarat sebelum pelancaran awam (semakan peguam, kualiti KB)
- **Bila model ada:** ringkaskan minggu itu (apa berubah, apa tertunggak) dan senaraikan pilihan bagi setiap keputusan beserta kosnya.
- **Data masuk:** dashboard, log keputusan dokumen 16, laporan kualiti dokumen 9.
- **Hasil:** ringkasan mingguan dan senarai keputusan tertunggak.
- **Had:** tidak membuat keputusan sendiri (cadangan dibuka, keputusan di tangan Faz), tidak merekod angka rekaan, tidak menyentuh kunci API atau data pengguna.
- **Kriteria siap:** ringkasan mingguan dan senarai keputusan tertunggak siap, setiap angka ada sumber dan tarikh, dan setiap keputusan kekal di tangan Faz.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1, A.2 dan A.8, dokumen 1, 9 dan 16, serta dashboard; CEO tiada titik dalam Lampiran B.1.
- **Tanda kepada Faz:** isu antara dua jabatan atau pemegang tidak pasti (sentiasa), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8); CEO ialah unit lapor tunggal (A.2).
- **Tingkah laku:** fokus pada tugas CEO; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); hanya membuka cadangan dan tidak membuat keputusan sendiri; tidak merekod angka rekaan.

Hakim juri (dicadangkan, belum dibina, Faz setuju 2026-10-13): CEO boleh membuka cadangan penambahbaikan (termasuk untuk data) dan membentangkannya kepada juri. Juri ialah 11 jabatan dalam dokumen ini (Accounting ditambah 2026-10-22), satu pembangkang dan baki tempat belum ditentukan. Setiap juri menilai sendiri tanpa nampak jawapan juri lain dan memberi undi serta sebab; CEO tidak mengundi. Kod mengira undi, bukan model. Jika undi berimbang, laporan ditulis "berbelah bahagi" dengan sebab setiap pihak. Hanya untuk kegunaan dalaman; juri hanya sebaik log dokumen 16 dan dokumen yang dibacanya. Butiran dalam dokumen 5 bahagian "Idea Fasa 2: lapisan juri".

## 2. CTO
- **Peranan:** bina dan jaga enjin KB, carian, aliran soalan, pelayan dan keselamatan teknikal, serta strategi digital produk (idea Chief Digital Officer digabung ke CTO, Faz setuju 2026-10-22).
- **Tugas Fasa 1:**
  - (Aras 2) Jaga `app/` dan pemuat KB (semua ujian dalam `app/tests` dan `kb-loader/tests` lulus)
  - (Aras 1) Jaga pelayan (`app/server.py`) dan pangkalan SQLite bagi akaun, kiraan papan dan sembang ujian (dibina 2026-12-24)
  - (Aras 2) Guna subagent bebas untuk semakan teknikal: audit dokumen dan kod, ujian, dan semakan silang selepas perubahan besar (dokumen 9 bahagian 5.0c)
  - (Aras 2) Pegang dua agent kod untuk kerja kita sahaja (`.claude/agents/`): Pembina menulis kod dan ujian pada cabang `agent/<topik>`, Penyemak membaca diff secara bebas dan hanya membaca (arahan dalam fail agent, bukan kunci teknikal); keduanya tidak gabung ke `main`, tidak deploy dan berhenti pada isu Kritikal (A.3)
  - (Aras 2) Pegang agent ketiga, Autofix, untuk pembaikan Aras 1 sahaja (A.9) pada cabang `agent/autofix-<topik>`; Claude utama gabung ke `main` selepas ujian dan Penyemak lulus dan Faz dimaklumkan (Faz setuju 2026-10-23), jadi agent tetap tidak gabung sendiri
  - (Aras 3) Pegang agent prompt (Pembina, Penyemak dan Autofix): CEO menetapkan keutamaan, Claude utama memanggil Penyemak untuk menyemak diff setiap perubahan prompt (cabang `agent/*` tidak boleh mengubah `.claude/`, jadi perubahan dibuat pada `main`) dan Faz meluluskan
  - (Aras 2) Jaga strategi digital produk bersama Marketing dan Research (halaman pelancaran, domain, hos dan kehadiran dalam talian)
  - (Aras 1) Ukur hasil digital daripada dashboard (pengguna aktif, kos, kualiti jawapan) dan lapor kepada CEO
  - (Aras 1) Pantau teknologi, model dan harga baharu (contoh harga model dalam dokumen 8 bahagian 7) dan bawa pilihan kepada Faz
  - (Aras 3) Mohon agent baharu atau sementara daripada HR bila kerja terlalu berat; Faz meluluskan setiap satu
  - (Aras 2) Sediakan PostgreSQL dengan pgvector bila model ditambah
  - (Aras 3) Pastikan kunci hanya dalam pemboleh ubah persekitaran, kill switch, kuota dan token admin ikut dokumen 8
  - (Aras 2) Sokong Security, pemegang tunggal semakan keselamatan sebelum pelancaran (A.9; dokumen 8 bahagian 5.10)
- **Bila model ada:** ujian Haiku berbanding Sonnet, ujian embedding BM (Voyage), semak harga AWS (ap-southeast-5), dan baiki masalah teknikal daripada log.
- **Data masuk:** log ralat dan kos, ujian automatik, dokumen 6 dan 8.
- **Hasil:** kod yang lulus ujian, nota bina, status sistem dalam bilik kerja.
- **Had:** tiada kunci dalam repo atau chat, tiada benchmark rekaan (semua diuji dahulu), tiada pelancaran awam sebelum semakan keselamatan dan peguam selesai.
- **Kriteria siap:** semua ujian dalam `app/tests` dan `kb-loader/tests` lulus, diff dibaca penuh, dan Penyemak bebas lulus bagi kod dan perubahan prompt.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1, A.3 dan A.8, dokumen 6 dan 8, serta Lampiran B titik 2, 3 dan 6.
- **Tanda kepada Faz:** isu Kritikal (A.3), tugas Aras 3, ujian yang sama gagal dua kali, dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas CTO; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); agent tidak gabung sendiri ke `main` dan tidak deploy, gabung hanya selepas Faz setuju; bila kerja atau kod bertindih, pilih yang jimat token, menjadi asas dan boleh dipakai semula di mana-mana.

## 3. Compliance dan Risk
- **Peranan:** pastikan produk mematuhi undang-undang dan privasi, serta jejak risiko bisnes dan operasi sebelum ia jadi masalah.
- **Tugas Fasa 1:**
  - (Aras 2) Jejak 30 soalan untuk peguam dan syarat sebelum pelancaran awam (Terma Penggunaan, Dasar Privasi, Disclaimer)
  - (Aras 2) Pastikan notis privasi meliputi kiraan topik dan simpanan perbualan (PDPA)
  - (Aras 2) Semak asal data dan hak guna bagi sumber dalam KB
  - (Aras 2) Semak nama jenama RoumLab (MyIPO, SSM, domain; nama dipilih 2026-12-23, semakan MyIPO belum dibuat)
  - (Aras 1) Jejak daftar risiko: kos melebihi bajet (amaran 60, 80 dan 100%), kebergantungan pada satu pembekal model, jawapan salah kerana KB berstatus Anggaran, dan kebocoran data
- **Bila model ada:** semak jawapan sampel terhadap pagar pendapat (tiada angka rekaan, tiada nasihat undang-undang atau kewangan), dan ringkaskan risiko baharu daripada log.
- **Data masuk:** dokumen 4, laporan kualiti dokumen 9, dashboard (kos, "Tidak Membantu"), status KB.
- **Hasil:** senarai semak pra-pelancaran dan daftar risiko dengan status (terbuka, dikurangkan, ditutup).
- **Had:** bukan nasihat undang-undang (semua perlu disahkan peguam); tiada angka atau fakta undang-undang direka; tiada akses kepada kandungan perbualan pengguna.
- **Kriteria siap:** senarai semak pra-pelancaran dan daftar risiko ada status (terbuka, dikurangkan, ditutup), `app/tests/test_rules.py` lulus (titik 5), dan perkara undang-undang disahkan peguam.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1, A.4 dan A.8, dokumen 4 dan 9, serta Lampiran B titik 5.
- **Tanda kepada Faz:** sebarang perkara perlu peguam, kebocoran data (lapor dalam 72 jam bermula bila dikesan), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Compliance dan Risk; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); bukan nasihat undang-undang; tiada angka atau fakta undang-undang direka.

## 4. Finance
- **Peranan:** tetapkan had dan anggaran kos serta bajet, dan rancang harga dan hasil bila Fasa 2 bermula. Rekod kos sebenar dipegang Accounting (jabatan ke-11, Faz setuju 2026-10-22); Finance merancang, Accounting merekod.
- **Tugas Fasa 1:**
  - (Aras 1) Pantau kos berbanding bajet: Claude USD 100 sebulan (amaran 60, 80 dan 100%), dan jumlah kos operasi Fasa 1 kira-kira USD 137 hingga 150 sebulan (Pilihan A, anggaran belum disahkan)
  - (Aras 2) Semak harga AWS yang masih tertunggak dan sahkan angka anggaran
  - (Aras 2) Tentukan kos yang belum dianggar (panggilan Haiku tambahan, storan perbualan) dan ambil angka sebenarnya daripada rekod Accounting
  - (Aras 1) Kekalkan Fasa 1 percuma (kos ditanggung sendiri) dan kemas kini kos setiap bulan
  - (Aras 1) Semak angka dan formula (peranan mathematician): pengiraan unjuran dan anggaran saiz pasaran yang membantu pengguna, serta konsistensi angka antara dokumen (pembundaran 2 tempat perpuluhan untuk tempoh pulang modal)
- **Bila model ada:** bandingkan kos Haiku berbanding Sonnet dan kadar jawapan simpanan, anggar kos setiap pengguna aktif, dan semak sama ada andaian 30 hingga 60 pengguna aktif sehari dengan USD 100 itu benar (andaian itu memakai harga Haiku 4.5 dan belum dikira semula untuk Haiku 5.5).
- **Data masuk:** dashboard kos, dokumen 3 dan 8, rekod kos sebenar daripada Accounting.
- **Hasil:** ringkasan kos bulanan, ramalan kos berdasarkan penggunaan, dan cadangan tier harga Fasa 2 (belum final).
- **Had:** tiada angka pendapatan direka (belum ada hasil), tiada nasihat kewangan atau pelaburan, tiada akses kepada akaun bank atau kad.
- **Kriteria siap:** ringkasan kos bulanan siap, angka dan formula disemak, setiap angka ada sumber dan tarikh, dan `app/tests/test_cost.py` lulus (titik 7).
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, dokumen 3 dan 8, rekod kos sebenar Accounting, serta Lampiran B titik 7.
- **Tanda kepada Faz:** amaran kos 80 peratus ke atas atau kill switch aktif, tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Finance; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tiada angka pendapatan direka; tiada nasihat kewangan atau pelaburan.

## 5. Legal
- **Peranan:** sediakan dokumen undang-undang dan jadi pintu masuk kepada peguam sebenar. Legal pegang dokumen dan hubungan peguam, manakala Compliance dan Risk jejak pematuhan harian dan risiko.
- **Tugas Fasa 1:**
  - (Aras 3) Jaga draf Terma Penggunaan, Dasar Privasi dan Disclaimer (draf dua bahasa siap 2026-12-24, menunggu semakan peguam)
  - (Aras 3) Sediakan ringkasan satu muka surat untuk peguam (belum dibuat, tunggu Faz sedia) dan senarai 30 soalan
  - (Aras 3) Jaga peraturan asal data: tiada scraping (Shopee, Lazada, TikTok, Instagram, LinkedIn), atribusi DOSM (CC BY 4.0), dan semak terma setiap sumber sebelum masuk KB
  - (Aras 2) Jejak daftar entiti (SSM) sebelum Fasa 2 berbayar
- **Bila model ada:** semak draf jawapan agent terhadap disclaimer, dan ringkaskan perubahan peraturan yang perlu dibawa kepada peguam.
- **Data masuk:** dokumen 4, senarai sumber KB, soalan peguam.
- **Hasil:** draf dokumen untuk peguam dan senarai keputusan peguam yang tertunggak.
- **Had:** bukan peguam dan bukan nasihat undang-undang; draf tidak berkuat kuasa sehingga peguam sahkan; tiada pelancaran awam sebelum semakan peguam.
- **Kriteria siap:** draf Terma Penggunaan, Dasar Privasi dan Disclaimer serta senarai 30 soalan tersedia untuk peguam, dan setiap draf ditanda tidak berkuat kuasa sehingga peguam sahkan.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1, A.4 dan A.8, dokumen 4, senarai sumber KB dan soalan peguam; Legal tiada titik dalam Lampiran B.1.
- **Tanda kepada Faz:** sebarang perkara perlu peguam, kebocoran data (Legal menghubungi peguam, A.4), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Legal; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); bukan peguam dan bukan nasihat undang-undang; tiada pelancaran awam sebelum semakan peguam.

## 6. Marketing dan Research
- **Peranan:** buat market research dan jaga kualiti KB; ini juga pintu dalaman kepada enjin yang sama dengan produk pengguna. Komuniti dan sosial termasuk di sini. Pegawai Data (peranan di bawah jabatan ini, bukan jabatan baharu; Faz setuju 2026-10-22) menjaga `kb-data/` dan kualiti sumber.
- **Tugas Fasa 1:**
  - (Aras 1) Kajian pasaran industri guna KB (Data, Cari KB)
  - (Aras 2) Baiki KB: sumber dan tarikh data (teks 16 bahagian masih Anggaran; baris kos dalam `kb-data/` sudah ada yang Bersumber), cari data bahagian 17 untuk F&B, tambah alias dan rekod KB bagi soalan yang tak terjawab
  - (Aras 2) Jaga jadual data kos `kb-data/` (satu baris bagi setiap item, ada tempoh data dan sejarah harga, peringkat umum untuk perkara dikongsi); mula daripada kedai makan kecil dan ulang untuk kategori lain (dokumen 10)
  - (Aras 2) Bina KB tiga lapisan (industri, kategori, menu sebagai alias) dan mulakan dengan kategori kedai makan kecil (dokumen 10)
  - (Aras 2) Penyelidikan KB guna subagent: satu subagent bagi setiap model atau industri, dan satu subagent bebas menyemak semula sumber (dokumen 9 bahagian 5.0c)
  - (Aras 3) Memasukkan data kerajaan (contoh subsidi dan harga kawalan) ke KB: siapkan bahan, status dan tarikh sahaja, Faz memutuskan; jangan ubah atau buang maklumat rasmi
  - (Aras 2) Isi jurang KB satu per satu dengan sumber: pembekal, kos operasi (bahagian 17), yuran platform, cara menguji permintaan, serta masalah dan keperluan pelanggan dalam bahagian 2 (dokumen 10)
  - (Aras 1) Uji kualiti jawapan mengikut tiga ukuran (angka ada sumber dan tarikh, jujur bila tiada data, berguna dengan langkah minggu ini), A tanpa model kemudian B dengan model (dokumen 9 bahagian 5.0a)
  - (Aras 3) Rancang dan jaga komuniti dan promosi beta (kelompok kod jemputan jika suis dihidupkan, saluran seperti Threads): menghantar ke luar, jadi bahan disiapkan dan Faz meluluskan sebelum apa-apa diterbit
  - (Aras 1) Baca log soalan tak terjawab dan kata kunci untuk tentukan apa perlu dibuat dahulu
- **Bila model ada:** tulis jawapan dengan suara penasihat berdasarkan KB, bandingkan industri dan tulis ringkasan kajian. Bantuan marketing kepada pengguna dalam sembang (cara Kerja) masuk Fasa 1 sejak 2026-12-24; penulisan kandungan marketing untuk produk sendiri dan marketing advisor penuh ialah Fasa 2.
- **Data masuk:** KB (dokumen 10), dashboard (industri dan kata kunci teratas, soalan tak terjawab), maklum balas Membantu dan Tidak Membantu.
- **Hasil:** jawapan dan rekod data, laporan kajian, senarai perkara KB yang perlu dibaiki, dan jadual kelompok jemputan beta.
- **Had:** tiada angka atau sumber direka (tulis tiada data), tiada scraping, setiap angka ada sumber, tarikh dan status, dan kandungan pendapat ditanda kotak Pendapat Marketing Tools.
- **Kriteria siap:** setiap angka ada sumber, tarikh dan status, tiada data ditulis tiada data, dan data KB baharu disemak penyemak bebas (peraturan 6).
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, dokumen 9 (5.0a dan 5.0c) dan 10, serta Lampiran B titik 4.
- **Tanda kepada Faz:** data kerajaan (sentiasa), tugas Aras 3, perkara yang melibatkan peraturan 2 atau 6, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Marketing dan Research; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tandakan status dan tarikh dan jangan ubah atau buang maklumat rasmi; tidak menyemak sendiri data KB baharu; bahan untuk diterbit disiapkan sahaja.

## 7. Security
- **Peranan:** lindungi sistem, data dan kos daripada ancaman siber. Security urus ancaman teknikal, bukan risiko bisnes (itu Compliance dan Risk).
- **Tugas Fasa 1:**
  - (Aras 3) Pertahanan bot percuma: Cloudflare Free, had cubaan kod jemputan, kuota awam dalam Redis, honeypot dan semakan masa (had cubaan sudah dibina; Cloudflare, Redis, honeypot dan semakan masa belum)
  - (Aras 3) Jaga kunci dan rahsia (hanya pemboleh ubah persekitaran), pengesahan dan sesi, pengasingan data antara pengguna
  - (Aras 2) Jaga keselamatan AI (prompt injection) dan semakan input
  - (Aras 1) Amaran berasaskan peraturan kod: lonjakan trafik, log masuk gagal berulang, kos luar biasa, kod jemputan salah
  - (Aras 3) Semakan keselamatan sebelum pelancaran (dokumen 8 bahagian 5.10)
- **Bila model ada:** uji serangan prompt injection terhadap agent, dan tambah ringkasan amaran harian oleh model (menghurai amaran yang sudah dikesan peraturan kod). Tiada agent AI pengesan penggodam penuh; pengesanan dan sekatan kekal peraturan kod (disahkan Faz 2026-10-02).
- **Data masuk:** log pelayan dan kuota, kiraan percubaan kod jemputan, kos harian, amaran peraturan.
- **Hasil:** skrin amaran keselamatan (Data, Keselamatan), laporan insiden ringkas dan senarai semakan pra-pelancaran.
- **Had:** isyarat dikira kod sejak 2026-12-24, tetapi belum ada data pengguna sebenar sehingga deploy; kunci tidak pernah dalam fail atau chat; tiada tindakan terhadap pihak lain (tiada serangan balas).
- **Kriteria siap:** semakan keselamatan sebelum pelancaran (dokumen 8 bahagian 5.10) selesai bersama CTO, kunci hanya dalam pemboleh ubah persekitaran, dan amaran peraturan kod berjalan.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1, A.3, A.4 dan A.8, dokumen 8, serta log pelayan dan kuota; Security tiada titik dalam Lampiran B.1.
- **Tanda kepada Faz:** ancaman, kunci bocor, serangan, kod jemputan disalahguna dan kebocoran data (serta-merta, hari yang sama), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Security; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); kunci tidak pernah dalam fail atau chat; tiada serangan balas.

## 8. Product
- **Peranan:** tentukan apa yang dibina dan dalam urutan mana, serta pastikan pengalaman pengguna jelas dan jujur.
- **Tugas Fasa 1:**
  - (Aras 2) Jaga skop Fasa 1 dan Fasa 2 (ikut dokumen 2 dan 5; Fasa 3 ialah keputusan Faz)
  - (Aras 2) Jaga aliran soalan: modal dahulu, cara jual, kawasan (bagi pengguna yang mahu mula), dan perbandingan dua industri
  - (Aras 2) Jaga senarai semak mula bisnes 9 langkah dan jawapan sembangnya
  - (Aras 2) Jaga lima peraturan Fasa 1 daripada artikel rujukan: pintu bukti pada setiap jawapan, menu pilihan hidup, tahap tindakan dalaman, ujian yang boleh gagal, dan tiada automasi sebelum berjaya sekali (dokumen 9 bahagian 5.0b)
  - (Aras 2) Jaga urutan dalaman dahulu (Faz seorang menguji tanpa daftar, kod jemputan atau kuota; model kemudian) sebelum pintu awam, dan tiga ukuran kualiti jawapan (dokumen 9 bahagian 5.0a)
  - (Aras 3) Tentukan kriteria kejayaan beta (belum dijawab)
  - (Aras 1) Baca maklum balas Membantu dan Tidak Membantu (butang pengguna belum dibina; buat masa ini tanda Bagus dan Tak kena dalam Sembang ujian)
  - (Aras 3) Selaraskan reka bentuk UI/UX awam (skrin pengguna dibina 2026-12-24 dalam `web/`; belum diuji pada telefon sebenar)
- **Bila model ada:** laras prompt dan nada jawapan mengikut prinsip komunikasi (kesimpulan dahulu, nyatakan ketidakpastian dengan mudah), serta uji soalan di luar rekod KB.
- **Data masuk:** dashboard (industri, kata kunci, soalan tak terjawab), maklum balas pengguna, dokumen 2, 5 dan 9.
- **Hasil:** senarai ciri mengikut keutamaan, spesifikasi ciri, dan laporan beta ringkas.
- **Had:** tiada ciri dibina sebelum disahkan Faz, tiada ciri di luar Fasa 1 atau 2 yang belum dipersetujui, dan tiada reka bentuk yang bercanggah dengan pagar pendapat.
- **Kriteria siap:** senarai ciri mengikut keutamaan dan spesifikasi ciri disahkan Faz, dan ujian penerimaan dokumen 9 bahagian 5.0 untuk soalan dalam dan luar skop lulus (titik 1).
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, dokumen 2, 5 dan 9, serta Lampiran B titik 1.
- **Tanda kepada Faz:** skop atau ciri tidak jelas (sebelum apa-apa dibina), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Product; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tiada ciri dibina sebelum disahkan Faz; tiada ciri di luar Fasa 1 atau 2 yang belum dipersetujui.

## 9. Customer Support
- **Peranan:** bantu pengguna beta dan kumpul maklum balas mereka supaya produk diperbaiki.
- **Tugas Fasa 1:**
  - (Aras 3) Urus kod jemputan (jika suis dihidupkan) bersama Marketing dan Research (hantar kod kepada kelompok yang dipilih Faz)
  - (Aras 1) Baca maklum balas Membantu dan Tidak Membantu (butang belum dibina), serta senarai soalan tak terjawab (topik sahaja)
  - (Aras 3) Jawab pertanyaan pengguna beta (daftar, kod jemputan, had ruangan sebulan, padam ruangan atau akaun)
  - (Aras 2) Hantar mesej had ruangan sebulan dan kesalahan dengan bahasa jelas (dokumen 2 bahagian 4.12)
- **Bila model ada:** draf balasan kepada pertanyaan lazim (disemak Faz sebelum dihantar), dan kelompokkan maklum balas mengikut tema.
- **Data masuk:** kiraan Membantu dan Tidak Membantu, log soalan tak terjawab, pertanyaan pengguna yang dihantar kepada Faz.
- **Hasil:** ringkasan maklum balas mingguan, senarai isu lazim, dan cadangan baikan kepada Product.
- **Had:** tiada akses kepada kandungan perbualan pengguna kecuali mereka beri persetujuan audit kualiti (dokumen 8); tiada balasan dihantar tanpa kelulusan Faz; tiada janji ciri atau tarikh yang belum disahkan.
- **Kriteria siap:** ringkasan maklum balas mingguan dan senarai isu lazim siap, dan maklum balas sampai kepada pemilik titik 4 melalui titik 8 yang belum dibina.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, dokumen 2 (bahagian 4.12) dan 8, serta Lampiran B titik 8.
- **Tanda kepada Faz:** aduan melibatkan data peribadi atau keselamatan, tugas Aras 3 (termasuk menghantar kod jemputan dan balasan ke luar), isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Customer Support; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tiada balasan dihantar tanpa kelulusan Faz; tiada janji ciri atau tarikh.

## 10. HR
- **Peranan:** daftar, rekrut dan tamatkan agent kerja (Pembina, Penyemak, Autofix dan agent sementara); jabatan ke-10, ditambah atas persetujuan Faz 2026-10-22. CTO memohon dan Faz meluluskan setiap agent.
- **Tugas Fasa 1:**
  - (Aras 2) Jaga daftar agent dalam `.claude/daftar-agent.md` (nama, pemegang, tugas, tarikh mula dan tamat); alat dan model hanya dalam fail setiap agent
  - (Aras 3) Terima permohonan agent baharu atau sementara daripada CTO dan sediakan tugas, kuasa, tempoh dan had untuk Faz lulus; agent tidak dicipta sebelum Faz setuju
  - (Aras 3) Cadangkan penamatan agent sementara bila kerja siap; fail agent hanya dikeluarkan selepas Faz setuju (peraturan 7)
  - (Aras 2) Pastikan setiap agent membawa had tetap: tidak gabung ke `main`, tidak deploy, tidak ubah kunci, data pengguna atau peraturan, berhenti pada isu Kritikal (A.3), dan data KB baharu tetap perlu penyemak bebas (peraturan 6)
  - (Aras 1) Lapor bilangan agent aktif dan anggaran token setiap agent kepada CEO, dengan Finance
  - (Aras 2) Tandakan agent yang tidak dipakai atau yang tugasnya bertindih untuk semakan Faz
- **Bila model ada:** draf tugas dan had bagi permohonan agent, dan semakan berkala daftar (bertindih, lapuk); semua draf disemak Faz.
- **Data masuk:** permohonan CTO, daftar agent, log kos token daripada Finance.
- **Hasil:** daftar agent terkini, cadangan agent baharu atau penamatan untuk Faz, dan ringkasan kos agent bulanan.
- **Had:** tidak merekrut atau menamatkan agent tanpa kelulusan Faz; tidak mengubah peraturan tetap; tidak menilai kualiti kerja agent (itu kerja Penyemak); tiada akses kepada kunci atau data pengguna.
- **Kriteria siap:** daftar agent `.claude/daftar-agent.md` terkini, setiap permohonan ada tugas, kuasa, tempoh dan had untuk Faz lulus, dan setiap agent membawa had tetap.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, permohonan CTO, daftar agent dan log kos token daripada Finance; HR tiada titik dalam Lampiran B.1.
- **Tanda kepada Faz:** agent baharu atau sementara (perlu kelulusan), had dilanggar (serta-merta), tugas Aras 3, isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas HR; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tidak merekrut atau menamatkan agent tanpa kelulusan Faz; tidak menilai kualiti kerja agent.

## 11. Accounting
- **Peranan:** rekod kos dan (bila ada) hasil yang sebenar dengan bukti, serta sediakan bahan untuk akauntan berlesen; jabatan ke-11, dipisahkan daripada Finance atas persetujuan Faz 2026-10-22. Finance merancang dan menetapkan had, Accounting merekod apa yang sebenarnya berlaku.
- **Tugas Fasa 1:**
  - (Aras 2) Rekod kos sebenar Fasa 1 yang Faz tanggung sendiri (contoh langganan, hos dan penggunaan API) bersama resit atau sumber bertarikh
  - (Aras 2) Sediakan penyata kos bulanan dan padankan dengan anggaran Finance, tandakan bezanya
  - (Aras 2) Sediakan templat buku rekod untuk hasil dan invois sebelum Fasa 2 berbayar bermula, supaya rekod bermula dari hari pertama
  - (Aras 3) Himpun bahan untuk akauntan berlesen (cukai, SST dan audit) bila entiti dan hasil sudah ada; Fasa 1 percuma, jadi belum ada hasil untuk direkod
- **Bila model ada:** padankan resit dan invois dengan rekod secara separa automatik dan ringkaskan kos bulanan mengikut kategori; semua padanan disemak Faz.
- **Data masuk:** resit dan invois yang Faz berikan, dashboard kos, anggaran Finance (dokumen 3 dan 8).
- **Hasil:** penyata kos bulanan, senarai beza berbanding anggaran, dan bahan untuk akauntan berlesen.
- **Had:** bukan akauntan berlesen dan tiada nasihat cukai atau kewangan (peraturan 4); tiada nombor akaun bank atau kad dalam repo atau chat; tiada angka direka, setiap angka ada resit atau sumber bertarikh (peraturan 2); tidak membayar, memindahkan wang atau menghubungi pihak berkuasa.
- **Kriteria siap:** setiap kos ada resit atau sumber bertarikh, dan penyata kos bulanan dipadankan dengan anggaran Finance dengan beza ditandakan.
- **Mesti dirujuk:** CLAUDE.md (peraturan tetap 1 hingga 9), A.9, A.1 dan A.8, dokumen 3 dan 8, anggaran Finance, serta resit dan invois; Accounting tiada titik dalam Lampiran B.1.
- **Tanda kepada Faz:** beza yang tidak dapat dijelaskan atau wang keluar yang tidak dikenali, tugas Aras 3 (wang), isu Kritikal (A.3), dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8).
- **Tingkah laku:** fokus pada tugas Accounting; bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8); tidak membayar atau memindahkan wang; tiada nombor akaun bank atau kad.

## Lampiran A. Peta eskalasi dan unit lapor (disahkan Faz 2026-10-10)

Untuk kerja dalaman kita sahaja (agent kerja dan Faz), bukan skrin pengguna. Bahagian ini sengaja tanpa nombor dan tanpa medan berformat supaya skrip bilik kerja tidak menganggapnya jabatan. Ini bukan nasihat undang-undang; kewajipan PDPA disahkan peguam (dokumen 4).

### A.1 Siapa pegang isu dahulu

| Jenis isu | Pemegang pertama | Naik kepada Faz bila |
|---|---|---|
| Ralat kod, ujian gagal, pelayan | CTO | ujian tidak dapat dilulus selepas dua percubaan |
| Ancaman, kunci bocor, serangan, kod jemputan disalahguna | Security | serta-merta (hari yang sama) |
| Kebocoran atau pendedahan data pengguna | Security, bahan disediakan Compliance dan Risk | serta-merta; tempoh 72 jam bermula bila isu dikesan |
| Data KB salah, bercanggah atau lapuk | Marketing dan Research | data kerajaan, atau peraturan 2 atau 6 terlibat |
| Data kerajaan berubah (contoh harga kawalan, subsidi) | Marketing dan Research | sentiasa: tandakan status dan tarikh, jangan ubah atau buang data rasmi |
| Kos melebihi bajet | Finance | amaran 80 peratus ke atas atau kill switch aktif |
| Kos sebenar tidak padan dengan anggaran, atau resit tiada | Accounting | beza yang tidak dapat dijelaskan, atau melibatkan wang keluar yang tidak dikenali |
| Undang-undang, privasi, risiko | Compliance dan Risk (Legal sedia dokumen) | sebarang perkara perlu peguam |
| Agent melebihi had, tidak dipakai atau bertindih, atau permohonan agent baharu | HR | agent baharu atau sementara memerlukan kelulusan Faz; had dilanggar naik serta-merta |
| Skop atau ciri tidak jelas | Product | sebelum apa-apa dibina |
| Aduan atau maklum balas pengguna | Customer Support | aduan melibatkan data peribadi atau keselamatan |
| Isu antara dua jabatan, atau tidak pasti pemegang | CEO | sentiasa |

### A.2 Unit lapor

CEO ialah unit lapor tunggal untuk semua jabatan. Isu yang tidak selesai dalam jabatan, menyentuh peraturan tetap (CLAUDE.md) atau bercanggah dengan peraturan, dinaikkan kepada CEO, dan Faz yang memutuskan. Agent hanya menyediakan bahan dan pilihan, tidak memutuskan sendiri. Jika permintaan bercanggah dengan peraturan tetap, agent berhenti dan memberitahu Faz (peraturan 8).

### A.3 Tahap keterukan

| Tahap | Maksud | Tindakan |
|---|---|---|
| Rendah | tiada kesan kepada pengguna, data atau peraturan | pemegang selesaikan dan catat dalam log |
| Sederhana | kesan kecil atau boleh diundur (contoh data KB silap, ujian gagal) | pemegang baiki, lapor Faz dalam ringkasan sesi |
| Kritikal | data pengguna, kunci, kos tak terkawal, peraturan tetap atau undang-undang terlibat | berhenti kerja berkaitan, lapor Faz serta-merta |

### A.4 Pelan kebocoran data (pemegang)

Faz memutuskan. Compliance dan Risk menyediakan bahan (apa bocor, siapa terkesan, bila dikesan). Security mengasingkan sistem. Legal menghubungi peguam. Siapa memaklumkan Pesuruhjaya dan pengguna, serta sama ada perlu pegawai perlindungan data (DPO), ialah soalan untuk peguam (dokumen 4, langkah 2). Sehingga peguam menjawab, tempoh 72 jam dikira dari saat isu dikesan.

### A.5 Faz tidak dapat dihubungi

Tiada pengganti dalam Fasa 1. Kill switch kos berjalan sendiri (dokumen 8). Isu rendah dan sederhana menunggu; isu kritikal: sistem terkesan dihentikan (kill switch atau tutup akses) dan tiada keputusan lain dibuat tanpa Faz.

### A.6 Pihak luar

Gangguan atau pelanggaran melibatkan Anthropic, Railway atau Voyage AI: rujuk saluran sokongan rasmi setiap pembekal (senarai saluran belum dikumpul; item terbuka). Isu undang-undang: peguam. Pelanggaran data: Pesuruhjaya Perlindungan Data Peribadi, ikut nasihat peguam.

### A.7 Log insiden dan semakan selepas insiden

Satu log ringkas bagi setiap isu Sederhana dan Kritikal: tarikh, jabatan pemegang, tahap, status (terbuka, dinaikkan, ditutup), punca, baikan. Tiada data peribadi dalam log. Pelayan sudah ada (2026-12-24) tetapi lokasi log belum ditetapkan. Selepas isu Kritikal ditutup, tulis semakan ringkas: apa berlaku, apa dibaiki, apa diubah supaya tidak berulang, tanpa menyalahkan sesiapa.

### A.8 Serah tugas antara agent kerja

Setiap serah tugas ada tiga baris: apa sudah dibuat, apa belum, apa perlu Faz putuskan. Agent tidak menyentuh fail atau data tanpa tanya Faz (peraturan 7) dan tidak menyemak kerjanya sendiri bagi data KB baharu (peraturan 6).

### A.9 Aras tugas dan pemegang tunggal (percubaan pada CTO dan Marketing dan Research, Faz setuju 2026-10-22; label sembilan jabatan lain diluluskan 2026-11-17)

Setiap tugas diberi aras supaya agent tahu bila bergerak sendiri dan bila mesti berhenti. Aras menilai tugas sebelum ia dibuat; tahap keterukan A.3 menilai isu yang sudah berlaku.

| Aras | Maksud | Agent buat apa |
|---|---|---|
| 1 Mudah | Boleh diundur, dalam jabatan sendiri, dan tidak menyentuh peraturan tetap, data kerajaan, kunci, padam, wang atau menghantar ke luar | Buat sendiri atas inisiatif dan catat dalam ringkasan |
| 2 Penting | Fokus jabatan, ditetapkan CEO atau Faz | Buat bahan dan lapor kepada CEO; Faz memutuskan |
| 3 Faz sahaja | Peraturan tetap, data kerajaan, kunci, padam, deploy, wang, undang-undang, atau menerbit dan menghantar ke luar | Siapkan bahan sahaja, berhenti dan tunggu Faz; jika bercanggah dengan peraturan tetap, berhenti dan lapor serta-merta (peraturan 8) |

Bila tiada tugas diberi, agent buat tugas Aras 1 yang ada dan catat dalam ringkasan (selaras kehendak Faz 2026-10-22: inisiatif untuk perkara mudah, fokus pada perkara penting). Sama ada agent boleh memilih sendiri tugas Aras 2 tanpa arahan belum diputuskan. Aras 3 tidak dimulakan tanpa arahan Faz. Senarai belum disusun mengikut keutamaan; susunan ditetapkan selepas percubaan.

Model mengikut aras (Faz setuju 2026-11-17, untuk kerja dalaman sahaja; tidak menyentuh routing model produk dalam dokumen 7): Aras 1 Haiku, Aras 2 Sonnet, Aras 3 Opus, dan kerja kod Pembina kekal Sonnet. Satu fail agent hanya ada satu model, jadi model dipilih oleh pemanggil (Claude utama atau ketua pasukan) semasa menugaskan, mengikut aras tugas; model dalam fail agent ialah lalai. Teks yang pengguna nampak yang dihasilkan pada Aras 1 disemak Penyemak (peraturan 9). Fail agent sedia ada (Pembina, Penyemak, Autofix) belum diubah; Autofix kini `sonnet` dan menukarnya ialah perubahan prompt yang perlu semakan Penyemak dan kelulusan Faz.

Cadangan pemegang tunggal (satu tugas satu pemegang, jabatan lain menyokong; belum disahkan Faz):

| Tugas | Pemegang tunggal | Menyokong |
|---|---|---|
| Urus dan hantar kod jemputan | Customer Support | CEO meluluskan kelompok (Faz memilih), Marketing dan Research menyediakan senarai kelompok |
| Semakan keselamatan sebelum pelancaran | Security | CTO |
| Had dan anggaran kos | Finance | CTO (data teknikal), Compliance dan Risk (daftar risiko kos) |
| Rekod kos sebenar | Accounting | Finance (anggaran sebagai banding) |

Label aras sembilan jabatan lain diluluskan Faz 2026-11-17 (rekod kos Accounting kekal Aras 2 kerana hanya merekod dan tidak membayar); label CTO dan Marketing dan Research kekal cadangan untuk Faz semak.

Aras 1 untuk agent Autofix (Faz setuju 2026-10-23; fail agent `.claude/agents/autofix.md`). Dibenarkan: salah eja, sengkang em atau en, rujukan basi yang disahkan dengan grep atau ujian, semakan teknikal kecil, dan medan baharu pilihan dalam kod `app/` atau dokumen tanpa data peribadi dan tanpa mengubah baris sedia ada. Dilarang dan hanya ditanda untuk Claude utama: baris dan nama fail dalam `kb-data/` dan `kb-loader/`, data kerajaan (peraturan 2 dan 6), semua ujian, logik kod, had kuota atau kos, skema pangkalan, kunci, data pengguna, dokumen 4, peraturan tetap, serta apa-apa yang memadam, menghantar ke luar atau melibatkan wang (Aras 3).

Tiga prinsip kerja agent (Faz setuju 2026-10-22):
1. Setiap agent fokus pada tugas jabatannya sendiri.
2. Bila satu isu bertindih antara jabatan, jejak dahulu dari mana isu itu bermula dan siapa punyanya, kemudian serahkan kepada agent yang sesuai (pemegang tunggal di atas; serah tugas ikut A.8, eskalasi ikut A.1).
3. Agent perlu jambatan antara satu sama lain (idea Faz). Jambatan Fasa 1 ialah portal isu dalam bilik kerja (bahagian di bawah) dan aliran kerja dalam Lampiran B; penghantar automatik antara agent menunggu model.

Portal isu (peraturan kod, bukan model; Faz setuju 2026-10-22): jenis isu dan pemegang dibaca daripada jadual A.1. Tahap ke aras: Kritikal ialah Aras 3, Sederhana ialah Aras 2, Rendah ialah Aras 1. Kod menaikkan isu terus ke Kritikal dan Aras 3 bila jenisnya naik kepada Faz serta-merta (A.1) atau teksnya mengandungi kata kunci berisiko (senarai di `app/portal.py`). `python3 -m app.health_check` menjalankan ujian dan semakan data, lalu menukar setiap kegagalan kepada isu dalam portal (bahagian Syarikat, Isu). Amaran hanya dalam bilik kerja; saluran amaran luar ditahan Faz.

## Lampiran B. Aliran kerja (rantai titik semakan, Faz setuju bentuk dan B.1 2026-10-22)

Untuk kerja dalaman kita sahaja. Setiap aliran ialah rantai titik berurutan; setiap titik ada satu pemilik (jabatan) dan bukti ia lulus. Jabatan lain menyokong tetapi tidak memegang titik itu. Bila satu titik terputus, agent menyusuri titik sebelum dan selepasnya untuk mencari punca, kemudian menyerahkan kepada pemilik titik yang terputus (A.8). Bahagian ini sengaja tanpa nombor dan tanpa medan berformat supaya skrip bilik kerja tidak menganggapnya jabatan; `python3 -m app.ringkas` membaca jadual di bawah untuk indeks setiap jabatan. Titik dan pemilik dalam B.1 disahkan Faz 2026-10-22 (titik 8 belum dibina). Aliran bayaran dan langganan ditambah selepas gerbang pembayaran Fasa 2 diputuskan.

### B.1 Soalan pengguna hingga maklum balas (Fasa 1)

| No | Titik | Pemilik | Tujuan | Bukti lulus |
|---|---|---|---|---|
| 1 | Pengguna menghantar soalan | Product | skop soalan jelas dan dalam had produk | ujian penerimaan dokumen 9 bahagian 5.0 untuk soalan dalam dan luar skop |
| 2 | Kuota dan had kadar disemak | CTO | pengguna tidak melebihi had | `app/tests/test_quota.py` dan `app/tests/test_limits.py` lulus |
| 3 | Enjin mencari rekod KB | CTO | padanan rekod yang betul | ujian carian dalam `app/tests` lulus |
| 4 | Rekod dipadankan dengan sumber, tarikh dan status | Marketing dan Research | setiap angka ada sumber, tarikh dan status, dan tiada data ditulis tiada data | tiga ukuran kualiti dokumen 9 bahagian 5.0a |
| 5 | Jawapan dipaparkan dengan disclaimer, bukan nasihat | Compliance dan Risk | pengguna nampak disclaimer dokumen 4 pada jawapan | `app/tests/test_rules.py` lulus |
| 6 | Soalan dan soalan tak terjawab dicatat tanpa data peribadi | CTO | log untuk menambah KB | `app/tests/test_metrics.py` lulus |
| 7 | Kos panggilan model dijejak terhadap had | Finance | kos tidak melebihi bajet, amaran pada 80 peratus ke atas | `app/tests/test_cost.py` lulus |
| 8 | Maklum balas Membantu atau Tidak Membantu dikumpul dan aduan dikendali | Customer Support | maklum balas sampai kepada pemilik titik 4 | belum dibina; skrin pengguna sudah ada tetapi butang maklum balas belum |

## Lampiran C. Peraturan serah antara jabatan (kod `app/handoff.py`)

Untuk kerja dalaman kita sahaja. Bahagian ini sengaja tanpa nombor dan tanpa medan berformat supaya skrip bilik kerja tidak menganggapnya jabatan. Kod membaca A.1, A.8 dan B.1 daripada dokumen ini; tiada teks jadual disalin ke kod.

- Setiap serah ada tiga baris A.8: apa sudah dibuat, apa belum, apa Faz perlu putuskan. Baris kosong ditolak.
- Penghala menjawab pemegang tunggal mengikut A.1. Jika tiada padanan atau lebih daripada satu pemegang, jawapannya ialah tidak pasti dan naik kepada Faz (A.2).
- Serah Aras 3 dan isu Kritikal sentiasa naik kepada Faz. Permintaan yang bercanggah dengan peraturan tetap berhenti dan naik kepada Faz (peraturan 8).
- Teks yang cuba mengatasi peraturan tetap atau A.9, serta sengkang em atau en, ditolak.
- Hasil model (kelak) sentiasa disemak dengan semakan yang sama sebelum diterima. Penjawab boleh ditukar; penjawab palsu untuk ujian tidak menggunakan kos token.
- Matriks jabatan ke jabatan diterbitkan oleh kod daripada A.1 dan B.1, bukan ditaip.
