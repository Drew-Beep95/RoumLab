# Nota Mula Topik Binaan Berperingkat

Tarikh: 2026-10-22, dikemas kini 2026-10-25 (selepas kamus bahasa dan sambungan pengiraan ke saluran soalan dibina dan digabung). Ditulis atas permintaan Faz supaya chat baharu tahu kedudukan. Keputusan ada dalam log dokumen 1 (entri 2026-10-24 dan 2026-10-25) dan status semasa dalam "Papan status"; butir keputusan, senarai binaan dan baki kamus ada di sini.

## Topik
Membina Peringkat A dalam Claude Code tanpa akaun luar dan tanpa kunci API. Langkah 4 dan 5, lapisan agent jabatan (CTO serta Marketing dan Research) dan pustaka pengiraan dan format (termasuk penyata berpaut dan ramalan) sudah digabung ke `main`, begitu juga kamus bahasa dan pengecam nombor (digabung 2026-10-25; 744 ujian app dan 49 ujian kb-loader lulus), semuanya dengan model palsu dan belum ditanda siap. Pustaka pengiraan juga sudah disambung ke saluran soalan (sembilan topik mudah, kemudian penyata berpaut, aliran tunai, kunci kira-kira dan ramalan) dan format asas penyata ditambah; semuanya digabung 2026-10-25 (875 ujian app dan 49 ujian kb-loader lulus). Topik seterusnya menunggu Faz memilih satu daripada: format tahap 2, atau titik semak tunggal dengan jeda dalam portal dan cache jawapan soalan lazim.

## Keputusan Faz 2026-10-24
Kamus bahasa:
- Skop Melayu dan Inggeris sahaja buat masa ini.
- Kamus produk dahulu. Kamus am Melayu dan Inggeris tidak dibina sekarang; sumber dan lesennya dinilai selepas topik ini.
- Pengecam nombor am dan "kad identiti nombor" dibina bersama kamus. Kad ada lima medan: nilai (selepas skala), jenis (wang, bilangan, peratus, tahun, tarikh, tempoh), tentang apa (sepadan nama medan sedia ada seperti `unit_price`), dari mana (rekod KB, dimasukkan pengguna, dikira kod, tidak diketahui) dan status (label sedia ada). Dipakai oleh pintu angka, ekstraksi unjuran dan lapisan bukti. Kod tidak meneka: jika peranan nombor tidak jelas, nombor ditanda "asal tidak diketahui" dan tidak dipaparkan sebagai fakta, atau pengguna ditanya semula. Pengecam am menggantikan cara menambah corak satu persatu. Nombor dieja (contoh "empat ratus", "four hundred") diterima melalui kamus. Pemahaman lebih dalam, terutama rojak, kekal kerja model di Peringkat B.

Keputusan tertunggak yang dijawab:
- Penyemak: hanya untuk kod dan perubahan prompt; pembaikan dokumen kecil cukup dengan ujian lulus dan baca diff penuh.
- Penapis nasihat `safety.check_advice`: kekalkan skop dan tambah senarai pengecualian untuk istilah sah (contoh "pemegang saham").
- Pintu angka: tutup corak kewangan yang jelas (`$`, `S$`, "5 k", "1.5m", angka dieja dengan skala); bilangan tanpa skala seperti "40 pesaing" dibiarkan sehingga diukur di Peringkat B.
- Ambang perbandingan dua industri kekal 3 daripada 7 sebagai nilai permulaan, dilaras selepas ukuran sebenar.
- Semakan dakwaan Haiku gagal pada laporan penuh: laporan tetap dipaparkan dengan nota "semakan tidak siap".
- Format: had 12 tempoh ramalan dan input pilihan lalai sifar dengan nota disahkan.
- Penapis frasa terlarang dalam agent jabatan dikekalkan; ayat yang ditolak ditulis semula (penafian tidak diluaskan).

