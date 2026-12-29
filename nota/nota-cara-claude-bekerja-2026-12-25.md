# Nota: cara Claude bekerja, rancang, kira, semak, jawab (reka bentuk 2026-12-25)

Faz minta reka bentuk ini ditulis (2026-12-25), sambungan bahagian 10 `nota/nota-psikologi-dan-watak-2026-12-25.md`. Status: **reka bentuk, belum disahkan dan belum dibina**. Prompt, kod sembang dan web app tidak diubah. Claude sebenar masih ditangguh.

## 1. Apa yang ada dan apa yang kurang
Aliran sekarang (`app/channel.py`) sudah kuat pada tiga perkara: kod yang mengira, kod yang menyemak sebelum jawapan keluar, dan satu soalan dikira satu mesej kuota. Yang kurang ialah **merancang**.

| Sekarang | Kesannya |
|---|---|
| Kata kunci memilih laluan, Haiku menjadi sandaran | Baik untuk soalan mudah, tersasar pada ayat yang tidak biasa |
| Satu soalan memakai unjuran, atau satu topik kiraan, atau perbandingan | "Berapa modal, bila pulang modal, dan apa jadi kalau hujan banyak?" hanya mendapat sebahagian jawapan |
| Simulasi dan cermin ramalan tidak disambung | Claude tidak boleh menguji idea pengguna |

## 2. Empat langkah
| Langkah | Siapa | Apa berlaku |
|---|---|---|
| 1. Rancang | Haiku | Membaca soalan dan memulangkan rancangan pendek: apa yang pengguna mahu tahu, alat mana dipakai (paling banyak tiga), dan apa yang masih kurang. Tiada jawapan ditulis |
| 2. Kira | Kod kita | Menyemak rancangan, kemudian menjalankan alat. Angka pengguna mesti benar-benar ada dalam perbualan. Jika input wajib tiada, agent bertanya satu soalan dan berhenti |
| 3. Jawab, belum dihantar | Haiku, atau Sonnet untuk analisis berat | Menerima hasil alat dan kad ilmu yang berkaitan sahaja, kemudian menulis draf |
| 4. Semak, kemudian hantar | Kod dahulu; Haiku berasingan untuk jawapan berat | Kod menyemak angka, sumber dan janji. Haiku lain menyemak dakwaan. Ayat yang gagal dibuang sebelum pengguna melihatnya |

Semakan berlaku selepas draf ditulis, kerana draf itulah yang disemak.

**Soalan mudah tidak dirancang.** "Berapa modal kafe?" terus ke data seperti sekarang. Rancangan hanya untuk soalan yang ada lebih daripada satu bahagian, bertanya "apa jadi kalau", atau tidak dikenali kata kunci.

**Kenapa langkah tetap, bukan agent yang bebas berpusing.** Panduan Anthropic mencadangkan penyelesaian paling mudah dahulu, dan aliran tetap untuk kerja yang boleh dijangka. Aliran tetap juga memberi had kos dan mudah diuji. Agent bebas dipertimbangkan hanya jika ujian buta (bahagian 8) menunjukkan aliran tetap tidak cukup.

## 3. Senarai alat (tertutup)
Claude memilih daripada senarai ini sahaja, dan kod menolak nama atau medan lain.

| Alat | Kegunaan | Sudah ada dalam kod |
|---|---|---|
| `cari_data` | Kos, harga dan peraturan daripada KB kita | `data_agent.fetch` |
| `kira` | Kiraan bisnes seperti margin, titik pulang modal dan aliran tunai | `kira.compute` |
| `unjuran` | Unjuran mengikut bulan | `projection.compute` |
| `banding` | Dua industri | `industry_compare.build` |
| `uji_idea` | Simulasi 90 hari, trak makanan sahaja buat masa ini | `simulasi.jalankan`, belum disambung |
| `apa_paling_penting` | Perkara yang paling mengubah hasil, jadi itulah yang patut diuji dahulu | `simulasi.paling_menentukan`, belum disambung |
| `cermin` | Bandingkan tekaan dengan jualan sebenar | `simulasi.cermin`, belum disambung |

Carian web tidak termasuk; ia menunggu keputusan berasingan tentang peraturan 1.

Bentuk rancangan (contoh):
```
{"tujuan": "mahu tahu sama ada potong harga berbaloi",
 "alat": [{"nama": "uji_idea", "ubah": {"modal": 20000, "panik": 20}}],
 "kurang": null}
```
Ciri rasmi Claude API untuk ini ialah tool use dengan `strict: true`, yang memastikan panggilan mengikut bentuk yang ditetapkan. Ia menjamin bentuk, bukan kebenaran isi, jadi kod kita tetap menyemak setiap nilai.

## 4. Contoh dari mula ke akhir
Soalan: "Modal saya RM20,000. Nak buka trak makanan di tapak tetap. Kalau sunyi, elok ke potong harga 20%?"

