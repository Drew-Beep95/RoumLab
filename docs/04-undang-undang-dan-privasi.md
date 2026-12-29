# Marketing Tools 04: Undang-undang dan Privasi

Dokumen ini menerangkan posisi undang-undang, disclaimer, privasi (PDPA) dan soalan untuk peguam. Bukan nasihat undang-undang; mesti disahkan peguam.

## Undang-undang, disclaimer dan had Marketing Tools
*Bukan nasihat undang-undang, draf perancangan. Sahkan dengan peguam sebelum launch dan sebelum Fasa 2 berbayar.*

### Posisi Produk
- Marketing Tools ialah alat maklumat dan penyelidikan pasaran berasaskan data awam dan AI, BUKAN penasihat kewangan, pelaburan, cukai, undang-undang atau audit
- Kajian pasaran tidak tergolong dalam profesion berlesen di Malaysia (setakat pemahaman kami, perlu disahkan); bersaing dengan agensi/syarikat advisory tidak salah selagi tidak menyalin laporan berbayar atau melanggar terma
- Bidang berlesen yang TIDAK boleh dimasuki: nasihat pelaburan/sekuriti (lesen Suruhanjaya Sekuriti), nasihat cukai (ejen cukai berlesen), nasihat undang-undang (peguam), audit/perakaunan

### Disclaimer (dipaparkan dalam output dan terma)
- "Maklumat penyelidikan sahaja, bukan nasihat kewangan, pelaburan, undang-undang atau cukai. Angka ialah anggaran berdasarkan sumber yang dinyatakan; sila sahkan sebelum membuat keputusan."
- Maklumat MITI/SST/geran/lesen: "Maklumat umum, sila sahkan dengan pihak berkuasa berkenaan"
- Risk Checker: "petunjuk risiko berdasarkan data", bukan jaminan hasil

### Sumber Data & Hak Cipta
- Data DOSM CC BY 4.0: letak atribusi; semak lesen setiap dataset lain
- Jangan scrape Shopee/Lazada/TikTok/Instagram/LinkedIn (melanggar terma platform, tidak stabil, risiko undang-undang), guna API rasmi, penyedia data berlesen atau data yang pengguna masukkan sendiri (Fasa 1, dilabel "dimasukkan pengguna")
- Jangan salin laporan berbayar pihak lain; ringkas dengan kata sendiri dan nyatakan sumber

### Privasi (PDPA)
*Draf perancangan, bukan nasihat undang-undang. Mesti disemak peguam sebelum pelancaran.*
- **Prinsip (dilonggarkan Faz 2026-12-23):** kumpul apa yang perlu dan dipersetujui, supaya agent boleh kenal pengguna dan membantu bisnesnya. Identiti pengguna ialah emel, nama pengguna (nama paparan) dan ID pengguna (kata laluan disimpan sebagai hash sahaja). Profil bisnes dan nota agent tentang pengguna dibenarkan jika pengguna isi sendiri, pilihan, dengan persetujuan jelas, dan boleh dilihat, diubah dan dipadam pengguna: tujuan, nama bisnes, industri, lokasi, jenis jualan, produk, harga dan kos yang pengguna beri, matlamat, saluran jualan, tempoh berniaga, jenis entiti (individu, perniagaan berdaftar, Sdn Bhd) dan nombor SSM yang pengguna taip sendiri (pilihan, bertanda tidak disahkan; produk tidak mendakwa pengesahan SSM). Atas permintaan pengguna sendiri, agent juga boleh menyimpan cara jawapan yang dia suka dan perkara lain yang dia minta diingat (Faz 2026-12-24). Semua disulitkan, diasingkan mengikut pengguna dan tidak melatih model. Notis privasi, persetujuan dan semakan peguam (soalan 2 dan 17) diperlukan sebelum pelancaran awam, kerana lebih banyak data bermakna lebih banyak kewajipan PDPA. Pengguna yang menghidupkan 2FA juga mempunyai rahsia TOTP (disimpan disulitkan), tarikh aktif dan kod pemulihan (hash sahaja), semuanya bukan data peribadi tambahan; tiada nama penuh, telefon, IC atau nombor SSM diminta
- **Pengguna awam:** tiada akaun. Perbualan dipegang sementara dalam Redis sehingga 12 tengah malam waktu Malaysia, dikunci kepada IP atau peranti; pengguna boleh memadam atau menyalin; tiada simpanan kekal
- **Pengguna berdaftar:** emel, profil bisnes dan perbualan penyelidikan disimpan automatik dalam akaun di Malaysia (AWS ap-southeast-5), dengan persetujuan jelas semasa mendaftar
- **Pemisahan data:** emel disimpan dalam jadual berasingan daripada perbualan; perbualan dikaitkan kepada `user_id` dalaman
- **Kegunaan terhad:** perbualan hanya dipaparkan semula kepada pengguna itu sendiri; tidak dikongsi, tidak dijual, tidak digunakan untuk melatih model, dan tidak dicampur ke dalam KB kongsi
- **Pengasingan antara pengguna (sekatan 100%):** tiada pengguna boleh melihat, mendapat atau dicadangkan kandungan pengguna lain, termasuk melalui jawapan Marketing Tools, ringkasan memori atau carian vektor; dikuatkuasakan dalam kod dan diuji (ujian 54)
- **Penambahbaikan Marketing Tools:** Marketing Tools tidak belajar sendiri daripada perbualan dan Claude tidak dilatih. Penambahbaikan berlaku apabila manusia mengemas kini KB, prompt dan peraturan. Sumbernya (a) maklum balas pengguna (jempol, komen) dan statistik agregat tanpa identiti, seperti industri dan jenis soalan paling kerap; (b) perbualan individu hanya jika pengguna memberi persetujuan audit berasingan, dengan emel dan nama dibuang. Kemas kini KB ditulis oleh manusia dalam bentuk fakta umum, tidak pernah menyalin teks atau data khusus pengguna
- **Hak pengguna:** melihat semula, menyalin, memadam ruangan dan memadam akaun
- **Pihak ketiga:** Claude API (Anthropic), Railway (proxy, Singapore) dan penyedia embedding (Voyage AI) memproses teks di luar Malaysia; semuanya mesti dinyatakan dalam Dasar Privasi. Semak terma pengekalan data Anthropic API. Emel dan identiti tidak dihantar kepada Claude, hanya teks soalan dan data yang perlu
- **Notis sebelum guna:** "Jangan masukkan data peribadi (IC, telefon, alamat peribadi) dalam perbualan"
- **Audit kualiti:** perbualan tersimpan boleh disemak untuk kualiti HANYA jika pengguna memberi persetujuan berasingan (kotak pilihan, tidak menghalang pendaftaran, boleh ditarik balik); emel dan nama dibuang sebelum disemak; keputusan Faz 2026-10-01, teks akhir menunggu semakan peguam
- **Kebocoran data:** ada pelan tindak balas (lihat dokumen 8, bahagian Keselamatan); kewajipan pemberitahuan disemak peguam
- **Pengekalan:** disimpan sehingga pengguna memadam; akaun tidak aktif 12 bulan dipadam automatik dengan amaran emel (nilai permulaan, dokumen 8)
- **Data komuniti (Fasa 2):** hanya data tempat dan perniagaan, bukan data peribadi, paparan agregat sahaja (lihat dokumen 5)

