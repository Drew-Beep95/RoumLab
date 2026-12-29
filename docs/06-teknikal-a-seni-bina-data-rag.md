# Marketing Tools 06: Teknikal A, Seni Bina, Data dan RAG

Dokumen ini untuk developer. Ia menerangkan seni bina, sumber data dan skema RAG.

## 1. Ringkasan sistem dan skop Fasa 1
- Marketing Tools: alat penyelidikan pasaran AI dalam Bahasa Melayu untuk SME dan bakal usahawan Malaysia
- Fasa 1 percuma kepada pengguna; carian web rasmi Claude dibenarkan dengan had (Faz 2026-12-25, dokumen 7 bahagian 3.10); skop geografi seluruh Malaysia, negeri dan daerah (keputusan Faz 2026-12-20)
- Pengguna semasa beta: hanya berdaftar emel yang disahkan dengan kod jemputan. Mod awam (tanpa akaun, 3 ruangan sehari, ruangan kekal sehingga 12 tengah malam) ditutup dan dibuka selepas beta; reka bentuknya dikekalkan di bawah. Berdaftar emel (8 ruangan sebulan, perbualan disimpan automatik)
- Model AI: Haiku dan Sonnet sahaja; bajet Claude API USD 100 sebulan
- 11 agent dalam Fasa 1 (dokumen 7)
- Skop Fasa 1: lihat dokumen 2

Aliran ringkas: pengguna menaip soalan, sistem semak kuota dan keselamatan, Memory Agent mengambil konteks pengguna berdaftar, Orchestrator memilih laluan, Data Agent mengambil data, Haiku atau Sonnet menjawab, Validation Agent dan kod menyemak angka dan menambah disclaimer, Recommendation Agent melampirkan cadangan soalan, pengguna menerima jawapan.

---

## 2. Seni bina sistem
- Jabatan Market Research dan Risk diekstrak daripada Super Agent HTML sedia ada; UI digunakan semula
- Backend Claude API yang sama melalui Railway proxy; kunci API hanya di pelayan
- Model: Haiku untuk sembang, perancangan asas dan klasifikasi; Sonnet untuk laporan, analisis berat dan susunan data carta; Opus hanya untuk pengguna syarikat (Fasa 2 berbayar); Fable ditutup; pengguna awam hanya Haiku dan Sonnet (lihat dokumen 7)
- Storan: AWS ap-southeast-5 (Malaysia) untuk pengguna berdaftar: emel, profil, ruangan dan ringkasan tersimpan (lihat dokumen 8)
- Pengguna awam: tiada akaun dan tiada pangkalan data; kandungan ruangan dipegang sementara dalam Redis sehingga 00:00 waktu Malaysia
- Redis: kuota, ruangan awam, cache jawapan soalan lazim
- Firewall web (WAF) di hadapan aplikasi; pangkalan data dan Redis tidak boleh diakses dari internet (lihat dokumen 8, bahagian Keselamatan)
- PDPA: data peribadi pengguna kekal di Malaysia; teks soalan dihantar ke Claude API (Anthropic), Railway (Singapore) dan Voyage AI (di luar Malaysia) tanpa emel atau identiti

### Integrasi Claude API
- Model default (sembang, perancangan asas): Claude Haiku
- Model laporan dan analisis berat: Claude Sonnet
- Model screening dan classify: Claude Haiku
- Opus: hanya untuk pengguna syarikat (Fasa 2 berbayar); Fable: ditutup, tidak digunakan
- Platform: Railway proxy ke Claude API
- Penyambung dibina 2026-12-26 (`app/claude.py`, dipasang oleh `app/sambungan.py`), diuji dengan rangkaian palsu sahaja. Ia hidup hanya bila `ANTHROPIC_API_KEY` diisi pada hos; tanpa kunci, app berjalan seperti biasa dan agent belum menjawab
- Model: `claude-haiku-5-5` dan `claude-sonnet-5-6`, versi API `2026-10-21` (dokumentasi rasmi Anthropic, disemak 2026-12-26). Kedua-duanya berfikir sebelum menjawab dan token berfikir dikira dalam `max_tokens`, jadi ruang berfikir ditambah pada had jawapan dan aras usaha ditetapkan `low` (ANDAIAN, belum diukur)
- Jawapan yang terpotong, ditolak atau kosong tidak dipaparkan tetapi kosnya dicatat. Kunci, soalan dan jawapan tidak dilog; panel admin menunjukkan bilangan panggilan dan jenis ralat terakhir sahaja

