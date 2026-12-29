# Nota: Harga token dan anggaran kos (2026-10-20)

Nota perbincangan, rujukan sahaja. Bukan keputusan rasmi. Semua anggaran kos ialah ANDAIAN, bukan data pengguna sebenar. Status semua harga dalam nota ini: Anggaran. Harga datang daripada laman pihak ketiga. Semakan 2026-12-22: harga model sudah disahkan pada halaman rasmi Anthropic (https://platform.claude.com/docs/en/about-claude/pricing) dan tempat tunggal harga rasmi ialah dokumen 8 bahagian 7; jadual dalam nota ini kekal sebagai rujukan sejarah. Faz setuju (2026-10-20) nota ini disimpan dalam repo walaupun belum disahkan, kerana angka sebenar hanya diketahui selepas ujian dan pelancaran. Jangan salin harga dalam nota ini ke dokumen 1 hingga 12 sebagai Bersumber.

## 1. Jadual harga API (USD, Anggaran, semak 2026-10-20)

| Bahagian | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| Input, 1 juta token | $2 | $0.10 |
| Output, 1 juta token | $10 | $0.50 |
| Input, 1,000 token | $0.002 | $0.0001 |
| Output, 1,000 token | $0.01 | $0.0005 |

Perkara penting:
- Output sentiasa 5 kali ganda harga input.
- Haiku 5.5: harga di atas untuk prompt sehingga 100,000 token. Lebih panjang, naik kepada $0.50 input dan $2.50 output per juta token.
- Haiku 5.5 guna tokenizer baharu, jadi bilangan token boleh berbeza sedikit.
- Sonnet 5.5: bacaan cache $0.20 per juta token. Batch API separuh harga. Belum dikira di bawah.

## 2. Anggaran bilangan token

- Satu perkataan sekitar 1.3 hingga 1.8 token. Bahasa Melayu cenderung lebih tinggi.
- Mesej 20 hingga 25 perkataan: sekitar 50 hingga 60 token.
- Mesej 150 hingga 200 perkataan: sekitar 250 hingga 350 token.

## 3. Andaian asas kos satu mesej

- Arahan sistem dan data KB: 3,000 token, dihantar setiap mesej. Ini andaian sahaja. Sebenarnya berbeza setiap soalan (contoh kasar: soalan mudah 800 token, soalan banding industri 6,000 token).
- Mesej pengguna: 150 token.
- Jawapan: 800 token.
- Tiada caching, tiada carian web.
- Sejarah chat dihantar semula setiap mesej, jadi kos naik laju bila perbualan panjang.

Kos satu mesej pendek (sekitar 55 token, jawapan 800 token):
- Sonnet 5.5: sekitar $0.014
- Haiku 5.5: sekitar $0.0007

Kebanyakan kos datang dari jawapan AI dan data KB, bukan dari soalan pengguna.

## 4. Kos satu perbualan (ikut bilangan mesej)

| Mesej | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| 3 | $0.049 | $0.0024 |
| 8 | $0.17 | $0.0084 |
| 20 | $0.65 | $0.032 |
| 40 | $2.05 | $0.10 |

## 5. Kos sebulan: 100 pengguna, 4 perbualan sebulan setiap pengguna (400 perbualan)

Semua pengguna dianggap berkelakuan sama dalam satu baris.

| Mesej setiap perbualan | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| 3 | $19 | $1 |
| 8 | $67 | $3 |
| 20 | $259 | $13 |
| 40 | $822 | $41 |

Baris 40 mesej ialah kos terburuk tanpa had. Sebab itu kuota perlu ada.

## 6. Kesan jika jawapan dipendekkan kepada 400 token (data KB kekal 3,000)

Jimat sekitar 30 hingga 38%. Output jadi separuh, tetapi input (sejarah chat dan data KB) tidak berubah.

| Mesej | Sonnet 5.5, satu perbualan | Haiku 5.5, satu perbualan |
|---|---|---|
| 3 | $0.034 | $0.0017 |
| 8 | $0.11 | $0.0057 |
| 20 | $0.42 | $0.021 |
| 40 | $1.27 | $0.064 |

Sebulan, 400 perbualan:
- 3 mesej: Sonnet $14, Haiku $0.7
- 8 mesej: Sonnet $45, Haiku $2
- 20 mesej: Sonnet $166, Haiku $8
- 40 mesej: Sonnet $508, Haiku $25

Makin panjang perbualan, makin besar bahagian input, jadi penjimatan dari jawapan pendek makin kurang.

## 7. Kesan jika data KB dikurangkan kepada 1,500 token (jawapan kekal 800)

Jimat 6 hingga 19%. Paling berkesan untuk perbualan pendek.

| Mesej | Sonnet 5.5, satu perbualan | Haiku 5.5, satu perbualan | Jimat |
|---|---|---|---|
| 3 | $0.040 | $0.0020 | 19% |
| 8 | $0.14 | $0.0072 | 14% |
| 20 | $0.59 | $0.029 | 9% |
| 40 | $1.93 | $0.097 | 6% |

Sebulan, 400 perbualan:
- 3 mesej: Sonnet $16, Haiku $0.8
- 8 mesej: Sonnet $57, Haiku $3
- 20 mesej: Sonnet $235, Haiku $12
- 40 mesej: Sonnet $774, Haiku $39

## 8. Susunan penjimatan (paling besar ke paling kecil)

1. Model Haiku (sekitar 20 kali lebih murah dalam nota ini, kualiti perlu diuji)
2. Had panjang perbualan
3. Jawapan pendek
4. Data KB kecil (tidak digalakkan, lihat bahagian 9)

## 9. Pendirian Faz (2026-10-20)

- Data KB TIDAK dipotong demi jimat. Jumlah token KB yang dihantar mengikut keperluan supaya jawapan lengkap. Jika data yang betul tidak termuat, AI mungkin jawab "tiada data" walaupun data ada dalam KB.
- Perlu ada had maksimum token KB setiap soalan (contoh kasar 8,000 token) supaya satu soalan pelik tidak jadi terlalu mahal. Had ditetapkan selepas ujian dengan soalan sebenar, bukan sekarang.
- Selepas pelancaran, ukur purata token KB dan panjang perbualan sebenar, kemudian ganti andaian dalam nota ini.
- Faz mahu proceed kemudian, bukan sekarang. Faz setuju (2026-10-20) nota ini disimpan dalam repo walaupun harga belum disahkan; ujian dan pelancaran akan beri angka sebenar.

## 10. Belum diputuskan (ditahan untuk Faz)

- Senario mesej: tiga (3, 6, 12) atau empat (3, 8, 20, 40).
- Model: Sonnet, Haiku, atau campuran. Kualiti Haiku perlu diuji.
- Had mesej setiap perbualan dan sebulan.
- Had maksimum token KB setiap soalan.
- Kiraan dengan KB 6,000 token sebagai senario tinggi: belum dibuat.
- Kiraan gabungan jawapan 400 token dan KB 1,500 token: belum dibuat.

## 11. Percanggahan dengan dokumen 8 (dicatat 2026-10-20, diselesaikan 2026-12-22)

- Dokumen 8 bahagian 7 guna Haiku 4.5 pada $1 input dan $5 output setiap juta token, Sonnet 5.5 pada $2 dan $10, daripada halaman harga rasmi (disemak 2026-09-30). Bajet USD 100 sebulan dan anggaran 5,000 token input serta 1,500 token output setiap soalan di sana dikira dengan harga itu.
- Nota ini guna Haiku 5.5 pada $0.10 dan $0.50 daripada laman pihak ketiga. Beza ini membuat Haiku kira-kira 10 kali lebih murah daripada dokumen 8, dan nisbah Sonnet kepada Haiku jadi kira-kira 20 kali, bukan kira-kira 2 kali seperti istilah dalam dokumen 1 bahagian 3.
- Selesai 2026-12-22 (Faz minta semak harga setiap model): halaman harga rasmi dibuka dan harga Haiku 5.5 ($0.10 input, $0.50 output, prompt sehingga 100,000 token) disahkan. Dokumen 8 bahagian 7 dikemas kini dengan jadual rasmi (Haiku 4.5, Haiku 5.5 dua tahap, Sonnet 5.5, Opus 5.5, Fable 5.2); harga dalam nota ini bukan lagi rujukan.
- Dua perbezaan lain yang ditemui: bacaan cache Sonnet 5.5 ialah $0.10 (bahagian 1 nota ini tulis $0.20) dan Fable 5.2 berharga $8 input dan $40 output (dokumen 8 sebelum ini tulis Fable 5.1 pada $10 dan $50).
- Faz setuju (2026-12-22) aplikasi memakai Haiku 5.5; kapasiti bajet USD 100 belum dikira semula.

## Sumber (pihak ketiga, status Anggaran)
- https://techenclave.com/news/items/claude-haiku-5-5-launches-with-0-10-input-pricing-for-shorter-prompts
- https://www.eesel.ai/blog/claude-haiku-5-5-pricing
- https://letsdatascience.com/news/anthropic-releases-claude-haiku-55-with-lower-prices-and-eff-f698c663
- https://apidog.com/blog/claude-sonnet-5-5-pricing/
- https://anotherwrapper.com/llm-pricing/claude-sonnet-5-5