### Draf teks persetujuan lokasi (GPS, ditulis 2026-12-21, belum disemak Faz atau peguam)
Dipaparkan sebelum pelayar meminta lokasi (butang "Guna lokasi saya"). Pelayar akan meminta kebenaran berasingan selepas pengguna menekan Teruskan.

> **Guna lokasi anda?**
> Kami boleh guna lokasi anda sekali sahaja untuk meneka daerah anda sebagai titik mula, supaya data pasaran yang kami tunjuk sesuai dengan kawasan anda. Koordinat anda dihantar ke pelayan kami untuk dipadankan dengan peta daerah, dan kami tidak menyimpan atau merekodnya. Hanya nama daerah digunakan dalam perbualan.
> Anda akan diminta mengesahkan daerah itu. Tempat anda mahu berniaga mungkin lain, jadi anda boleh memilih daerah atau negeri lain daripada senarai, atau menyebutnya dalam soalan anda, bila-bila masa. Jika anda ada akaun, daerah yang anda sahkan diingat sebagai cadangan lalai sahaja; anda boleh menukar atau memadamnya bila-bila masa. Anda juga boleh menolak dan memilih daerah sendiri tanpa menggunakan lokasi.
> Butang: **Teruskan** dan **Pilih daerah sendiri**. Pautan: Dasar Privasi.

Syarat teknikal supaya setiap ayat itu benar (semak sebelum GPS dibuka):
1. Koordinat dihantar dalam badan permintaan (POST), bukan dalam URL; log pelayan, analitik dan metrik tidak mengandungi koordinat atau badan permintaan (selaras dokumen 8 bahagian 5.4).
2. Koordinat tidak dihantar kepada Claude, Voyage AI atau pihak lain; hanya nama daerah masuk ke konteks perbualan.
3. Teks dipaparkan sebelum panggilan lokasi pelayar dan "Pilih daerah sendiri" sama mudah dengan Teruskan; menolak tidak menghalang penggunaan.
4. Pengguna berdaftar boleh menukar dan memadam `last_district` dan `last_state` (dokumen 8 bahagian 3.1); sejak 2026-12-27 daerah baharu tidak lagi dicatat dan yang lama tidak dibawa ke ruangan lain; pengguna awam tidak disimpan.
5. Satu lokasi bagi setiap soalan mengikut keutamaan dokumen 2 bahagian 4.4: tempat yang disebut dalam soalan, kemudian pilihan dalam ruangan, kemudian ingatan akaun; lokasi GPS tidak dianggap tempat berniaga tanpa pengesahan pengguna.
6. Trafik melalui Cloudflare (WAF) dan penyedia hos dalam perjalanan; notis privasi perlu menyebut penerima ini (soalan peguam 29).

### Dokumen undang-undang diperlukan sebelum pelancaran
- Terma Penggunaan
- Dasar Privasi
- Disclaimer
- Jangka panjang: daftar entiti Marketing Tools (SSM) dan dapatkan nasihat peguam sebelum Fasa 2 berbayar
- **Draf Terma dan Dasar Privasi (2026-12-24, Faz minta):** teks dua bahasa dalam `web/src/undang.js` (sumber tunggal, dipaparkan dalam aplikasi sebagai draf), belum disemak peguam. Notis PDPA mesti dalam Bahasa Melayu dan Bahasa Inggeris (Akta 709 seksyen 7(3)). Nilai lalai Claude, belum disahkan Faz: umur 18 tahun ke atas, dan satu kotak persetujuan untuk Terma, Dasar Privasi dan simpanan perbualan
- Sebelum draf itu diterbitkan: (1) isi nama entiti berdaftar dan emel hubungan (dokumen ini bercanggah: satu tempat menyebut Roum sudah berdaftar, soalan peguam 6 menyebut belum); (2) sahkan hos sebenar sama dengan teks (AWS Malaysia, Railway Singapura, Cloudflare, penyedia emel); (3) sandaran dibuang dalam 30 hari (salinan di pelayan dibuang sendiri; fail yang Faz muat turun dibuang oleh Faz); (4) bina permintaan persetujuan semula bila versi notis berubah; (5) semakan peguam; (6) tukar `PRIVACY_NOTICE_VERSION`
- Status 2026-10-01: Faz menangguhkan perjumpaan peguam seketika; ia tetap diperlukan sebelum pelancaran awam Fasa 1 (keputusan dalam dokumen 1). Ringkasan satu muka surat untuk peguam akan disediakan bila Faz sedia

### Asal data dan kebenaran guna (status 2026-10-01)
- Marketing Tools tidak mengikis (scrape) mana-mana laman; keputusan kekal: tiada scraping Shopee, Lazada, TikTok, Instagram atau LinkedIn
- DOSM: dataset hies_district dan hh_income_district berlesen CC BY 4.0; boleh guna semula termasuk komersial dengan atribusi kepada DOSM. PriceCatcher (KPDN dan DOSM, open.dosm.gov.my/data-catalogue/pricecatcher) dipakai dengan atribusi "Sumber: PriceCatcher, KPDN dan DOSM (CC BY 4.0)"; lesen dibaca pada halaman katalog dan belum disahkan peguam. Dataset lain perlu disemak satu-satu
- Kandungan KB ditulis semula sebagai ringkasan dan angka bersumber, bukan salinan teks laman atau laporan. Fakta dan angka sebagai fakta biasanya bukan hak cipta, tetapi menyalin ayat penuh, jadual atau data daripada laporan berbayar (contoh Statista) dan blog vendor boleh melanggar terma atau hak cipta; angka yang hanya datang daripada sumber begitu dilabel anggaran dan perlu disahkan atau dibuang
- Sumber kerajaan (SSM, KKM, KPM, Kastam, MIDA, MATRADE) dirujuk sebagai maklumat awam dengan pautan; jangan salin dokumen penuh
- Prinsip tiga lapisan (fakta, maksud, implikasi) memastikan Marketing Tools menerangkan dengan bahasa sendiri dan tidak menyalin ayat sumber; semakan kod mengesan urutan 12 perkataan atau lebih yang sama dengan sumber
- Semak terma penggunaan setiap sumber sebelum dimuat ke KB. Ini soalan peguam nombor 12 dan 13