### Pangkalan data
- Data pengguna: AWS ap-southeast-5 (Malaysia), mematuhi PDPA
- RAG database: pangkalan vektor pgvector (lihat bahagian 4.5)
- Cache: Redis; jawapan soalan lazim (Fasa 1)

### Frontend
- Mobile-first
- Chart.js untuk visualisasi (disahkan; D3.js hanya jika carta khas diperlukan)
- Calculation engine untuk output berasaskan formula

---

## 3. Seni bina data: 3 lapisan

### Prinsip Fasa 1: data kita dahulu, carian web bila perlu (Faz 2026-12-25)
- Carian web dipakai untuk cuaca, berita dan soalan yang tiada dalam data kita sahaja, dengan had setiap akaun (dokumen 7 bahagian 3.10)
- Selainnya data datang dari pangkalan data sendiri (Layer 1 + Layer 2), dikemas kini secara berkala (batch), bukan masa nyata
- Setiap jawapan mesti tunjuk tarikh kemas kini data ("Data setakat Sep 2026")
- Data live platform (harga pesaing, trend jualan) kekal Fasa 2

### Layer 1: Data Terstruktur Percuma (Dimuat Turun Berkala)
- DOSM / OpenDOSM (data.gov.my), populasi, pendapatan isi rumah, CPI, pekerjaan, per negeri
- BNM (data terbuka), kadar faedah, inflasi, data ekonomi
- Data kerajaan terbuka lain (SME Corp, MATRADE, MITI, KPDN), laporan dan statistik yang boleh dimuat turun
- Cara: muat turun fail (CSV/laporan) sebulan sekali atau setiap suku tahun, simpan dalam pangkalan data Marketing Tools, bukan panggilan live setiap soalan
- Kos: percuma (masa dan storan sahaja)

### Layer 2: RAG Database (Permanent Storage)
- Knowledge base industri sedia ada (16-section untuk semua industri, ada dalam dokumen 10), ini teras Fasa 1
- Artikel dari The Edge, The Star, Bernama, dikumpul manual atau separa auto, ringkasan sahaja (hormati hak cipta, simpan pautan sumber)
- Laporan MDEC, SME Corp, MATRADE
- Data DOSM dan BNM dari Layer 1
- Semua data disimpan kekal dalam server Marketing Tools
- Pangkalan data dikembangkan oleh pasukan Marketing Tools melalui kemas kini berkala dan penambahan industri (bukan pembelajaran automatik daripada soalan pengguna)
- Kualiti jawapan bertambah apabila data dikemas kini dan maklum balas pengguna digunakan untuk membetulkan KB dan prompt

### Layer 3: Claude (Otak Analisis)
- Terima data dari Layer 1 dan Layer 2
- Analisis, tafsir, dan hasilkan insight
- Bina jawapan dalam konteks Malaysia
- Bila data tiada dalam Layer 1/2: Marketing Tools cakap terus dan beri anggaran berstatus "anggaran" (atau "tiada data"), bukan reka nombor


