# Marketing Tools 10: Pangkalan Pengetahuan (Knowledge Base)

Dokumen ini ialah isi yang dimuatkan ke dalam pangkalan data RAG Marketing Tools: templat industri, 12 industri (format 16 bahagian), pasaran serantau dan rangka kerja analisis. Dokumen 1 hingga 5 menerangkan apa dan kenapa; dokumen 6 hingga 9 menerangkan bagaimana Marketing Tools dibina.

---

---

## Templat Industri dan Cara Tambah Industri Baharu
Templat tetap supaya industri baharu hanya perlu mengikut format yang sama. Status: disahkan Faz 2026-10-01.

### Templat 16 Bahagian (sedia ada untuk 12 industri)
1. Saiz Pasaran | 2. Siapa Pembeli | 3. Trend Semasa | 4. Peluang Terbaik untuk SME | 5. Risiko Utama | 6. Data Demografi Negeri | 7. Saluran Jualan Online | 8. Lokasi Fizikal Terbaik | 9. Harga Pasaran & Cadangan Harga | 10. Pesaing Utama | 11. Musim & Puncak Jualan | 12. Peraturan & Lesen | 13. Modal Permulaan Anggaran | 14. Potensi Pendapatan | 15. Strategi Pemasaran Berkesan | 16. Petua Pakar Marketing Tools
- Bahagian 9, 13 dan 14 (harga, modal, potensi pendapatan) menjadi rujukan bagi modul Unjuran Pendapatan; dalam Fasa 1 ia dipaparkan sebagai julat berlabel anggaran, bukan input pengiraan automatik
- Setiap bahagian dalam industri baharu mesti ada baris cap data (lihat bawah) dan metadata penuh seperti dokumen 6 bahagian 4.2: sumber, source_type, data_year_month, next_review, reviewed_by, change_frequency, status dan needs_verification
- Setiap bahagian mesti ada baris Maksud dan Implikasi untuk SME ditulis dengan perkataan sendiri (lihat Prinsip tiga lapisan di bawah)

### Sumber Cadangan Mengikut Bahagian
| Bahagian | Sumber utama |
|---|---|
| Saiz pasaran, trend | DOSM, SME Corp, MATRADE, MITI |
| Demografi negeri | DOSM / OpenDOSM (CC BY 4.0) |
| Harga barang runcit/bahan | ManaMurah, sumber rasmi harga (nyatakan tarikh) |
| Peraturan & lesen | KKM, JAKIM, MITI, SSM, majlis tempatan, LHDN/Kastam (SST), maklumat umum, sahkan dengan pihak berkuasa |
| Modal, pendapatan, pesaing | Anggaran/KB, wajib label anggaran melainkan ada sumber |

### Daftar pautan rujukan (disahkan Faz 2026-10-08, disemak akses 2026-10-08)
Tujuan: semua industri merujuk senarai sumber yang sama dan boleh menyemak rekod masing-masing dengan lebih terperinci. Ini daftar pautan rujukan untuk dibuka dan dipetik dengan kata sendiri, bukan pautan afiliasi dan bukan senarai untuk diambil secara automatik. Peraturan tetap: tiada scraping; jika halaman tidak boleh dibaca, Faz tampal kadar atau teks itu. Hanya pautan peringkat laman utama atau halaman yang sudah dibuka dalam kerja kita disenaraikan; pautan halaman dalam ada dalam lajur `sumber_url` fail `kb-data/`. Syarat penggunaan setiap platform belum disemak peguam.