### Soalan untuk peguam
1. **Kajian pasaran:** adakah ia di luar profesion berlesen? Nasihat khusus untuk perkataan "petunjuk risiko" dan disclaimer
2. **PDPA:** apa yang perlu ada dalam notis privasi untuk perbualan awam yang diproses dan dipegang sementara sehingga 00:00 waktu Malaysia, serta penggunaan IP, kuki dan pengecam peranti untuk kuota, dan untuk emel serta perbualan pengguna berdaftar yang disimpan automatik; juga pautan kongsi laporan akhir projek yang peribadi dan boleh dibatalkan pengguna (Fasa 1, Faz 2026-12-23): siapa yang memegang pautan boleh membuka laporan, tempoh luput, dan apa yang mesti dinyatakan dalam notis privasi; pautan dibuka kepada pengguna hanya selepas semakan ini
3. **Data ke luar negara:** Claude API memproses data di luar Malaysia; apa syarat pendedahan dan persetujuan
4. **Terma Penggunaan, Dasar Privasi dan Disclaimer:** semak draf
5. **Data DOSM (CC BY 4.0):** adakah boleh digunakan secara komersial dengan atribusi, dan apakah bentuk atribusi yang betul
6. **Entiti:** perlu daftar syarikat (SSM) sebelum Fasa 2 berbayar, dan implikasi cukai atau SST ke atas langganan
7. **Kebocoran data:** kewajipan dan proses pemberitahuan
8. **Pihak ketiga dan data keluar Malaysia:** selain Anthropic, ada Railway (proxy, wilayah Singapore) dan penyedia embedding (Voyage AI) yang menerima teks; apa perlu didedahkan
9. **Profil bisnes dihantar kepada Claude:** emel, nama pengguna dan nama bisnes tidak dihantar (nama bisnes dikumpul sejak keputusan Faz 2026-12-21 tetapi tidak dihantar kepada Claude); hanya status berniaga, produk atau minat, industri, negeri, saluran, matlamat, jenis entiti, modal, keperluan, kebolehan, apa yang sudah ada, siapa membantu dan jam seminggu (Titik mula saya, 2026-12-27), serta catatan agent bagi ruangan itu jika memori dibenarkan; Hasil dan catatan jualan dalam projek yang sama turut dihantar (2026-12-27); nombor SSM juga tidak dihantar. Nyatakan dalam Dasar Privasi; bila akaun bisnes dibina (Fasa 2), semak semula
10. **Komen maklum balas:** komen bebas boleh mengandungi data peribadi; tempoh simpan 90 hari (nilai permulaan) dan asas undang-undang
11. **Pengguna bawah 18 tahun dan tarik balik persetujuan:** Marketing Tools menyasarkan 18 hingga 35 tahun tanpa semakan umur; cara tarik balik persetujuan simpan
12. **Hak cipta ringkasan artikel berita** (The Edge, The Star, Bernama) dan penggunaan sumber seperti ManaMurah dalam KB
13. **Asal dan kebenaran guna data KB:** adakah merujuk atau meringkaskan angka daripada laporan industri, blog vendor dan laman kerajaan dibenarkan; apa yang perlu dielakkan dan cara atribusi
14. **Menggunakan perbualan untuk menambah baik Marketing Tools:** adakah statistik agregat tanpa identiti dan semakan perbualan dengan persetujuan berasingan memadai di bawah PDPA; apa yang dikira "tanpa identiti" kerana teks bebas boleh mengandungi nama bisnes atau butiran lain; apa yang mesti dinyatakan dalam Dasar Privasi; juga harga, kos, sewa, yuran lesen, jenis barang, cara menjual dan daerah yang pengguna beri semasa soal jawab (dibina 2026-12-27 tetapi dimatikan sehingga soalan ini dijawab; tanpa identiti, sekurang-kurangnya 5 pengguna berbeza, kajian dalaman sahaja; dokumen 2 bahagian 7): persetujuan, notis dan penyalahgunaan; juga kenyataan bahawa log soalan tidak digunakan untuk melatih model (dokumen 7), dan risiko menghantar perbualan melalui perantara akses API pihak ketiga (dokumen 5, idea terbuka); juga pengecam pelayar tetap (HMAC, tanpa emel) untuk mengira pengguna aktif mingguan: adakah ia data peribadi, dan adakah 90 hari (andaian) tempoh simpan yang sesuai
15. **Senarai tunggu beta (dibatalkan Faz 2026-12-23, soalan ini tidak diperlukan lagi):** pengumpulan emel minat sebelum pendaftaran (tujuan, tempoh simpan, cara berhenti melanggan, apa notis privasi ringkas mesti nyatakan, dan kod jemputan dihantar kepada emel itu)
16. **Mod persendirian untuk syarikat (Fasa 2):** jika data syarikat disimpan hanya dalam akaun mereka atau diproses di sisi pengguna, apakah kenyataan yang selamat digunakan ("tidak disimpan" lawan "tidak nampak"); peranan kita sebagai pemproses atau pengawal data bila data melalui pelayan kita seketika; kebergantungan pada dasar penyedia model; dan kata-kata dalam pemasaran dan terma


## Peraturan tetap (jangan dilanggar)
Senarai pendek yang tidak boleh dilanggar oleh sesiapa yang bekerja pada Marketing Tools, termasuk Claude. Salinan ringkasnya ada dalam `CLAUDE.md` (dibaca setiap sesi) dan sebahagiannya dikuatkuasakan oleh ujian `app/tests/test_rules.py`. Ini nota perancangan, bukan nasihat undang-undang.