### Data Demografi: Apa Yang Ada & Had Resolusi (Fasa 1)
- Sumber: data agregat DOSM (OpenDOSM / data.gov.my), bukan data individu, jadi tiada isu privasi individu
- Resolusi: peringkat negeri dan daerah (fail penduduk daerah OpenDOSM dimuat turun 2026-12-21: 16 negeri, 160 daerah bagi 2020 hingga 2024 dan 166 daerah bagi 2025 dan 2026 kerana enam daerah baharu di Sabah dan Sarawak; nilai pendapatan dan kemiskinan belum dimuat dan hanya KL serta empat daerah Selangor disahkan setakat ini), TIDAK sampai peringkat bandar kecil, mukim atau taman perumahan
- Data berguna: penduduk mengikut umur/jantina/kaum, pendapatan isi rumah (purata/median), perbelanjaan isi rumah mengikut kategori, bandar vs luar bandar, saiz isi rumah, kadar kelahiran
- Bila data terlalu kasar, Marketing Tools mesti berkata terus terang: "data rasmi hanya sampai peringkat negeri/daerah, kawasan anda mungkin berbeza", dan minta pengguna masukkan maklumat tempatan sendiri
- Semak lesen/terma setiap dataset (atribusi, syarat guna semula komersial) sebelum diguna, data "ada di internet" tidak semestinya bebas digunakan
- Semakan katalog OpenDOSM (2026-10-01): pendapatan isi rumah ada sehingga peringkat daerah, parlimen dan DUN (tahun tersedia: 2019, 2022 dan 2024, bukan setiap tahun); perbelanjaan isi rumah peringkat daerah (HIES, tahun 2022 dan 2024); penduduk peringkat daerah (2020 hingga 2024); kadar kemiskinan dan Gini ikut geografi
- Lesen: dataset `hh_income_district` dan `hies_district` ialah CC BY 4.0 (boleh guna semula, termasuk komersial, dengan atribusi kepada DOSM), sahkan semula pada halaman dataset sebelum launch; dataset lain perlu disemak satu-satu
- Contoh data `hies_district` (2024, RM/bulan, min pendapatan / min perbelanjaan): Petaling 14,422 / 8,210; Gombak 14,168 / 7,326; Klang 10,912 / 6,927; Sabak Bernam 8,033 / 5,621. Kolum: pendapatan min & median, perbelanjaan min, Gini, kadar kemiskinan. Perbelanjaan hanya jumlah, TIDAK mengikut kategori pada dataset daerah ini
- Pengesahan 2026-10-01: angka contoh di atas disemak semula terhadap data rasmi (fail CSV hies_district dan API data.gov.my, dua capaian berasingan) dan sepadan tepat. Nilai penuh yang disahkan (2022 / 2024, RM): Petaling pendapatan min 12,760 / 14,422, median 9,618 / 10,688, perbelanjaan 7,721 / 8,210; Gombak 13,523 / 14,168, median 10,180 / 10,777, perbelanjaan 6,673 / 7,326; Klang 10,278 / 10,912, median 8,203 / 8,837, perbelanjaan 6,622 / 6,927; Sabak Bernam 6,930 / 8,033, median 5,533 / 6,941, perbelanjaan 5,128 / 5,621. Semakan dibuat melalui alat capaian web (ringkasan), bukan muat turun fail mentah; developer masih perlu mengesahkan semasa muat fail ke pangkalan data
- Muat turun: https://storage.dosm.gov.my/hies/hies_district.csv (pelayan awam; sandbox kami tak boleh akses terus, perlu dimuat turun dari mesin lain/pelayan Marketing Tools)
- KL: dalam dataset daerah, Wilayah Persekutuan KL ialah satu entiti (state dan district sama) dan HANYA ada data 2022 (pendapatan min 13,325, median 10,234, perbelanjaan 7,823, Gini 0.38, kemiskinan 1.4%); tiada data 2024. Marketing Tools mesti melabel "data 2022" untuk KL dan tidak membandingkan KL 2024 dengan daerah Selangor 2024 secara langsung
- Daerah Selangor dalam dataset: Gombak, Klang, Kuala Langat, Kuala Selangor, Petaling, Sabak Bernam, Sepang, Ulu Langat, Ulu Selangor (9 daerah, 2022 dan 2024). Tiada daerah kecil di bawahnya, contoh Shah Alam atau Subang Jaya dipetakan ke Petaling
- Skop Fasa 1: seluruh Malaysia (keputusan Faz 2026-12-20, menggantikan KL dan Selangor sahaja). Semakan katalog 2026-12-20 (ringkasan halaman rasmi, fail belum dimuat turun): penduduk daerah 2020 hingga 2026 (160 daerah hingga 2024 dan 166 dari 2025, disahkan daripada fail 2026-12-21); pendapatan isi rumah negeri hingga 2024; `hh_income_district` disenaraikan 2019 hingga 2022 manakala `hies_district` ada 2024 (disahkan 2026-10-01 untuk empat daerah Selangor), jadi tahun terkini bagi semua daerah perlu disemak; kemiskinan dan kemudahan asas ada peringkat negeri dan daerah. Jurang wajib disemak semasa muat: 16 negeri dan 166 daerah lengkap, KL 2024, pecahan Wilayah Persekutuan (KL, Putrajaya, Labuan) dan lesen setiap dataset. Pengguna memilih negeri atau daerah daripada senarai atau menggunakan GPS (keputusan Faz 2026-12-20); GPS memetakan koordinat ke daerah dengan sempadan geoBoundaries (keputusan Faz 2026-12-21; `app/lokasi.py`, `geo-data/README.md` dan `nota/nota-sempadan-gps-2026-12-21.md`): 159 daerah ada poligon, tujuh tidak (W.P. Putrajaya dan enam daerah baharu 2025), dan lesen rantaian citypopulation.de belum disahkan