**Kumpulan 1: kerajaan dan badan rasmi** (jenis sumber Rasmi)
| Sumber | Pautan | Untuk apa | Status akses |
|---|---|---|---|
| DOSM / OpenDOSM | https://open.dosm.gov.my | Demografi, harga PriceCatcher, indeks harga (CC BY 4.0, nyatakan atribusi) | Dibuka, 32 baris Bersumber dalam `kb-data/` |
| PriceCatcher, KPDN dan DOSM | https://open.dosm.gov.my/data-catalogue/pricecatcher | Harga runcit bahan mentah | Dibuka |
| KPDN | https://www.kpdn.gov.my | Harga kawalan, subsidi, siling | Dibuka |
| data.gov.my | https://data.gov.my | Data terbuka kerajaan (nyatakan atribusi) | Belum dibuka dalam kerja kita; tiada sambungan API automatik, perubahan dikesan melalui semakan manual (dokumen 12 Lampiran A.1) |
| SSM | https://www.ssm.com.my | Pendaftaran perniagaan dan syarikat | Dibuka |
| TEKUN Nasional | https://www.tekun.gov.my | Pembiayaan mikro | Dibuka |
| KKM (FoSIM, pendaftaran premis makanan) | https://fosim.moh.gov.my | Pendaftaran premis dan sijil makanan | Tamat masa semasa dibuka pada 2026-10-08, cuba semula kemudian |
| JAKIM / Halal | https://www.halal.gov.my | Sijil halal | Disebut dalam nota, belum dibuka dalam kerja kita |
| SME Corp, MATRADE, MITI | https://www.smecorp.gov.my, https://www.matrade.gov.my, https://www.miti.gov.my | Saiz pasaran, eksport, dasar | Disebut dalam dokumen, belum dibuka dalam kerja kita |
| DBKL | https://www.dbkl.gov.my | Lesen dan yuran premis KL | Dibuka |
| MBSA | https://www.mbsa.gov.my | Senarai semak lesen dan kursus pengendali, Shah Alam | Dibuka |
| MPAJ | https://www.mpaj.gov.my | Lesen dan yuran Ampang Jaya | Dibuka |
| Tenaga Nasional (myTNB) | https://www.mytnb.com.my | Tarif elektrik | Dibuka |
| Air Selangor | https://content.airselangor.com | Tarif air | Dibuka |

**Kumpulan 2: platform dan aplikasi** (jenis sumber Notis platform; rujuk halaman rasmi sahaja, tiada pengambilan data secara automatik)
| Sumber | Pautan | Untuk apa | Status akses |
|---|---|---|---|
| Shopee (Pusat Bantuan) | https://help.shopee.com.my | Yuran dan polisi penjual | Dibuka, 1 baris Bersumber |
| Shopee Seller Centre | https://seller.shopee.com.my | Komisen kategori termasuk makanan | Tidak boleh dibaca oleh alat pada 2026-10-08 (dua semakan); Faz tampal kadar |
| ShopeeFood | https://shopeefood.com.my | Komisen penghantaran makanan | Dibuka |
| Grab | https://www.grab.com | Komisen GrabFood | Dibuka (siaran media 2021, Lapuk); kadar semasa belum disahkan |

**Kumpulan 3: tidak boleh dibuka oleh alat** (jangan cuba memintas)
| Sumber | Sebab | Cara |
|---|---|---|
| Berita Harian | Disekat robots.txt | Guna media lain atau Faz tampal teks |
| X (Twitter) | Disekat robots.txt | Faz tampal teks atau tangkapan skrin |

Peraturan penggunaan: Bersumber hanya untuk Rasmi, Media atau Notis platform dengan tarikh jelas; blog dan agregator (contoh ManaMurah) sentiasa Anggaran. Semak daftar ini setiap kali kajian KB baharu, dan tambah baris hanya selepas pautan itu benar-benar dibuka.

### Kata kunci carian asas mengikut industri (disahkan Faz 2026-10-09)
Tujuan: kajian data seterusnya lebih cepat dan murah. Ini kata carian, bukan data; tiada angka. Gabungkan dengan lokasi (Kuala Lumpur, Selangor) dan tahun semasa. Kaedah, operator carian dan tertib cari ada dalam dokumen 9 bahagian 5.0c. Setiap carian ditanda Tiada data jika tiga carian berbeza tidak memberi hasil.

Kata kunci umum semua industri: harga jual; modal permulaan; kos buka perniagaan; kos bulanan; sewa; gaji; lesen perniagaan dan nama PBT; jualan harian; untung bersih; pesaing; francais (jika ada). Sumber rasmi: DOSM, open.dosm.gov.my, data.gov.my, SME Corp, MATRADE, MIDA, SSM.