| No | Peraturan | Sebab dan rujukan | Dikuatkuasakan oleh |
|---|---|---|---|
| 1 | Tiada scraping: tiada kod pengikis, tiada memintas log masuk atau sekatan; sumber hanya laman rasmi, API rasmi, data terbuka, data pengguna sendiri atau carian web rasmi Claude (Faz 2026-12-25) | Tiada statut khusus tetapi risiko Akta Jenayah Komputer s.3 dan s.4, terma laman, hak cipta, PDPA (semakan 2026-10-04) | Ujian: tiada import alat pengikis atau rangkaian luar (dua pengecualian Faz, setiap satu ke satu alamat API rasmi sahaja: `app/emel.py` ke Resend, 2026-12-25, dan `app/claude.py` ke Claude, 2026-12-26; carian web dijalankan Anthropic), enjin hanya hantar ke pelayan sendiri, sumber platform hanya sebagai notis rasmi |
| 2 | Tiada angka atau sumber direka; setiap angka ada sumber, tarikh dan status; tiada data ditulis "tiada data" | Akta Perlindungan Pengguna 1999 s.9 dan s.10 (dakwaan mengelirukan) | Ujian `test_kbdata.py` (medan, tarikh, syarat Bersumber) |
| 3 | Kata sendiri, tiada salinan 12 perkataan atau lebih; atribusi DOSM dan data.gov.my | Hak cipta (Akta 1987, tiada pengecualian TDM); lesen CC BY 4.0 dan Open Data Terms 1.0 | Semakan salinan dalam `kb-loader` |
| 4 | Bukan nasihat kewangan, pelaburan, undang-undang atau cukai; tiada cadangan sekuriti; disclaimer dipaparkan | Suruhanjaya Sekuriti (SC-GN/1-2020); bidang berlesen | Ujian: halaman awam mesti ada disclaimer |
| 5 | Data pengguna terhad dan dipersetujui (dilonggarkan Faz 2026-12-23): wajib emel, kata laluan sebagai hash sahaja, nama pengguna, ID pengguna dan data 2FA pilihan (rahsia TOTP disulitkan, tarikh aktif, kod pemulihan sebagai hash); profil bisnes dan nota agent dibenarkan jika pengguna isi sendiri, pilihan, dengan persetujuan jelas, disulitkan, dan boleh dilihat, diubah dan dipadam; jenis entiti dan nombor SSM yang pengguna taip sendiri dibenarkan sebagai pilihan bertanda tidak disahkan (Faz 2026-12-23); cara jawapan dan perkara lain yang pengguna minta agent ingat dibenarkan dengan syarat sama, dan tidak boleh mematikan sumber atau penafian (Faz 2026-12-24); keperluan, kebolehan, apa yang sudah ada, siapa membantu (tanpa nama), jam seminggu, modal dan catatan jualan sebenar sendiri dibenarkan dengan syarat sama, manakala gaji, hutang, umur dan kesihatan tidak ditanya (Faz 2026-12-27); belajar tanpa identiti daripada harga, kos, sewa, yuran lesen, jenis barang dan cara menjual dibenarkan dengan persetujuan berasingan, tempat setakat daerah, sekurang-kurangnya 5 pengguna berbeza, kajian dalaman sahaja, dan suis mati sehingga peguam setuju (Faz 2026-12-27); tetap dilarang IC, telefon, nama penuh, akaun bank atau kad, data peribadi orang lain dan kategori sensitif; data setiap pengguna diasingkan mengikut `user_id`; perbualan tidak melatih model dan tidak dikongsi; penerima luar Malaysia dinyatakan dalam notis privasi; kebocoran dilapor dalam 72 jam | PDPA dipinda 2024: pindahan merentas sempadan, pemberitahuan pelanggaran | Ujian: metrik tidak simpan emel atau IP, kb-data tiada emel atau IC; selebihnya senarai semak |
| 6 | Penyemak bebas wajib bagi data KB baharu | Dokumen 9 bahagian 5.0c; pengajaran: penyemak menangkap dakwaan salah sebelum masuk KB | Proses (skill `kb-muat-kb`) |
| 7 | Jangan padam fail atau data tanpa tanya Faz; jangan sentuh fail legasi dalam Project | Keputusan Faz 2026-10-03 | `CLAUDE.md` |
| 8 | Jika permintaan bercanggah dengan peraturan ini, berhenti dan beritahu Faz dahulu | Peguam diperlukan sebelum pelancaran awam | `CLAUDE.md` |
| 9 | Tiada typo dalam teks yang pengguna nampak, prompt, KB dan dokumen; label status, nama industri, nama medan dan angka datang daripada kod, bukan ditaip model | Typo merosakkan kepercayaan pengguna; keputusan Faz 2026-10-23 | `CLAUDE.md`; ujian ejaan automatik dengan glosari dan hook pra-commit (belum dibina) |

**Senarai semak sebelum pelancaran awam (belum siap; digabung dengan dokumen 1 bahagian 2.4):** notis privasi yang menyebut Anthropic, Railway dan Voyage AI; Penilaian Kesan Pindahan dan klausa pemproses; pelan kebocoran 72 jam; atribusi DOSM (kedua-dua pernyataan); Terma Penggunaan dan Dasar Privasi disemak peguam; kod jemputan dan senarai tunggu (soalan peguam 15).

**Peringatan berkala (disediakan sebagai tugas berjadual bulanan; semakan pertama 2026-11-01, hasilnya dalam bahagian "Kemas kini semakan bulanan 2026-11-01"):** semak setiap bulan enam perkara yang berubah: Rang Undang-undang AI, pelabelan kandungan AI, perundingan hak cipta TDM, skop chatbot AI di bawah Akta 866, peraturan e-dagang untuk satu penjual dan Warta pindaan PDPA.

## Semakan peraturan Malaysia (penyelidikan 2026-10-04)
*Nota penyelidikan, bukan nasihat undang-undang. Dibuat atas permintaan Faz: semak laman kerajaan tentang peraturan AI, digital dan pengikisan data supaya produk sah dan tidak melanggar undang-undang.*