### Nota Penting tentang Data
- Setiap angka dan data yang Marketing Tools berikan MESTI ada disclaimer sumber DAN tarikh
- Contoh: "Sumber: DOSM 2024, dikemas kini Sep 2026"
- Jika data kurang kukuh: "Data ini anggaran, disyorkan verify dengan pembekal tempatan"
- Data dalam knowledge base industri (angka pasaran, harga, modal) ialah anggaran, label sebagai anggaran melainkan dikaitkan kepada sumber tertentu
- Jadualkan semakan data setiap suku tahun, angka yang lapuk lebih bahaya daripada tiada angka

---

Jadual "apa Marketing Tools boleh dan tak boleh jawab" ada dalam dokumen 2 (bahagian 5.3).

---

## 4. Skema data dan RAG

### 4.1 Jenis rekod
| Jenis (nilai `type`) | Kandungan | Penyimpanan | Cara carian |
|---|---|---|---|
| industry_kb | 16 bahagian untuk setiap satu daripada 12 industri (192 chunk); jadual data kos berasingan dalam `kb-data/` (CSV, belum dimuat; dokumen 10); bahagian 17 "Kos Operasi dan Pembekal" dirancang (F&B dahulu, belum ada dan pemuat belum diubah; dokumen 10) | Pangkalan vektor | Penapis metadata (`industry`) kemudian carian vektor |
| regional | Maklumat 6 negara atau rantau | Pangkalan vektor | Penapis (`country`) kemudian carian vektor |
| framework | Rangka kerja analisis (Porter, SWOT dan lain-lain) | Pangkalan vektor atau dalam prompt | Carian vektor |
| article | Ringkasan artikel (The Edge, The Star, Bernama) dengan pautan sumber | Pangkalan vektor | Penapis metadata kemudian vektor |
| user_summary | Ringkasan ruangan pengguna berdaftar (Memory Agent) | Pangkalan vektor, dengan `user_id` wajib dan penapis wajib semasa carian | Penapis `user_id` dalam kod, kemudian carian vektor; tidak pernah dikongsi atau dicampur dengan KB |
| dosm_statistics | Pendapatan, perbelanjaan, penduduk, kemiskinan peringkat daerah dan negeri | Jadual SQL berstruktur | Carian kunci (`district`, `year`), bukan vektor |
| bnm_statistics | Kadar faedah, inflasi dan data ekonomi | Jadual SQL berstruktur | Carian kunci |
| exchange_rates | Kadar tukaran MYR bagi mata wang serantau dan USD, ikut tarikh (sumber BNM melalui dataset exchangerates data.gov.my) | Jadual SQL berstruktur: currency, date, myr_per_unit, source | Carian kunci (`currency`, tarikh terkini) |

Nombor statistik (DOSM, BNM) mesti diambil daripada jadual berstruktur dan bukan daripada teks yang dijana model.