## Senarai binaan disahkan (fasa 2, satu sesi repo, cabang `agent/kamus`)
Status 2026-10-25: item 1 hingga 8 dibina oleh Pembina dan disemak Penyemak, ditambah ujian pengunci senarai pengecualian nasihat dan frasa basi atas arahan Faz, lalu digabung ke `main`. Kod dalam `app/kamus/` (kamus, pembaca, pengimbas nombor dengan kad lima medan, semakan dokumen). Pembina menambah dua pengecualian selain "pemegang saham": "modal saham" dan "pulangan atas pelaburan". Pintu angka kini menangkap "5 k", "1.5m", `$`, `S$`, `US$` dan angka dieja berskala.
1. Satu fail kamus produk dalam folder sendiri, satu modul kecil yang membacanya dan ujian sendiri.
2. Setiap entri: kata, bahasa (Melayu, Inggeris, rojak), jenis perkataan, ejaan sah, varian dibenarkan, makna ringkas dalam kata sendiri dan sumber (kita tulis sendiri).
3. Isi awal hanya istilah projek (label status, nama industri, nama medan, istilah bisnes) dalam Melayu dan Inggeris, termasuk perkataan nombor dan skala untuk pengecam nombor.
4. Guna (a), semakan dokumen, ialah ujian pertama: kod membaiki yang mekanikal (sengkang em atau en, frasa basi) dan hanya menanda ejaan untuk disemak. Guna semula penapis sengkang dalam `style.py`, jangan tulis semula. Ini juga asas ujian ejaan peraturan 9 yang ditangguh.
5. Guna (b): alias dalam `CATEGORY_ALIASES` (`app/kbdata.py`) dipindah ke kamus tanpa dua salinan; Data Agent dan Orchestrator ambil daripada kamus yang sama.
6. Pengecam nombor am dan kad identiti nombor (lihat atas) menggantikan corak berasingan dalam pintu angka, ekstraksi unjuran dan lapisan bukti; kekalkan keputusan skop corak di atas.
7. Senarai pengecualian untuk `safety.check_advice` (istilah sah seperti "pemegang saham").
8. Penyemak bebas menyemak kod sebelum gabung. Tiada model, tiada Autofix, tiada plugin atau sambungan. Senarai kata nasihat dan frasa terlarang kekal peraturan kandungan, bukan kamus.

## Baki kamus bahasa (2026-10-25)
- "5k" atau "5m" melekat tanpa awalan wang tidak ditangkap pintu (corak lama pun tidak); "1.5m" boleh juga bermaksud meter. Jurang "untung 50k sebulan" kekal sehingga diukur di Peringkat B.
- Semakan ejaan hanya untuk perkataan dalam kamus dan perlukan korpus supaya tidak banyak tanda palsu, jadi peraturan 9 belum diautomasikan sepenuhnya. Pada dokumen repo ada 6 tanda untuk disemak (perkataan sah seperti "pelabuhan").
- Teks makna dalam kamus dan ejaan Melayu perlu semakan mata Faz (tiada ujian automatik).
- Kamus am Melayu dan Inggeris belum dibina; sumber dan lesen dinilai kemudian.
- Hasil `extract_inputs` ada kunci baharu `kad`, dan figure unjuran ada kunci baharu `tentang`.

## Baki sambungan pengiraan ke saluran soalan (2026-10-25)
- Soalan dianggap pengiraan hanya jika ada kata kunci topik dan niat mengira (kata kerja seperti "kirakan", atau nombor wang, peratus atau bilangan). Soalan data yang ada satu nombor, contohnya "Adakah margin kasar 40% tinggi untuk kafe?", masih boleh jadi soalan pengiraan; kesannya satu soalan tanya balik dan satu mesej kuota, tiada angka salah. Dilaras selepas ukuran sebenar di Peringkat B.
- Kod hanya menyemak petikan input ada perkataan label; padanan petikan ke medan bergantung pada Haiku. Nombor tanpa label (contoh "10000 6000") sentiasa ditanya semula.
- Medan topik selain medan unjuran tidak boleh ditanda `tentang` pada kad kerana `test_kamus.py` mengunci senarai nama medan sama dengan `projection.KNOWN_FIELDS`.
- Mesej gagal ada titik dua berlapis kerana `render_failure` sedia ada tidak diubah.
- Senarai sembilan topik dan topik ditangguh ada di banyak komen kod selain dokumen 7 (Rendah; kemaskan bila ada kerja lain pada fail itu).
- Tajuk bahagian hasil kira dalam laporan penuh laluan B memakai `style.PROJECTION_SECTION`; belum disahkan sesuai (Rendah).