**Kaedah dan had.** Dua penyelidik (satu bagi PDPA, pengikisan dan hak cipta; satu bagi AI, keselamatan siber, e-dagang dan nasihat terkawal) dan satu penyemak bebas yang tidak melihat proses penyelidikan dan membuka semula sumber (dokumen 9 bahagian 5.0c). Proksi persekitaran kerja menyekat kebanyakan laman kerajaan (ralat 403). Halaman yang dapat dibuka datang daripada hasil carian dan dipulangkan sebagai ringkasan, bukan teks penuh. Jadi sebahagian fakta disahkan melalui firma guaman, dan ditanda di bawah. Teks Akta dalam Warta perlu disemak peguam.

### Kesimpulan ringkas
1. **Tiada undang-undang AI yang mengikat setakat 2026-10-04.** Garis Panduan Kebangsaan Tadbir Urus dan Etika AI (AIGE, 20 September 2024) bersifat sukarela, dengan tujuh prinsip termasuk ketelusan, akauntabiliti dan pengawasan manusia. Rang Undang-undang Tadbir Urus AI belum dibentang: kertas perundingan NAIO 10 Julai 2026; pada 10 September 2026 Menteri Digital berkata draf siap dan akan dibentang "suku ini atau, jika tidak, suku pertama tahun depan". Itu kenyataan menteri, bukan jaminan, dan tiada berita lebih baharu ditemui pada 2026-10-04 (dikemas kini 2026-11-01, lihat bahagian "Kemas kini semakan bulanan 2026-11-01").
2. **Tiada statut, kes atau kenyataan rasmi Malaysia yang khusus tentang pengikisan web** (satu sumber firma guaman, Asia IP, 20 Februari 2026). Ini bukan kebenaran untuk mengikis. Risiko datang daripada empat arah: Akta Jenayah Komputer 1997 (akses tanpa kebenaran), terma laman (kontrak), hak cipta dan PDPA bila data peribadi terlibat. Keputusan kita kekal: tiada pengikisan.
3. **Undang-undang yang paling mengikat sekarang ialah PDPA 2010 sebagaimana dipinda 2024.** Alamat emel ialah data peribadi (laman FAQ rasmi JPDP), dan teks sembang yang memuatkan nama atau butiran pengenalan berkemungkinan sama. Roum berdaftar di KL dan menjalankan perkhidmatan komersial, jadi berkemungkinan besar terikat (menunggu peguam).
4. **Kos permulaan perniagaan tidak nampak berada dalam bidang lesen Suruhanjaya Sekuriti**, kerana ujian SC (SC-GN/1-2020) tentang nasihat sekuriti atau derivatif. Ini inferens daripada skop dokumen itu, bukan kenyataan SC. Risiko timbul jika produk mula mencadangkan sekuriti atau produk pasaran modal.