| Industri | Kata kunci khusus | Pihak rasmi untuk dicari |
|---|---|---|
| 2 Fesyen dan pakaian | kos stok fesyen, harga borong pakaian, kos jahit, tudung dan baju kurung, butik, pop-up fesyen | SME Corp, MATRADE, PBT |
| 3 Kecantikan dan penjagaan kulit | notifikasi kosmetik, kos formulasi OEM, harga produk kulit, salun, spa, komisen ejen | NPRA (notifikasi kosmetik), KKM, JAKIM (halal) |
| 4 Wangian dan minyak wangi | harga minyak wangi, kos botol dan pembungkusan, wangian OEM, harga bahan wangian, label wangian | NPRA, JAKIM, SIRIM |
| 5 E-commerce dan dropship | yuran platform, komisen Shopee Lazada TikTok Shop, kos iklan, kos penghantaran, dropship pembekal | Notis platform rasmi, MyCC, SST (Kastam) |
| 6 Perkhidmatan (pembersihan, baik pulih) | harga servis pembersihan, kadar upah tukang, kos peralatan, lesen kontraktor, kontrak penyelenggaraan | CIDB, PBT, SSM |
| 7 Pendidikan dan tuisyen | yuran tuisyen, sewa pusat tuisyen, gaji guru tuisyen, daftar pusat tuisyen, kelas dalam talian | KPM, PBT |
| 8 Makanan ringan | kos pengeluaran snek, harga borong snek, label dan pembungkusan, nombor pendaftaran premis, pembekal bahan mentah | KKM, JAKIM, FAMA, PriceCatcher |
| 9 Barangan rumah | harga borong barangan rumah, kos import, perabot kecil, sijil produk, kos penghantaran barang besar | SIRIM, MATRADE, JKDM |
| 10 Kraf dan kraftangan | harga bahan kraf, jualan kraf, bazar kraf, pameran kraf, kos tapak pameran | Kraftangan Malaysia, MATRADE |
| 11 Perkilangan | kos mesin, sewa kilang, lesen pengilangan, kos tenaga dan air, gaji operator, MOQ pembekal | MIDA, MITI, SME Corp |

Peraturan: nama pihak rasmi di atas ialah tempat untuk mencari, bukan bukti. Angka hanya masuk `kb-data/` selepas kaedah dokumen 9 bahagian 5.0c dan penyemak bebas (peraturan 6).

### Prinsip tiga lapisan: Marketing Tools faham, bukan salin
Setiap maklumat dalam KB dipecah kepada tiga lapisan supaya Marketing Tools memahami data dan menerangkannya dengan bahasa sendiri:
1. **Fakta:** angka atau peraturan bersama sumber dan tarikh (cap data). Angka dikekalkan tepat dan bersumber; ia tidak diubah
2. **Maksud:** apa erti fakta itu, ditulis dengan perkataan sendiri, bukan menyalin ayat sumber
3. **Implikasi untuk SME:** apa yang pengguna patut buat atau berhati-hati
- Baris "Maksud" dan "Implikasi untuk SME" dipasang pada semua 16 bahagian bagi 12 industri (192 bahagian) dan pada setiap 6 negara serantau; perpustakaan rangka kerja ialah kaedah, bukan data, jadi tidak memerlukannya
- Maksud dan implikasi hanya menggunakan fakta yang sedia ada dalam bahagian itu; tiada angka atau peraturan baharu direka
- Dalam jawapan, Marketing Tools menggabungkan Maksud dan Implikasi mengikut soalan pengguna; angka disebut bersama sumber; ayat sumber tidak disalin

### Cap data pada setiap bahagian
Setiap bahagian bernombor (1 hingga 16) dan setiap negara serantau bermula dengan satu baris cap:
`Data setakat | Jenis sumber | Disemak oleh | Semak seterusnya | Kekerapan berubah` (bahagian 6 menyebut jadual SQL; bahagian 12 menyebut pihak berkuasa).
- Nilai semasa untuk semua bahagian dalam dokumen ini ialah "tidak diketahui (anggaran), anggaran Marketing Tools, belum disemak, semak seterusnya 2026-12". Tarikh tidak direka; apabila sesuatu bahagian disahkan terhadap sumber, baris cap dan metadata dikemas kini serta ditulis dalam log di bawah
- Label pilihan (hanya ditulis jika bukan nilai lalai): Tahap risiko (peraturan), Khalayak, Berkuat kuasa dari, Berkuat kuasa hingga, Sumber diterbitkan, Diambil pada, Nota percanggahan, Tarikh semakan, Sumber, Pautan sumber, Nilai minimum, Nilai maksimum, Unit. Semua bahagian 12 sudah bertanda Tahap risiko: peraturan; selebihnya biasa dan untuk semua khalayak
- Label dan nilai dalam baris cap kekal Bahasa Melayu (kandungan); skrip pemuat memetakannya ke medan English (dokumen 6 bahagian 4.6)
- Kekerapan lalai (boleh diubah): suku tahun untuk trend, saluran, pesaing dan pemasaran; bulanan untuk harga dan demografi (daripada SQL); tahunan untuk selebihnya
- Angka yang sentiasa berubah (kadar tukaran, statistik DOSM dan BNM) tidak ditulis tetap dalam teks; ia diambil daripada jadual SQL