## Baki format asas penyata (2026-10-25)
- Status Anggaran sehingga akauntan sahkan jadual semakan 14 format; sumber kajian ialah contoh penyata MPERS Forvis Mazars 2016 dan AccountingTools, bukan teks piawaian MASB.
- Jadual ramalan belum memaparkan jumlah kumpulan semasa dan bukan semasa.
- Bahagian semasa akhir lalai sifar menolak semua pinjaman ke bukan semasa jika pengguna tidak mengisinya, jadi nota "diandaikan sifar" mesti kekal dipaparkan.
- Baris `check` dalam `render_chat.py` masih guna awalan "- " yang dibuang `strip_dashes`; tukar bersama binaan penyata berpaut ke saluran soalan.
- Istilah "Untung bersih" kini ada pada dua kunci calc (`net_profit` dan `profit_after_tax`); semak sebelum menambah glosari.

## Baki sambungan penyata berpaut (2026-10-25)
- Kata kerja mengira yang jelas ("kirakan", "tolong kira") belum mengatasi penanda penerangan ("cara", "maksud"): "Kirakan aliran tunai saya, cara bulan lepas" jatuh ke laluan data. Penyemak cadangkan kata kerja jelas mengatasi (Faz pilih gabung dahulu).
- "Kira-kira" yang tidak terus diikuti nombor atau RM masih dikira kata kerja; penanda penerangan belum ada "jelaskan", "bagaimanakah" dan "definisi".
- Ujian `sahkan` belum menguji bahagian `penanda_penerangan` atau `kata_kerja_kira_berpaut` yang hilang atau rosak.
- Peraturan niat kuat ditulis di docstring modul `kira.py`, docstring fungsi dan dokumen 7; kemaskan ke satu tempat.
- Ujian laluan B untuk ramalan 12 tempoh belum ada, perbualan antara mesej tiada ingatan (kata kunci topik mesti diulang), dan `MAX_TOKENS_EXTRACT` per topik (50 + 45 x medan) ialah andaian belum diukur.
- "Aliran tunai pelaburan" ditolak kerana kata "pelaburan" (peraturan 4); positif palsu bagi istilah akaun, dikekalkan.
- Had dua soalan penjelasan belum dikuatkuasakan pada unjuran; PostgreSQL perlu migrasi lajur `clarify_count` yang sama.
- Jadual semakan 14 format menunggu pengesahan akauntan (status Anggaran).

## Langkah pertama sesi repo
1. Lampirkan repo, baca `CLAUDE.md`.
2. Sahkan bertindih sebelum Pembina mula: `CATEGORY_ALIASES`, penapis sengkang `style.py`, pintu angka (`gate.py`, `evidence.py`, `NUMBER_RE`), ekstraksi unjuran (`projection.py`, `analysis_b.py`). Laporkan ringkas; jika struktur sebenar bercanggah dengan senarai, berhenti dan tanya Faz.
3. Bina melalui Pembina pada `agent/kamus`, semak melalui Penyemak (kod dan perubahan prompt), kemudian tanya Faz: gabung ke `main` atau ubah dahulu. Pada penghujung topik, kemas kini log dan papan status dokumen 1 dan salin dokumen yang berubah ke Project.