### Jadual peraturan
| Peraturan | Status dan tarikh | Kesan kepada Marketing Tools |
|---|---|---|
| PDPA 2010 dan Akta A1727 (Pindaan 2024) | Perkenan 9 Okt 2024, warta 17 Okt 2024; berkuat kuasa berperingkat 1 Jan, 1 Apr dan 1 Jun 2025 (peringkat daripada firma guaman, sahkan pada Warta) | Terpakai kepada emel dan perbualan pengguna; penalti tertinggi selepas pindaan RM1 juta atau 3 tahun (satu sumber, sahkan teks Akta) |
| Pindahan data merentas sempadan (s.129, Garis Panduan 3/2025 bertarikh 29 Apr 2025) | Berkuat kuasa 1 Apr 2025; tiada senarai putih negara; destinasi mesti ada undang-undang "substantially similar" atau perlindungan memadai, atau jalan s.129(3) | Claude API (Anthropic), Railway dan Voyage AI memproses teks di luar Malaysia: perlu Penilaian Kesan Pindahan (sah tidak lebih tiga tahun), klausa kontrak dengan pemproses dan notis kepada pengguna |
| Pemberitahuan pelanggaran data | 1 Jun 2025: beritahu Pesuruhjaya secepat boleh dan dalam 72 jam (dikira daripada pelanggaran atau tarikh pengawal dimaklumkan, mana lebih awal); lebih 1,000 subjek ialah satu contoh kemudaratan signifikan; subjek data dimaklumkan tidak lewat 7 hari selepas Pesuruhjaya bila kemudaratan signifikan berkemungkinan | Pelan tindak balas dalam dokumen 8 perlu sepadan dengan 72 jam; bacaan "bila subjek mesti dimaklumkan" perlu peguam |
| Pegawai Perlindungan Data (DPO) | 1 Jun 2025: wajib jika lebih 20,000 subjek data peribadi, lebih 10,000 subjek data sensitif, atau pemantauan "berkala dan sistematik"; daftar kepada Pesuruhjaya dalam 21 hari (satu sumber) | Pengguna beta jauh di bawah ambang kiraan; soalan sama ada pengecam harian yang dikira dalam dashboard termasuk "pemantauan berkala dan sistematik" |
| Akta Jenayah Komputer 1997, s.3 dan s.4 | Berkuat kuasa. s.3 akses tanpa kebenaran: sehingga RM50,000 atau 5 tahun; s.4 dengan niat menipu atau mencederakan: sehingga RM150,000 atau 10 tahun (daripada salinan asing, lom.agc.gov.my disekat) | Sebab tambahan kekal tiada pengikisan dan tiada memintas log masuk atau sekatan teknikal |
| Akta Hak Cipta 1987 | Tiada pengecualian perlombongan teks dan data (TDM) setakat ini. Fair dealing s.13(2) untuk penyelidikan, kajian peribadi, kritikan, ulasan dan pelaporan berita, dengan faktor komersial dan kesan pasaran. s.7(2A): idea, kaedah dan konsep matematik tidak dilindungi. MyIPO mengeluarkan kertas perundingan 3 Julai 2026 (tarikh dibetulkan 2026-11-01 daripada "3 Jun"; dua sumber firma guaman, belum disahkan pada portal rasmi) yang menyoal pilihan pengecualian TDM; ditutup 14 Ogos 2026 dan belum ada rang undang-undang pindaan. Timbalan Menteri KPDN 4 Ogos 2026: kebenaran pemilik diperlukan untuk latihan AI dengan karya berhak cipta | Kekal ringkas dalam kata sendiri dengan angka dan pautan sumber. Marketing Tools tidak melatih model (dokumen 7). Sama ada ringkasan AI komersial layak fair dealing tidak disahkan dan tiada kes Malaysia |
| Data terbuka data.gov.my dan DOSM | Halaman set data: CC BY 4.0, guna komersial dibenarkan dengan atribusi. Halaman terma DOSM: Malaysian Government Open Data Terms of Use 1.0, atribusi "Data source: Department of Statistics Malaysia". Dua rejim wujud serentak | Letak kedua-dua pernyataan atribusi dan jangan dakwa DOSM menyokong analisis kita. Semak lesen setiap set data |
| AIGE dan NAIO | AIGE sukarela (20 Sep 2024). NAIO dilancarkan 12 Dis 2024 dan dilembagakan rasmi 28 Jul 2026 | Selaras dengan prinsip kita (nyata sumber dan status, kenyataan ketidakpastian, pengawasan manusia pada KB). Pelabelan kandungan AI tidak diwajibkan; MCMC pernah meneroka pelabelan wajib melalui perundangan subsidiari ONSA (Ogos 2025, status akhir tidak disahkan) |
| Akta Keselamatan Siber 2024 (Akta 854) | Berkuat kuasa 26 Ogos 2024. Kewajipan pelaporan insiden dan audit tertumpu kepada entiti infrastruktur maklumat kritikal negara (NCII) di 11 sektor, dan pelesenan hanya untuk penyedia perkhidmatan keselamatan siber tertentu | SaaS kecil biasanya tidak tertakluk; kemungkinan ditetapkan NCII tidak disahkan |
| Akta Keselamatan Dalam Talian 2025 (Akta 866) | Berkuat kuasa 1 Jan 2026. Keperluan lesen kelas ASP(C) bagi pemesejan dan media sosial 8 juta pengguna atau lebih bermula 1 Jan 2025; pendaftaran automatik bermula 1 Jan 2026 | Ambang 8 juta tidak relevan. Sama ada chatbot AI dalam skop tidak disahkan oleh mana-mana sumber dibuka |
| Akta Perlindungan Pengguna 1999 (Akta 599) | Terpakai kepada urus niaga perdagangan elektronik (s.2(1)); s.9, s.10 dan s.18 melarang kelakuan dan representasi mengelirukan | Dakwaan ketepatan hendaklah tidak mengelirukan. Label Bersumber, Anggaran dan Lapuk sejajar dengan prinsip ini (tiada kenyataan MCMC atau KPDN khusus tentang label) |
| Peraturan Perlindungan Pengguna (Urus Niaga Perdagangan Elektronik) 2024, P.U.(A) 449/2024 | Berkuat kuasa 25 Dis 2024; memansuhkan peraturan 2012. KPDN menyasarkan platform pelbagai penjual, dan satu firma guaman menyatakan laman satu penjual di luar skop | Mungkin tidak terpakai terus kepada langganan Roum, perlu disahkan |
| Cukai Perkhidmatan (SST) | Ambang pendaftaran RM500,000 hasil bercukai dalam 12 bulan; kadar 8% sejak 1 Mac 2024 bagi kebanyakan perkhidmatan. Panduan Kastam dan Wolters Kluwer (30 Jul 2026) menganggap langganan awan atau perisian tempatan sebagai perkhidmatan IT bercukai | Kemungkinan besar bercukai bila hasil melepasi ambang pada Fasa 2 berbayar; klasifikasi produk AI perlu disahkan Kastam atau perunding cukai. Kadar perkhidmatan digital pembekal asing juga 8% (bukan 6%) |
| Suruhanjaya Sekuriti (SC-GN/1-2020), BNM, ejen cukai | Ujian nasihat pelaburan: komunikasi berkemungkinan mendorong tindakan terhadap sekuriti atau derivatif. Kertas AI BNM (5 Ogos 2025) tidak mengikat. Tiada kenyataan rasmi khusus tentang AI memberi nasihat kewangan | Kekal maklumat penyelidikan, tiada nasihat sekuriti, cukai atau pelaburan, dan disclaimer sahaja tidak cukup jika aktiviti pada hakikatnya nasihat |
| Akta Perkongsian Data 2025 (Akta 864) | Berkuat kuasa 28 Apr 2025; hanya agensi sektor awam | Bukan undang-undang data ekonomi digital umum; syarikat swasta di luar skop |

### Kemas kini semakan bulanan 2026-11-01
*Semakan bulanan pertama, dijalankan secara automatik dan belum disemak penyemak bebas. Nota penyelidikan, bukan nasihat undang-undang. Laman kerajaan (jpdp, mcmc, myipo, kpdn, lom.agc) tidak dapat dibuka terus; semua dapatan datang daripada berita dan firma guaman, jadi tiada satu pun berstatus Bersumber daripada sumber Rasmi. Tiga daripada enam perkara berubah.*