### Log kemas kini KB (mengikut bulan)
| Bulan | Perubahan |
|---|---|
| 2026-10 | Kadar tukaran serantau dikemas kini kepada kadar BNM purata 1 Sep 2026 (SGD, BND, THB, PHP, SAR, AED) |
| 2026-10 | Disahkan: ambang lesen pembuatan MITI (RM2.5 juta atau 75 pekerja), ambang SST (RM500,000; makanan dan minuman RM1.5 juta), sumbangan pembuatan kepada KDNK 22.1% (World Bank 2025) |
| 2026-10 | Disahkan: data DOSM daerah KL dan Selangor (2022 dan 2024); KL hanya ada 2022 |
| 2026-10 | Format metadata baharu dan baris cap data dipasang pada 176 bahagian dan 6 negara |
| 2026-10 | Prinsip tiga lapisan (fakta, maksud, implikasi untuk SME) dimasukkan; baris Maksud dan Implikasi dipasang pada semua 176 bahagian industri dan 6 negara serantau; setiap angka dalam baris itu disemak wujud dalam bahagian asal. Teks ditulis oleh AI; sampel dibaca Faz pada 2026-10-01 dan dinilai ok (bacaan penuh oleh manusia belum dibuat) |
| 2026-10 | Semakan fakta industri dan serantau terhadap sumber web: dibetulkan yuran SSM, rujukan GST, populasi dan pendapatan negeri (DOSM), halal JAKIM, komisen platform, UPSR dan PT3, nama portal MATRADE dan tender, e-commerce Indonesia, halal Indonesia dan Brunei, peratus Muslim Brunei, AVA kepada SFA, prinsip Cialdini |
| 2026-10 | Belum dapat disahkan (kekal berlabel anggaran, needs_verification benar): saiz pasaran beauty, fesyen, wangian dan snek; GMV TikTok Shop Malaysia; statistik peratusan pembeli; bahagian platform e-commerce Thailand; saiz e-commerce GCC; peratusan halal APAC; pasaran tuisyen, pembersihan dan baik pulih; pematuhan SIRIM dan Suruhanjaya Tenaga untuk produk elektrik |
| 2026-10 | Tujuh medan metadata baharu dalam skema (dokumen 6 bahagian 4.2); 11 bahagian peraturan (bahagian 12) ditanda Tahap risiko: peraturan; medan lain menggunakan nilai lalai sehingga diisi apabila disahkan |
| 2026-10 | Pusingan semakan penuh (7 agent): 135 baris dipatch merentas 11 industri, 6 negara serantau dan rangka kerja. Dibetulkan: saiz pasaran F&B, kecantikan (trade.gov USD 3.7 bilion, CAGR 5.6%), wangian, e-dagang Thailand dan Filipina, populasi negeri dan negara, yuran notifikasi kosmetik NPRA (RM50 setiap produk), JAKIM (96 badan, 48 negara), lesen perkhidmatan (Akta KWSP 1991, Akta PERKESO 1969, SPAN), peraturan mainan KPDN. Angka tanpa sumber boleh dipercayai dibuang atau ditulis tanpa angka dan ditanda anggaran, tidak disahkan |
| 2026-10 | Penemuan penting: Kaodim ditutup 1 Julai 2022; JD Central Thailand ditutup 3 Mac 2023; Careem Now Saudi dikurangkan Mei 2026; duti import THB 1,500 Thailand dihapus 1 Jan 2026. Tular sejak 17 Sep 2026: dakwaan syarat 30% ekuiti bumiputera untuk pusat tuisyen mulai 2027 (KPM kata sedang semak dasar); BELUM DISAHKAN, tidak dimasukkan dalam bahagian industri |
| 2026-10 | Masih tidak dapat disahkan (sumber berbayar Statista atau tiada sumber awam): pakaian Muslim USD 1.8 bilion, wangian Malaysia, halal APAC, bahagian platform e-dagang Thailand, GCC USD 50 bilion, pasaran tuisyen, pembersihan dan baik pulih. Semuanya sudah ditulis semula sebagai anggaran atau kualitatif

### Proses Tambah Industri (di luar runtime Marketing Tools)
1. Pilih industri; kumpul data per bahagian daripada sumber di atas (sesi penyelidikan dengan carian web)
2. Isi templat 16 bahagian dengan metadata sumber/tarikh/status
3. Semakan: angka ada sumber; anggaran dilabel; peraturan dan lesen disahkan; tiada dakwaan tanpa asas
4. Faz lulus sebelum masuk KB
5. Masukkan ke RAG: potong mengikut bahagian, tag (industri, bahagian, tarikh, status)
6. Jadualkan semakan suku tahun