## Pelan (satu soalan setiap kali)
1. Kamus bahasa dan pengecam nombor: SIAP, digabung ke `main` 2026-10-25.
2. Sambung pustaka pengiraan ke saluran soalan (sembilan topik mudah): SIAP, digabung ke `main` 2026-10-25.
3. Sambung penyata berpaut, aliran tunai, kunci kira-kira dan ramalan ke saluran soalan: SIAP, digabung ke `main` 2026-10-25.
3a. Pilihan seterusnya (Faz pilih satu): format tahap 2, atau titik semak tunggal dengan jeda dalam portal (kod sahaja; ambang jeda belum ditetapkan) dan cache jawapan soalan lazim (cadangan; belum diputuskan sama ada jawapan cache dikira satu mesej kuota).
4. Bina pada cabang `agent/<topik>` melalui Pembina, semak melalui Penyemak, gabung ke `main` hanya selepas Faz setuju.

## Risiko yang diketahui
- Token Pro terhad: pecahkan kerja per langkah, satu sesi satu topik.
- PostgreSQL dengan pgvector belum disahkan boleh dijalankan dalam persekitaran sesi; SQLite kekal untuk demo.
- Kualiti gaya menjawab dan pemahaman rojak tidak boleh dibuktikan dengan model palsu; dinilai dengan model sebenar di Peringkat B.
- Ditahan oleh Faz (jangan teruskan): cara jual dan jejak leads; pemantau luar dan saluran amaran; harga Haiku 5.5 belum disahkan.
- Andaian belum diukur: `MAX_TOKENS_REPORT` 5000, `MAX_TOKENS_EXTRACT` 300, `MAX_TOKENS_CLAIMS` 500; silap Rendah dalam butir "Baki selepas semakan langkah 5" dokumen 1 bahagian 2.3. Butir Marketing dan Research (dokumen 12 bahagian 6) menunggu semakan Faz.

## Soalan tertunggak Faz (tanya satu demi satu, bila relevan; format "Satu soalan: mahu (1) ... atau (2) ...? Saya cadangkan pilihan 1.")
f. Selepas sambungan pustaka: mahu (1) format tahap 2 (susut nilai, pulangan atas pelaburan, pusing ganti stok, kos dapat pelanggan, nilai hayat pelanggan, ROAS, bahagian dan saiz pasaran, sensitiviti), atau (2) titik semak tunggal dengan jeda dan cache jawapan soalan lazim? Cadangan 1. (Soalan d dan e dijawab Faz 2026-10-25: sambung pustaka ke saluran soalan, termasuk baki penyata berpaut dan ramalan; siap.)
Ditangguh oleh Faz: kalkulator LBO (tahap 3, tanpa cadangan) dan model penggabungan (sehingga ada ramai klien syarikat besar). Cukai hanya yang berkait SST daripada angka pengguna; tiada format saham.
Soalan a, b dan c lama sudah dijawab; jangan tanya semula.

## Mesej mula untuk chat baharu (Project Marketing Research Tools)
Kamus bahasa dan sambungan pustaka pengiraan ke saluran soalan sudah siap. Mesej mula untuk topik seterusnya ditulis selepas Faz menjawab soalan f.
```
Mula dengan membaca Project, bukan repo: project_read claude/00-mula-di-sini.md, kemudian bahagian "Papan status" dan 10 baris log terakhir dalam claude/14-log-keputusan.md (papan status dalam claude/01-ringkasan-dan-keputusan.md), kemudian claude/nota-mula-binaan-2026-10-22.md (bahagian "Baki kamus bahasa", "Baki sambungan pengiraan ke saluran soalan", "Baki format asas penyata", "Baki sambungan penyata berpaut" dan "Soalan tertunggak Faz" ialah yang terkini).
Topik: tanya Faz soalan f dalam nota (format tahap 2, atau titik semak tunggal dan cache). Jangan guna plugin atau sambungan (token Pro terhad). Jangan panggil Autofix (ditangguh). Jangan tanya semula soalan yang sudah dijawab.
```