### 4.2 Metadata bagi setiap rekod (medan atau field)
Setiap rekod KB ialah satu baris dengan medan (field) berikut. Format tarikh ialah tahun-bulan (YYYY-MM).
```json
{
  "id": "kb-fnb-05",
  "type": "industry_kb",
  "industry": "fnb",
  "section_no": 5,
  "section_title": "Risiko Utama",
  "text": "...",
  "facts": "angka atau peraturan dengan sumber, atau null",
  "meaning": "penjelasan dengan perkataan sendiri, atau null",
  "sme_implication": "tindakan atau perhatian untuk SME, atau null",
  "source": "nama sumber atau KB Marketing Tools",
  "source_url": "https://... atau null",
  "source_type": "official_government | international | industry_media | app_estimate",
  "data_year_month": "2026-09",
  "source_published_on": "2026-08 atau null",
  "retrieved_on": "2026-10 atau null",
  "effective_from": "2026-01 atau null",
  "effective_until": "2027-12 atau null",
  "updated_on": "2026-10-01",
  "reviewed_by": "nama atau null",
  "reviewed_on": "2026-10 atau null",
  "next_review": "2026-12",
  "change_frequency": "fixed | annual | quarterly | monthly",
  "superseded_by": "id rekod baharu atau null",
  "status": "sourced | estimate | stale",
  "needs_verification": true,
  "risk_level": "normal | regulatory",
  "audience": "pengguna_baharu | pemilik_bisnes | both",
  "conflict_note": "teks atau null",
  "country": "MY",
  "geography": "Malaysia",
  "language": "ms"
}
```
Medan khas, hanya untuk bahagian yang berkenaan:
| Medan | Bahagian | Maksud |
|---|---|---|
| value_min, value_max, unit | 1 (saiz pasaran), 9 (harga), 13 (modal), 14 (pendapatan) dan serantau | Julat angka berstruktur; unit contoh RM, USD, percent. value_min tidak boleh melebihi value_max dan unit wajib |
| authority | 12 (peraturan dan lesen) | Senarai tetap: KKM, JAKIM, MITI, SSM, Kastam, PBT, KPM, other |

Peraturan:
- **Cap tarikh wajib:** rekod tanpa `data_year_month`, `next_review` dan `source_type` ditolak semasa dimuat. Jika tarikh sebenar tidak diketahui, `data_year_month` ialah "unknown" dan `status` mesti `estimate`; tarikh tidak boleh direka
- `status` = `sourced` jika angka dikaitkan kepada sumber tertentu dengan tarikh, dan sumber itu Rasmi, Media atau Notis platform (Blog dan Agregator sentiasa `estimate`; sama dengan `kb-data/README.md`); `estimate` jika tiada sumber (lalai bagi angka KB); `stale` jika `data_year_month` melebihi 12 bulan atau `next_review` sudah lepas. Label paparan kepada pengguna kekal BM: Bersumber, Anggaran, Lapuk
- Kitaran semakan: `next_review` dikira daripada `reviewed_on` ditambah `kb_review_cycle_months` (3 bulan); untuk rekod `risk_level` = `regulatory` ditambah `kb_review_cycle_months_regulatory` (1 bulan)
- **Empat tarikh berbeza:** `data_year_month` ialah tempoh yang diterangkan oleh angka; `source_published_on` ialah bila sumber diterbitkan; `retrieved_on` ialah bila Marketing Tools membaca sumber itu; `effective_from` dan `effective_until` ialah tempoh peraturan atau ambang berkuat kuasa. Semua pilihan kecuali `data_year_month`. `effective_until` tidak boleh lebih awal daripada `effective_from`; jika `effective_until` sudah lepas, `status` jadi `stale`
- **`risk_level`:** `regulatory` untuk lesen, peraturan, cukai dan halal (bahagian 12 dan mana-mana bahagian yang menyebut ambang cukai atau lesen); lalai `normal`. Jawapan daripada rekod `regulatory` mesti menyebut tarikh berkuat kuasa jika ada dan menasihati pengguna menyemak dengan pihak berkuasa
- **`audience`:** `pengguna_baharu`, `pemilik_bisnes` atau `both` (lalai). Tiada penapisan mengikut khalayak: semua pengguna sama dan melihat semua rekod (satu jenis akaun, Faz 2026-12-23; pemetaan jenis akaun ke khalayak 2026-12-22 dibatalkan); medan ini kekal supaya data KB tidak diubah
- **`conflict_note`:** diisi apabila dua sumber memberi angka berbeza; jawapan mesti menyebut bahawa sumber berbeza dan memberi kedua-dua angka dengan sumbernya
- **Rangka kerja** (`type` = `framework`) ialah kaedah, bukan data: dikecualikan daripada keperluan cap tarikh; `data_year_month`, `status` dan `source_type` ialah null, `needs_verification` false
- `needs_verification` = true untuk angka yang belum disahkan terhadap sumber (lesen, ambang cukai, geran dan lain-lain)
- **Sejarah:** apabila angka dikemas kini, rekod lama kekal dan `superseded_by` menunjuk kepada rekod baharu. Carian hanya memulangkan rekod yang `superseded_by` kosong
- **Data yang kerap berubah** (`change_frequency` = `monthly`, contohnya kadar tukaran dan harga) disimpan dalam jadual SQL ikut tarikh, bukan sebagai angka tetap dalam teks KB; teks KB merujuk jadual itu
- **Prinsip tiga lapisan:** `facts` (angka bersumber, tepat), `meaning` (penjelasan dengan perkataan Marketing Tools) dan `sme_implication` ialah medan berasingan. Dalam jawapan, `meaning` dan `sme_implication` digabungkan mengikut soalan; `facts` dipaparkan sebagai angka bersumber; teks sumber tidak disalin. `meaning` dan `sme_implication` hanya boleh menggunakan fakta yang ada dalam rekod itu. Semua 192 bahagian industri dan 6 negara serantau dalam dokumen 10 sudah ada baris Maksud dan Implikasi; skrip pemuat memuatkannya ke medan `meaning` dan `sme_implication` (bahagian 4.6)
- Satu bahagian KB menjadi satu chunk; jika melebihi kira-kira 500 token, pecahkan pada sub-tajuk dan ulang metadata yang sama
- Setiap soalan menghantar 2 hingga 3 chunk paling relevan, bukan semua
- Medan `sub_industry` ditangguh sehingga senarai subindustri sebenar disediakan dalam KB; tidak direka
- Nama medan, jadual, endpoint dan nilai enum dalam kod ialah English (keputusan Faz 2026-10-01); label yang dipaparkan kepada pengguna dan kandungan KB kekal Bahasa Melayu. Jadual padanan ada dalam dokumen 1 bahagian 3