### Struktur tiga lapisan (disahkan Faz 2026-10-02, belum dibina dalam KB)
- Lapisan 1, industri (contoh F&B). Lapisan 2, kategori atau cara jual: di sini butiran utama diletak (modal, kos operasi, pembekal, yuran platform, lesen, cara uji permintaan, risiko) kerana ia sama untuk semua menu dalam satu kategori. Lapisan 3, menu (contoh nasi campur, mee goreng): hanya alias yang menunjuk ke kategori, ditambah butiran kecil yang berbeza ikut menu iaitu bahan utama, kos bahan dan harga jual rujukan. Menu bukan model perniagaan
- Senarai lama kategori F&B (sebelum keputusan 7 kategori di bawah): gerai pasar malam, cloud kitchen, cafe kecil, homemade delivery, katering, kios mall. Kategori yang belum ada ketika itu: **kedai makan kecil** (warung, kopitiam, restoran kecil), dan nasi campur serta mee goreng tergolong di bawahnya
- **Keputusan 7 kategori F&B (disahkan Faz 2026-10-02):** gerai pasar malam, kedai makan kecil, food truck, homemade delivery, katering, cloud kitchen, kios mall. Siap (data kos dalam `kb-data/`): gerai pasar malam, kedai makan kecil, cloud kitchen, homemade delivery, katering, food truck dan kios mall. Ketujuh-tujuh kategori F&B sudah ada data kos
- Peraturan memisahkan kategori: kategori baharu hanya bila pemacu kos utama berbeza (modal, kos tetap, lesen atau cara jual). Jika hanya bahan dan resipi berbeza, ia kumpulan menu atau jenis masakan (contoh Thai, mamak, nasi kandar di bawah kedai makan kecil)
- Sub-jenis dengan medan khas di bawah kategori induk (bukan kategori sendiri): cafe kecil, kedai minuman, kedai kek dan roti. Medan khas: peralatan, margin, musim, lesen bersyarat (contoh MeSTI jika mengilang). Dinaikkan jadi kategori hanya jika sumber Rasmi atau Media bertarikh menunjukkan beza ketara
- Kajian 2026-10-02 (tiga penyelidik dan satu penyemak bebas, kemudian empat ujian kos): sumber rasmi membahagi F&B mengikut tiga paksi berbeza (MSIC jenis aktiviti, PBT jenis lesen dan lokasi, KKM fungsi premis). Rejim lesen berbeza ketara: gerai atau penjaja, food truck, makanan di rumah, katering. Premis tetap, minuman dan bakeri kedai guna rejim sama. Empat ujian kos (cafe, kios mall, kedai minuman, kedai kek dan roti) semuanya "data tak cukup" dengan semua angka Anggaran; kios mall paling cenderung berbeza (sewa seunit, caj servis, levi, jam wajib, tanggal semula kiosk) tetapi baru satu titik harga bertarikh
- Jenis di luar sasaran Fasa 1: kantin dan kafeteria institusi, restoran makanan segera dan rangkaian, restoran besar. Francais ialah calon kategori ke-8 hanya jika pengguna bertanya (yuran dan royalti pemacu kos berbeza); sumber francais setakat ini lemah
- Pembetulan wajib bila data dimasukkan: 14 kod MSIC 2008 bahagian 56 (bukan 15); jarak 40 m food truck MPPD ialah dari jalan masuk atau kawasan sekitar sekolah, hospital, pasar awam dan kawasan penjaja, dan hanya garis panduan satu PBT; kategori FoSIM P1 hingga P4 hanya dari blog sehingga halaman rasmi KKM ditemui; MSIC 2025 akan menggantikan MSIC 2008 (struktur kod 56 belum disahkan)
- Subagent bebas ikut lapisan (dokumen 9 bahagian 5.0c): satu bagi setiap kategori, satu bagi setiap kumpulan menu, dan satu penyemak berasingan. Bermula dengan kategori kedai makan kecil
- Ujian pilot nasi campur (2026-10-02): penyelidik menjumpai 18 sumber (3 rasmi); penyemak bebas menyemak 11 dakwaan utama dan mendapati 6 sah, 4 sebahagian dan 1 salah. Pembetulan wajib sebelum masuk KB: komisen ShopeeFood 30% hanya contoh pengiraan dalam notis (hanya SST 6% ke 8% pada 1 Mac 2024 sah); julat RM50,000 hingga 200,000 ialah "restoran kecil casual", manakala kedai makan atau kopitiam RM30,000 hingga 80,000; statistik "60% restoran gagal" tiada sumber asal; harga nasi campur RM3.50 hanya satu kafeteria universiti; kenaikan beras RM2,350 ke RM3,200 setiap tan metrik untuk beras import sahaja; halaman gaji minimum JTKSM hanya ada tajuk. Medan yang kekal "tiada data": utiliti, gas, caruman KWSP dan PERKESO, pembekal ayam, kos bahan setiap pinggan, komisen rasmi Grab dan foodpanda, cara uji permintaan khusus nasi campur. Kos operasi sebenar mungkin memerlukan temu bual peniaga