| Perkara | Hasil semakan | Kesan dan tindakan |
|---|---|---|
| 1. RUU Tadbir Urus AI | Berubah (kecil). 29 Okt 2026: Menteri Digital berkata draf "siap" dan akan ke Kabinet tidak lama lagi, dibentang awal 2027 (Bernama); kementerian masih memuktamadkan hala tuju dasar dan menerima 317 penyerahan daripada 218 entiti (The Sun). Hanya Bernama menyebut Kabinet. Belum diluluskan Kabinet, belum dibentang | Belum mengikat. Pantau keputusan Kabinet dan tarikh pembentangan |
| 2. Pelabelan kandungan AI | Tiada perubahan disahkan. Kenyataan terbaru ditemui ialah 9 Sep 2025 (platform mungkin diwajibkan melabel); kenyataan Dewan Rakyat 2 Jul 2026 tentang 10 instrumen subsidiari Akta 866 tidak menyebut pelabelan. TIDAK DISAHKAN | Kekal: tidak diwajibkan, status akhir tidak disahkan |
| 3. TDM, Akta Hak Cipta 1987 | Berubah. Perundingan MyIPO dibuka 3 Jul 2026 dan ditutup 14 Ogos 2026; catatan 6 Okt 2026 melaporkan MyIPO mengkaji peruntukan perlombongan data termasuk opt-out untuk pemilik hak cipta; setakat 22 Okt 2026 tiada rang undang-undang atau jadual (dua firma guaman) | Tiada pengecualian TDM lagi; kekal ringkasan dalam kata sendiri. Pantau sama ada opt-out atau persetujuan dipilih |
| 4. Chatbot AI dan Akta 866 atau lesen CMA | Tiada perubahan disahkan. MCMC masih "mengkaji" pelesenan aplikasi AI (kenyataan 9 Sep 2025, tidak menyebut chatbot); dua instrumen baharu berkuat kuasa 1 Jul 2026 (Peraturan Kompaun dan Peraturan Pelan Keselamatan Dalam Talian) tidak jelas melibatkan chatbot. TIDAK DISAHKAN | Soalan peguam 23 kekal |
| 5. E-dagang Perlindungan Pengguna 2024 | Tiada perubahan. Satu sumber (DNH) menyatakan laman satu penjual umumnya di luar skop dan langganan digital tidak dibincangkan; penangguhan pendedahan Bahasa Malaysia (Jun 2025) tidak diketahui masih berkuat kuasa atau tidak. TIDAK DISAHKAN (satu sumber) | Soalan peguam 22 kekal |
| 6. PDPA, JPDP dan pengikisan web | Berubah. JPDP mengeluarkan tiga garis panduan: Penilaian Kesan Perlindungan Data (DPIA), Perlindungan Data melalui Reka Bentuk dan Keputusan Automatik dan Pemprofilan (ADMP). Tarikh 30 Apr 2026 (Rajah & Tann); Baker McKenzie (8 Mei 2026) mengesahkan pengeluaran. ADMP menyebut AI generatif secara khusus. Tarikh kuat kuasa tidak dinyatakan; rumusan sumber berasaskan kertas perundingan 2025 dan teks akhir mungkin berbeza. Tiada teks Warta pindaan PDPA ditemui. Satu halaman firma guaman (27 Jul 2026) menyebut "senarai putih" baharu bagi pindahan merentas sempadan, tanpa tarikh atau rujukan, dan bercanggah dengan baseline; TIDAK DISAHKAN. Tiada kenyataan baharu tentang pengikisan web | Garis panduan DPIA dan ADMP perlu dibaca daripada teks asal di pdp.gov.my sebelum pelancaran awam kerana teks soalan dihantar kepada Claude; soalan peguam 27. Jangan guna dakwaan "senarai putih" sehingga disahkan |

### Tindakan cadangan (belum disahkan Faz atau peguam)
1. Notis privasi menyatakan teks dihantar ke penyedia di luar Malaysia (Anthropic, Railway, Voyage AI), dan sediakan Penilaian Kesan Pindahan serta klausa kontrak dengan pemproses sebelum pelancaran awam.
2. Padankan pelan kebocoran data (dokumen 8) dengan tempoh 72 jam dan tentukan siapa yang memaklumkan (cadangan pemegang dalam dokumen 12 Lampiran A.4, belum disahkan peguam).
3. Letak atribusi DOSM dengan kedua-dua pernyataan (CC BY 4.0 dan Open Data Terms 1.0).
4. Pantau ambang DPO dan soalan pengecam harian dalam dashboard (dokumen 8, dokumen 4 soalan 14).
5. Tetapkan peringatan untuk SST apabila hasil bercukai menghampiri RM500,000 (Fasa 2).
6. Kekalkan: tiada pengikisan, tiada latihan model dengan perbualan, ringkasan dalam kata sendiri dengan pautan, dan tiada cadangan sekuriti atau produk pasaran modal.
7. Pantau enam perkara: Rang Undang-undang AI, pelabelan kandungan AI, perundingan hak cipta TDM, skop chatbot AI di bawah Akta 866, peraturan e-dagang untuk satu penjual, dan penerbitan Warta pindaan PDPA yang sebenar.

### Soalan tambahan untuk peguam (menyambung senarai di atas)
17. Adakah teks soalan pengguna yang mungkin memuatkan nama atau butiran dikira data peribadi dalam urus niaga komersial, dan adakah Anthropic ialah pemproses data atau pengawal data bersama? Juga: adakah nombor pendaftaran perniagaan milik individu (sole proprietor) yang pengguna taip sendiri dikira data peribadi, dan apa notis dan persetujuan yang perlu bagi profil bisnes dan nota agent (Faz 2026-12-23)?
18. Bentuk Penilaian Kesan Pindahan yang munasabah untuk syarikat kecil, dan adakah klausa standard pemproses Anthropic, Railway dan Voyage AI memadai.
19. Pemberitahuan pelanggaran: bila subjek data mesti dimaklumkan jika pelanggaran lebih 1,000 tanpa kemudaratan lain, dan sahkan penalti.
20. DPO: adakah pengecam harian HMAC dalam dashboard ialah "pemantauan berkala dan sistematik", dan adakah syarikat kecil dikecualikan di bawah ambang.
21. Klasifikasi SST bagi langganan produk AI tempatan, dan bila mendaftar.
22. Adakah Peraturan 2024 urus niaga perdagangan elektronik terpakai kepada satu penjual langganan digital.
23. Adakah chatbot AI ialah perkhidmatan dalam skop Akta 866 atau lesen CMA, dan adakah pelabelan kandungan AI akan diwajibkan.
24. Adakah ringkasan AI komersial bagi artikel dan blog layak fair dealing, dan apa kesan kenyataan Timbalan Menteri 4 Ogos 2026 kepada KB.
25. Bentuk atribusi yang betul bagi data DOSM bila dua rejim (CC BY 4.0 dan Open Data Terms 1.0) wujud.
26. Sahkan tarikh Warta sebenar bagi tiga peringkat kuat kuasa pindaan PDPA dan peruntukan yang termasuk dalam setiap satu.

27. Tiga garis panduan JPDP 30 Apr 2026 (DPIA, Perlindungan Data melalui Reka Bentuk, ADMP): adakah Roum perlu buat DPIA, adakah pengesyoran AI dalam jawapan dikira keputusan automatik atau pemprofilan, dan bila garis panduan berkuat kuasa.
28. Adakah wujud senarai negara pindahan data yang diluluskan (dakwaan "senarai putih" satu firma guaman, bercanggah dengan Garis Panduan 3/2025), dan adakah ia meliputi destinasi Anthropic, Railway dan Voyage AI.
29. Koordinat GPS yang dihantar sementara ke pelayan untuk dipadankan dengan daerah tanpa disimpan: adakah ia pemprosesan data peribadi di bawah PDPA; adakah draf teks persetujuan lokasi (bahagian "Draf teks persetujuan lokasi") memadai dan perlukah menyebut Cloudflare serta penyedia hos sebagai penerima dalam perjalanan; dan adakah daerah yang diingat dalam akaun pengguna berdaftar (`last_district`) perlu persetujuan berasingan.
30. Carian web rasmi Claude (Anthropic mencari dan memulangkan petikan pendek dengan pautan; kod kita tidak membuka laman itu): bolehkah hasil daripada Lemon8, foodpanda, media sosial atau platform jualan dipakai dalam produk komersial; adakah ia dikira pengambilan data automatik di bawah terma laman itu, dan adakah PDPA terpakai kepada hantaran awam yang memuatkan nama atau pendapat orang. Semua laman ini disekat sehingga soalan ini dijawab (Faz 2026-12-27).