1. **Rancang:** jalankan `uji_idea` dua kali, tanpa dan dengan potongan harga, serta `apa_paling_penting`.
2. **Kira:** 2,000 ujian bagi setiap keadaan. Baki tengah selepas 90 hari RM12,328 tanpa potongan dan RM12,302 dengan potongan. Yang paling mengubah hasil: pelanggan baharu sehari.
3. **Jawab:** "Dalam simulasi ini, potong harga hampir tidak mengubah apa-apa. Yang lebih penting ialah berapa orang lalu di tapak itu. Sebelum bayar sewa, kira orang di situ tiga malam." Kemudian andaian utama disebut: 30 pelanggan sehari ialah andaian kita, bukan data.
4. **Semak:** kod memastikan RM12,328 dan RM12,302 datang daripada alat, dan tiada janji untung.

Angka di atas dijalankan pada enjin sebenar 2026-12-25 dengan watak Kak Ani dan modal RM20,000. Ayat jawapannya ditulis untuk contoh, bukan oleh Claude yang disambung.

## 5. Had dan bila sesuatu gagal
| Keadaan | Apa berlaku |
|---|---|
| Had satu soalan (andaian) | Satu rancangan, tiga alat, satu jawapan, satu semakan. Tiada pusingan kedua |
| Rancangan rosak atau alat tidak dikenali | Balik ke laluan kata kunci sekarang |
| Satu alat gagal atau tiada data | Jawab dengan yang ada dan nyatakan bahagian yang tiada data |
| Bajet Sonnet habis | Haiku menjawab, seperti sekarang |
| Semakan dakwaan gagal | Jawapan ditanda belum disemak, seperti laporan sekarang |
| Teks dalam data atau soalan menyuruh Claude melanggar peraturan | Dianggap data, bukan arahan. Alat kita hanya membaca dan mengira; tiada satu pun yang boleh memadam, membayar atau menghantar |

Simulasi dalam sembang memakai 2,000 ujian (kira-kira 0.7 saat dalam ruang kerja ini). 10,000 ujian mengambil kira-kira 3.4 saat di pelayan, jadi skrin besar mengiranya dalam pelayar pengguna.

## 6. Kos (andaian, belum diukur)
Harga Haiku 5.5 dan Sonnet 5.5 daripada dokumen 8 bahagian 7. Jawapan: 5,000 token masuk dan 1,500 keluar. Rancangan: 2,500 dan 300. Semakan: 4,000 dan 500.

| Jenis soalan | Panggilan | Kos satu soalan |
|---|---|---|
| Mudah, seperti sekarang | Jawab (Haiku) | kira-kira USD 0.0013 |
| Dirancang, ringan | Rancang, jawab (Haiku) | kira-kira USD 0.0017 |
| Dirancang, berat | Rancang (Haiku), jawab (Sonnet), semak (Haiku) | kira-kira USD 0.026 |

Rancangan dan semakan murah; Sonnet yang menentukan kos. Token tambahan tetap dikira dalam kuota token bulanan pengguna, walaupun mesejnya satu. Masa menunggu bertambah kerana ada dua atau tiga panggilan; belum diukur.

## 7. Apa yang pengguna nampak
Baris langkah kerja yang sudah ada, dalam kata mudah: "Faham soalan", "Uji 2,000 kali", "Semak angka". Tiada nama model atau nama alat. Hasil simulasi sentiasa bertanda Simulasi dengan andaian utamanya, dan ditunjuk sebagai julat, bukan peratus berjaya.

## 8. Cara membuktikan ia lebih handal
1. 20 soalan sebenar: 8 mudah, 8 berbilang bahagian dan 4 yang tiada data.
2. Tiga jawapan bagi setiap soalan: Claude biasa, RoumLab sekarang, dan RoumLab dengan empat langkah. Faz memilih tanpa tahu yang mana satu.
3. Diterima jika empat langkah menang jelas pada soalan berbilang bahagian, tidak kalah pada soalan mudah, dan tiada angka rekaan.
4. Kad ilmu atau arahan yang tidak menaikkan keputusan dibuang.

## 9. Susunan binaan jika disahkan
| Langkah | Perlu kunci Claude? |
|---|---|
| 1. Senarai alat tertutup, semakan nilai dan had, dengan model palsu | Tidak |
| 2. Rancangan dan laluan sandaran, dengan model palsu | Tidak |
| 3. Sambung simulasi kepada sembang (dokumen 2 bahagian 4.13b) | Tidak |
| 4. Kad ilmu marketing, psikologi dan watak agent | Tidak |
| 5. Ujian buta, ukur kos dan masa | Ya |

Mutu Claude tidak boleh dibuktikan sebelum langkah 5.

## 10. Sumber (dilihat 2026-12-25)
Anthropic, "Building effective agents" (anthropic.com/engineering/building-effective-agents; halaman itu sendiri menyatakan banyak telah berubah sejak Disember 2024). Dokumentasi tool use Claude API (platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