### Jadual data kos (`kb-data/`, disahkan Faz 2026-10-02)
- Data kos disimpan sebagai jadual CSV, satu baris bagi setiap item, berasingan daripada dokumen ini dan belum dimuat oleh `kb-loader`. Lajur: item, jenis kos (modal permulaan, kos operasi, bahan mentah, yuran platform, lesen, harga jual, pasaran), peringkat (umum, industri, kategori, menu), industri, kategori, menu, nilai minimum dan maksimum, unit, tempoh data, sumber, tarikh sumber, jenis sumber, status dan nota. Lihat `kb-data/README.md`
- Peringkat "umum" (contoh gaji minimum, KWSP, tarif air) disimpan sekali dan terpakai kepada semua industri
- Sejarah dan tahun: harga baharu ditambah sebagai baris baharu dengan tempoh data lain dan tidak menimpa yang lama, supaya ada sejarah harga dan data lapuk boleh ditanda
- Harga daripada pengguna: bila sistem tidak tahu harga bahan, ia boleh bertanya pengguna. Fasa 1: jawapan itu hanya dipakai dalam jawapan pengguna itu dan tidak disimpan. Fasa 2: disimpan sebagai jenis sumber "Laporan pengguna", dilabel belum disahkan, tanpa identiti, hanya digunakan bila ada beberapa laporan (penapis angka pelik), dan hanya selepas notis privasi dan peguam (dokumen 4 soalan 14; dokumen 5). Arah Faz 2026-10-22: laporan dikumpul untuk kajian dalaman sahaja dan tidak dipaparkan kepada pengguna lain; ia disusun mengikut kategori kemudian peniaga daripada senarai tetap (contoh pasar raya: Jaya Grocer, Mydin), dan peniaga di luar senarai masuk baris "belum dikelaskan" untuk manusia, bukan teks bebas. Dibina 2026-12-27 dengan suis mati (dokumen 2 bahagian 7), dengan jenis barang dan tempat daripada senarai tetap; nama peniaga tidak diambil
- `kb-data/fnb/fnb-kios-mall.csv` (2026-10-09): 24 baris (2 Bersumber, 3 Anggaran, 4 Lapuk, 15 Tiada data), disemak penyemak bebas dan dibetulkan. Jurang besar: sewa kiosk mall, modal ubah suai, harga jual menu dan jualan peniaga tiada angka bersumber selepas carian berulang. Purata sewa mall IGB REIT ialah Anggaran (jenis sumber Notis platform, penanda aras kasar seluruh mall, bukan kiosk). Angka modal ialah dakwaan francais.
- `kb-data/fnb/fnb-food-truck.csv` (2026-10-09): 30 baris (2 Bersumber, 17 Anggaran, 5 Lapuk, 6 Tiada data), disemak penyemak bebas dan dibetulkan. Anggaran modal bercanggah antara sumber (RM15,000 hingga RM435,000), semuanya Anggaran dan belum disahkan; blog penyewa trak ada kepentingan komersial. Jurang: fi lesen DBKL dan PBT Selangor semasa, sewa tapak, parkir, kos gas dan penjana, purata harga jual.
- `kb-data/fnb/fnb-katering.csv` (2026-10-08): 27 baris (6 Bersumber, 13 Anggaran, 3 Lapuk, 5 Tiada data), disemak penyemak bebas dan dibetulkan. Harga katering daripada agregator dan blog ialah Anggaran. Jurang: modal peralatan, peratus kos bahan, jualan bulanan, musim puncak dan pecahan negeri (ditanda Tiada data atau belum dicari mengikut had kedalaman).
- Fail setakat ini: `kb-data/fnb/fnb-kedai-makan-kecil.csv` (46 baris: 36 ada nilai dan 10 "Tiada data") dan `kb-data/fnb/fnb-gerai-pasar-malam.csv` (28 baris: 19 ada nilai dan 9 "Tiada data"), hasil penyelidik dan penyemak bebas dengan pembetulan. Harga bahan yang dikongsi semua kategori F&B (contoh ayam) disimpan pada peringkat industri. Dalam kategori gerai pasar malam, jurang terbesar ialah sewa tapak dan fi lesen penjaja PBT di Lembah Klang yang tiada sumber bersumber, jadi tidak diisi; data pelanggan dan risiko banyak anekdot dan bazar Ramadan (dilabel Anggaran dengan nota). Ujian automatik `app/tests/test_kbdata.py` menyemak lajur, status, tarikh dan syarat "Bersumber" Disemak bebas 2026-10-08: `kb-data/fnb/fnb-cloud-kitchen.csv` (27 baris disemak dan 15 lagi didapati sepadan semasa sumber yang sama dibuka; 4 dibetulkan; 8 baris bernilai yang tertinggal disemak kemudian pada hari sama dan 4 dibetulkan, jadi semua baris bernilai kini disemak bebas). Ditambah 2026-10-08: `kb-data/fnb/fnb-kos-kongsi.csv` (31 baris: 10 Bersumber, 12 Anggaran, 2 Lapuk, 7 Tiada data; kos pembekal dan kos operasi dikongsi semua kategori F&B; satu penyelidik dan satu penyemak bebas; empat baris bertindih digugurkan dan pembetulan wajib dibuat, termasuk gaji chef maksimum dan caj asas IWK yang rupanya ada pada halaman rasmi). Jurang yang kekal: gaji F&B khusus (calon laporan DOSM Survei Gaji dan Upah 2024), yuran sampah PBT, sewa purata rasmi NAPIC, harga kawalan tepung, harga borong sayur dan ikan dan bahan beku, harga rasmi LPG komersial. Ditambah 2026-10-08: `kb-data/fnb/fnb-homemade-delivery.csv` (37 baris: 15 Bersumber, 11 Anggaran, 1 Lapuk, 10 Tiada data; seorang penyelidik dan satu penyemak bebas yang membuka semula 28 sumber, 11 pembetulan wajib dibuat; jurang terbesar: yuran dan prosedur sijil home-based food KKM untuk Selangor dan KL, lesen PBT dari rumah, kos label, komisen Shopee kategori makanan, kos pembungkusan, saiz pasaran). Ditambah 2026-10-03: `kb-data/fnb/fnb-cafe-kecil.csv` (29 baris: 4 Bersumber, 20 Anggaran, 5 Tiada data; dua penyelidik dan satu penyemak bebas yang membuka semula 15 sumber; 7 baris dibetulkan). Hampir semua angka modal cafe kecil datang daripada blog vendor POS, jadi kekal Anggaran. Jurang: sewa lot kecil, susu, gula, makanan ringan, suntikan thypoid, fi PBT di luar MBPJ dan MBSA, dan jualan harian cafe bertempat duduk. Angka modal bahagian 13 teks (RM30,000 hingga 80,000) selari dengan blog StoreHub 2023 tetapi blog Eats365 2026 meletakkan jumlah realistik RM50,000 hingga 100,000. Ditambah 2026-10-03: `kb-data/fnb/fnb-cloud-kitchen.csv` (70 baris: 7 Bersumber, 31 Anggaran, 12 Lapuk, 20 Tiada data; dua penyelidik dan satu penyemak bebas yang membuka semula semua sumber). Tiada kadar rasmi komisen Grab, foodpanda atau ShopeeFood: hanya notis Grab 2021 (Lapuk) dan blog yang bercanggah (Grab 15 hingga 22% lawan 25 hingga 30%), jadi semua Anggaran dan dibiarkan bersebelahan. Tarif TNB 27.03 sen/kWh kekal Anggaran kerana laman TNB tidak dapat dibuka. Ditambah 2026-10-04: `kb-data/fnb/fnb-bahan-mentah-pricecatcher.csv` (45 baris bahan mentah F&B peringkat industri fnb: 32 harga PriceCatcher Rasmi dan Bersumber, dan 13 baris harga atau status ditetapkan kerajaan: minyak paket bersubsidi, gula kawalan, tepung gandum kawalan, siling lama ayam dan telur (Lapuk), subsidi 2022 dan subsidi telur 2025 (Lapuk), dan empat baris Tiada data: status siling ayam 2026 serta skim perayaan Deepavali 2025, Krismas 2025 dan Aidilfitri 2026) daripada PriceCatcher KPDN dan DOSM (data terbuka, CC BY 4.0 menurut halaman katalog), September 2026. Setiap baris: julat median negeri (nilai_min dan nilai_max), median kebangsaan dalam nota, harga runcit bukan harga borong pembekal. Penyemak bebas mengira semula semua 32 baris daripada fail Parquet; pembetulan: pembundaran, tarikh cerapan sebenar bagi tujuh item yang hanya dilapor hujung minggu, negeri seri, dan ayat "bersubsidi" yang tiada sumber pada mulanya dibuang, kemudian dipulihkan dengan sumber (baris harga kerajaan). Semua kategori F&B kini ada fail CSV sendiri (lihat `kb-data/README.md`). Enjin `app/` kini membaca semua CSV dalam `kb-data/` (carian mengikut kategori atau jenis kos). Ditambah 2026-10-21: industri 2, Fesyen dan pakaian, dalam folder `kb-data/fesyen/` (`fesyen-pakaian-muslim-tudung.csv` 15 baris dan `fesyen-pakaian-umum-butik.csv` 12 baris; nilai lajur industri ialah `fashion`; dua penyelidik dan satu penyemak bebas yang membuka semula 19 sumber dan mencari sendiri di laman lain; pembetulan wajib dipakai). Jurang yang kekal Tiada data: sewa kedai kecil dan lot mall KL dan Selangor, jualan runcit pakaian DOSM, modal stok borong dan kos ubah suai butik. Satu angka sewa NAPIC (Klang Valley, 2023) tidak dimasukkan kerana unit tempoh tidak dinyatakan.