### Tidak ditemui atau tidak disahkan
Undang-undang anti-spam khusus, kenyataan rasmi MCMC, MyIPO atau JPDP tentang pengikisan web, kenyataan rasmi tentang chatbot AI di bawah Akta 866, Kod Kandungan dan Akta Syarikat (tidak disemak semula), teks penuh Warta pindaan PDPA, dan dua panduan PDP rasmi tentang DPO dan pelanggaran data (PDF tidak dapat dibuka, disahkan melalui firma guaman: DLA Piper, CMS, Baker McKenzie dan Securiti).

### Sumber utama
- PDP Amendment Act A1727: https://www.pdp.gov.my/ppdpv1/wp-content/uploads/2024/11/Act-A1727.pdf
- Garis Panduan Pindahan Merentas Sempadan 3/2025 (JPDP): https://www.pdp.gov.my/ppdpv1/wp-content/uploads/2025/08/GP_CBPDT_EN-1.pdf
- DFDL, pelaksanaan pindaan PDPA 2024: https://www.dfdl.com/insights/legal-and-tax-updates/malaysia-implementation-of-the-personal-data-protection-amendment-act-2024/
- CMS, pemberitahuan pelanggaran data: https://cms.law/en/sgp/legal-updates/new-guidelines-on-mandatory-breach-notifications-under-malaysia-s-personal-data-protection-act-2010
- DLA Piper, pelanggaran dan DPO: https://privacymatters.dlapiper.com/2025/03/malaysia-guidelines-issued-on-data-breach-notification-and-data-protection-officer-appointment/
- Asia IP, pengikisan web: https://www.asiaiplaw.com/sector/it-telecoms/the-legal-landscape-of-web-scraping
- OpenDOSM (CC BY 4.0): https://open.dosm.gov.my/data-catalogue/population_malaysia
- Terma guna DOSM: https://www.dosm.gov.my/portal-main/article/term-of-use
- Skrine, AIGE: https://www.skrine.com/insights/alerts/september-2024/national-guidelines-on-ai-governance-ethics-launch
- The Star, Akta AI (10 Sep 2026): https://www.thestar.com.my/news/nation/2026/09/10/ai-governance-bill-expected-to-be-tabled-in-parliament-by-q1-2027-at-the-latest-says-gobind
- Baker McKenzie, perundingan RUU AI: https://www.bakermckenzie.com/en/insight/publications/2026/07/malaysia-public-consultation-on-the-ai-governance-bill
- CMS, Akta Keselamatan Siber: https://cms.law/en/sgp/legal-updates/malaysia-s-new-cyber-security-law-takes-effect
- Skrine, Akta 866: https://www.skrine.com/insights/alerts/january-2026-1/subsidiary-legislation-and-frequently-asked-questi
- Akta 599 (KPDN): https://www.kpdn.gov.my/images/2024/awam/akta/ttpm/Akta%20599.pdf
- Peraturan e-dagang 2024 (repositori KPDN): https://repositori.kpdn.gov.my/bitstream/123456789/5299/1/PERATURAN%20URUSNIAGA%20PERDAGANGAN%20DALAM%20ELEKTRONIK%202024.pdf
- Kastam, pendaftaran SST: https://mysst.customs.gov.my/registering-business/
- Wolters Kluwer, SST perkhidmatan IT: https://www.wolterskluwer.com/en-my/expert-insights/service-tax-on-it-services-in-malaysia
- SC, SC-GN/1-2020: https://www.sc.com.my/api/documentms/download.ashx?id=3224e0c0-d45a-4acb-97b7-a27e0e68335a
- Malay Mail, kenyataan Timbalan Menteri KPDN (4 Ogos 2026): https://www.malaymail.com/amp/news/malaysia/2026/08/04/ai-training-using-copyrighted-works-requires-owners-approval-says-deputy-minister/230186
- ACT, maklum balas perundingan hak cipta (13 Ogos 2026): https://actonline.org/wp-content/uploads/ACT-Comments-re-Malaysia-Copyright-Act-Consultation-13-Aug-2026.pdf
- Bernama, RUU AI (29 Okt 2026): https://www.bernama.com/en/general/news.php?id=2627235
- The Sun, RUU AI (29 Okt 2026): https://thesun.my/news/ai-governance-bill-to-be-tabled-early-next-year/
- Edwin Lee & Partners, perundingan hak cipta dan AI: https://lpplaw.my/copyright-ai-malaysia/
- Tay & Partners, cadangan pindaan Akta Hak Cipta (20 Ogos 2026): https://taypartners.com.my/proposed-reforms-to-malaysias-copyright-act-1987-rebalancing-protection-innovation-and-creative-value/
- Rajah & Tann, garis panduan DPIA, reka bentuk dan ADMP (30 Apr 2026): https://www.rajahtannasia.com/viewpoints/news-alert-issuance-of-new-guidelines-on-data-protection-impact-assessment-data-protection-by-design-and-automated-decision-making-and-profiling/
- Baker McKenzie, garis panduan PDP baharu (8 Mei 2026): https://www.bakermckenzie.com/en/insight/publications/2026/05/malaysia-new-personal-data-protection-guidelines
- KLSE Screener, instrumen subsidiari Akta 866 (2 Jul 2026): https://www.klsescreener.com/v2/news/view/1747663/fahmi-mcmc-finalising-regulatory-framework-subsidiary-instruments-of-online-safety-act
- DNH, e-dagang: https://dnh.com.my/legal-updates-on-e-commerce-in-malaysia/
- VLO Law Firm, kemas kini PDP Q3 2026 (dakwaan senarai putih tidak disahkan): https://vlolawfirm.com/legal-updates/malaysia-2026-q3-data-protection