### 4.3 Jadual statistik DOSM
Skema logik dengan nama English (nama lajur sebenar dalam fail CSV dipetakan oleh skrip pemuat semasa memuat):
| Lajur | Maksud |
|---|---|
| state, district | Kunci geografi |
| year | Tahun data |
| income_mean, income_median | RM sebulan, isi rumah (min dalam sumber DOSM bermaksud purata) |
| expenditure_mean | RM sebulan; jumlah sahaja, tiada pecahan kategori pada dataset daerah |
| gini, poverty_rate | Ukuran ketaksamaan dan kemiskinan |
| source_dataset | contoh hies_district, hh_income_district |
| license | CC BY 4.0, atribusi kepada DOSM |
| downloaded_at | Tarikh fail dimuat turun |

### 4.4 Pemuatan dan kemas kini data
- **`kb-loader`: satu pemuat, dua laluan (keputusan Faz 2026-10-03; Laluan 2 dibina 2026-10-08 untuk demo SQLite, PostgreSQL belum diuji).** Laluan 1: teks dokumen 10 ke pgvector (sedia ada; wajib tepat bahagian 1 hingga 16). Sejak 2026-11-17 dokumen 10 ialah folder `docs/10-kb/` (satu fail bagi templat, setiap industri dan serantau; indeks dalam `docs/10-pangkalan-pengetahuan.md`) dan pemuat menggabungkan fail ikut nama; senarai industri tinggal di satu tempat, `kb-loader/kb_loader/industri.json`. Laluan 2: jadual CSV `kb-data/` ke jadual SQL (angka berjadual dan sejarah harga). Semakan format dan ujian di satu tempat
- Skrip muat turun dijalankan di pelayan Marketing Tools (sandbox pembangunan tidak boleh mencapai storage.dosm.gov.my); muat turun sebulan sekali atau setiap suku tahun
- Selepas setiap muat: ujian automatik (bilangan baris, nilai wajar, baris setiap negeri dan daerah tahun terkini wujud; baris KL 2024 tidak muncul dalam semakan awal dan mesti disahkan terus daripada fail asal) dan kemas kini `downloaded_at`
- Setiap jawapan memaparkan "Data setakat <bulan tahun>"
- Contoh data 2024 untuk ujian (RM sebulan, min pendapatan / min perbelanjaan): Petaling 14,422 / 8,210; Gombak 14,168 / 7,326; Klang 10,912 / 6,927; Sabak Bernam 8,033 / 5,621. Angka ini daripada ringkasan automatik dan mesti disahkan dengan fail asal sebelum dipaparkan