### Had kedalaman data (sementara, disahkan Faz 2026-10-08)
- Peraturan kedalaman data (sementara, Faz setuju 2026-10-08): kumpul hanya kos yang masuk dalam jawapan modal, kos sebulan, harga jual dan pesaing. Perincian lain (contoh jalur caj asas IWK, levi pekerja asing, insurans, yuran sampah PBT) ditanda Tiada data dan tidak dicari buat masa ini. Data dalam yang sudah dikumpul kekal dalam `kb-data/` dan tidak dibuang. Faz akan putuskan bila peraturan ini dilonggarkan.
- Alasan: Marketing Tools ialah alat kajian pasaran, bukan alat perakaunan; kos terlalu terperinci menambah token dan baris yang perlu disemak tanpa mengubah keputusan pengguna

### Jurang KB yang diakui (disahkan Faz 2026-10-02, belum diisi)
Empat jurang ditemui apabila soalan "nak buka" diuji, dan Faz setuju ia dicari satu per satu dengan sumber (tulis "tiada data" jika tidak boleh disahkan, tiada angka direka):
1. Pembekal (bahan mentah, pembungkusan, bekalan); sebahagian diisi 2026-10-08 dalam `kb-data/fnb/fnb-kos-kongsi.csv`, harga borong rasmi masih tiada
2. Kos operasi (sewa, gaji, utiliti); sebahagian diisi 2026-10-08 dalam `kb-data/fnb/fnb-kos-kongsi.csv`; dirancang sebagai bahagian 17 "Kos Operasi dan Pembekal", F&B dahulu (dokumen 1 dan 2)
3. Yuran platform (contoh Grab, Foodpanda, Shopee)
4. Cara menguji permintaan sebelum melabur
Tambahan: bahagian 2 KB (pelanggan) perlu merangkumi masalah dan keperluan pelanggan. Pemuat `kb-loader` kini mewajibkan tepat bahagian 1 hingga 16, jadi bahagian baharu memerlukan perubahan pemuat, dokumen 6 dan ujian

### Had & Fasa
- Rekod KB belum mencukupi dan perlu ditambah mengikut log soalan tak terjawab (Faz 2026-10-02). Fasa 1: ditambah manual dengan sumber. Fasa 2 (berbayar): model menyediakan draf rekod daripada log itu secara automatik, tetapi manusia semak sebelum masuk KB
- Fasa 1: Marketing Tools TIDAK boleh mencari/menambah industri sendiri semasa runtime (tiada data live). Industri baharu ditambah melalui proses di atas
- Fasa 2 (data live): Marketing Tools boleh menyediakan DRAF industri baharu secara automatik menggunakan templat yang sama, tetapi MESTI disemak manusia sebelum masuk KB (risiko lesen/peraturan salah)
- Industri yang belum ada dalam KB: Marketing Tools jawab dengan label "industri ini belum ada dalam pangkalan data, maklumat umum sahaja" dan tidak mengaku sebagai data disahkan

---

---

## Marketing Tools Knowledge Base: 16-Section Format (All Industries)

---

---