### 4.5 Embedding dan pangkalan vektor
- Model embedding **(Dikemas kini 2026-10-01 selepas semakan dokumentasi Voyage: calon utama `voyage-4`, bersyarat ujian Bahasa Melayu; keputusan asal Faz ialah voyage-multilingual-2)**. Semakan: `voyage-4` dan `voyage-4-lite` mendapat 200 juta token percuma dan harga USD 0.06 dan USD 0.02 per juta token; `voyage-multilingual-2` hanya 50 juta token percuma, USD 0.12 per juta token, dan disenaraikan dalam bahagian model legasi. `voyage-4` menyokong konteks 32,000 token dan dimensi 256, 512, 1024 (lalai) atau 2048, serta diterangkan sebagai dioptimumkan untuk carian multibahasa. Dokumentasi Voyage tidak menyenaraikan bahasa tertentu termasuk Bahasa Melayu, jadi sokongan Bahasa Melayu mesti dibuktikan melalui ujian. Syarat: uji 20 hingga 30 soalan Bahasa Melayu sebenar terhadap KB (bandingkan voyage-4, voyage-4-lite dan voyage-multilingual-2) sebelum mengunci model; jika semua gagal, gunakan multilingual-e5-large. Skema pgvector kekal 1024 dimensi (voyage-4 dengan dimensi 1024). Tidak jelas dalam dokumentasi sama ada kuota percuma sekali sahaja atau berulang; sahkan dalam dashboard akaun. Kadar had rendah selagi kaedah bayaran belum ditambah (tier 1 memerlukan kaedah bayaran); kuota percuma cukup untuk memuat KB kira-kira 100 hingga 150 ribu token. Dimensi vektor dikunci dalam skema pgvector; menukar model bermakna embed semula semua. Kriteria asal: sokong Bahasa Melayu dan Inggeris, kos, dimensi. Pilihan untuk dinilai: Voyage AI (Anthropic tidak menyediakan model embedding sendiri dan merujuk Voyage AI; semak status semasa), model OpenAI, atau model sumber terbuka multilingual yang dihoskan sendiri
- Anggaran volum: kira-kira 1 juta token sebulan, dalam kuota percuma Voyage; kos USD 0 (semakan 2026-10-01); mesti diukur
- Pangkalan vektor: pgvector dalam pangkalan data yang sama untuk Fasa 1 (disahkan) kerana data kecil dan komponen berkurang; nilai semula bila data membesar

### 4.6 Pemetaan baris cap dokumen 10 ke medan rekod
Baris cap, baris Maksud dan baris Implikasi dalam dokumen 10 kekal Bahasa Melayu kerana ia kandungan. Skrip pemuat memetakannya ke medan English dalam bahagian 4.2:
| Label dalam dokumen 10 | Medan rekod | Peraturan pemetaan |
|---|---|---|
| Data setakat | `data_year_month` | Format YYYY-MM. "tidak diketahui (anggaran)" jadi `unknown` dan `status` = `estimate` |
| Jenis sumber | `source_type` | kerajaan rasmi = `official_government`; antarabangsa = `international`; industri atau media = `industry_media`; anggaran Marketing Tools = `app_estimate`. Jadual kos `kb-data` guna label lain (Rasmi, Notis platform, Media, Blog, Agregator, Laporan pengguna); Notis platform dipetakan ke `industry_media`, manakala Blog, Agregator dan Laporan pengguna ke `app_estimate` apabila Laluan 2 dibina |
| Disemak oleh | `reviewed_by` | "belum disemak" jadi null |
| Semak seterusnya | `next_review` | Format YYYY-MM |
| Kekerapan berubah | `change_frequency` | Ambil perkataan pertama sahaja (nota dalam kurungan atau selepasnya diabaikan): tetap = `fixed`, tahunan = `annual`, suku_tahun = `quarterly`, bulanan = `monthly` |
| Pihak berkuasa (bahagian 12) | `authority` | KKM, JAKIM, MITI, SSM, Kastam, PBT, KPM atau `other`. Teks "nyatakan (...)" ialah ruang kosong: `authority` = null dan `needs_verification` = true |
| Sumber data (bahagian 6) | `source` | Merujuk jadual SQL `dosm_statistics`; angka statistik tidak dipetik daripada teks |
| Tahap risiko | `risk_level` | biasa = `normal`, peraturan = `regulatory`; jika label tiada: `normal` |
| Khalayak | `audience` | pengguna baharu = `pengguna_baharu`, pemilik bisnes = `pemilik_bisnes`, semua = `both`; jika label tiada: `both` |
| Berkuat kuasa dari, Berkuat kuasa hingga | `effective_from`, `effective_until` | YYYY-MM; jika label tiada: null |
| Sumber diterbitkan, Diambil pada | `source_published_on`, `retrieved_on` | YYYY-MM; jika label tiada: null |
| Nota percanggahan | `conflict_note` | Teks bebas; jika label tiada: null |
| Tarikh semakan | `reviewed_on` | YYYY-MM; jika ada, `next_review` dikira daripadanya (bulan semakan + kitar semakan: 1 bulan untuk `regulatory`, 3 bulan untuk `normal`); nilai `Semak seterusnya` yang ditulis diganti dan amaran dikeluarkan. `Semak seterusnya` wajib hanya jika `Tarikh semakan` tiada |
| Sumber | `source` | Wajib apabila Jenis sumber bukan anggaran Marketing Tools |
| Pautan sumber | `source_url` | Pilihan; jika label tiada: null |
| Nilai minimum, Nilai maksimum, Unit | `value_min`, `value_max`, `unit` | Nombor; `value_min` tidak melebihi `value_max`; Unit wajib jika ada nilai |
| Maksud: | `meaning` | Seluruh baris selepas label |
| Implikasi untuk SME: | `sme_implication` | Seluruh baris selepas label |

ID industri (`industry`): `fnb` (1), `fashion` (2), `beauty` (3), `fragrance` (4), `ecommerce` (5), `services` (6), `education` (7), `snack` (8), `home` (9), `craft` (10), `manufacturing` (11), `construction` (12). Kod negara (`country`) bagi rekod `regional`: `ID`, `SG`, `BN`, `TH`, `PH`, `ME` (Arab Saudi dan UAE; `geography` menyatakan kedua-duanya). ID rekod: `kb-<industry>-<section_no dua digit>` dan `kb-regional-<country>`. Satu rekod ialah satu bahagian bernombor atau satu negara; rekod melebihi kira-kira 500 token dipecahkan pada tajuk `###` dan metadata diulang pada setiap chunk. Rangka kerja dimuat sebagai satu rekod bagi setiap kumpulan (`kb-framework-<kumpulan>`). Label cap yang tiada mengambil nilai lalai dalam jadual di atas. Peraturan pemuat tambahan: (a) `Data setakat` dan `Jenis sumber` wajib; tarikh yang tidak diketahui kekal `unknown` dan `status` = `estimate`; (b) `status` jadi `stale` jika data lebih 12 bulan, `next_review` sudah lepas atau `effective_until` sudah lepas; (c) rekod dipecahkan pada tajuk `###`, jika tiada pada sempadan baris butiran (bullet) mengikut anggaran token (kira-kira 3.5 aksara satu token, anggaran kasar yang mesti diukur dengan model sebenar); (d) `facts` ialah baris dalam bahagian yang mengandungi angka; angka dalam `meaning` dan `sme_implication` mesti wujud dalam bahagian itu; (e) teks `meaning` atau `sme_implication` yang menyalin 12 perkataan berturutan atau lebih daripada bahagian dikeluarkan sebagai amaran (ralat dengan pilihan `--strict-copy`); (f) teks yang dimasukkan ke dalam embedding (`embed_text`) = tajuk bahagian + `meaning` + teks chunk.

Nilai lain: `type` ialah `industry_kb` (12 industri x 16 bahagian), `regional` (6 negara) atau `framework`; `industry`, `section_no` dan `section_title` datang daripada tajuk bahagian; `needs_verification` = true selagi `reviewed_by` kosong; `facts` ialah baris data bernombor atau peraturan dalam bahagian itu dengan sumbernya. Pemuat tidak boleh meneka nilai yang tiada: jika label tidak dikenali atau tiada, rekod ditolak dengan ralat jelas (ujian 43).

