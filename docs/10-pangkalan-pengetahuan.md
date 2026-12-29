# Marketing Tools 10: Pangkalan Pengetahuan (Knowledge Base)

Dokumen ini ialah indeks bagi isi yang dimuatkan ke dalam pangkalan data RAG Marketing Tools. Sejak 2026-11-17 isinya dipecah kepada satu fail bagi setiap bahagian dalam folder `docs/10-kb/`: satu fail templat dan proses, satu fail bagi setiap industri, dan satu fail serantau dan rangka kerja. Satu fail 275 KB tidak boleh dibaca sekali gus oleh alat dalam sesi dan tidak boleh disalin ke Project; satu fail bagi setiap industri muat dibaca dan menjadi tempat sendiri bagi industri itu. Dokumen 1 hingga 5 menerangkan apa dan kenapa; dokumen 6 hingga 9 menerangkan bagaimana Marketing Tools dibina.

## Fail dalam `docs/10-kb/`
Pemuat dan enjin menggabungkan semua fail ikut nama (10-00 dahulu). Gabungan itu sama persis dengan dokumen 10 lama, jadi format, ID rekod dan cincang tidak berubah. Setiap fail industri bermula dengan tajuk `## INDUSTRY n:` dan mengandungi bahagian 1 hingga 16.

| Fail | Isi |
|---|---|
| `10-00-templat-dan-proses.md` | Templat 16 bahagian, daftar pautan rujukan, kata kunci carian, prinsip tiga lapisan, cap data, log kemas kini KB, proses tambah industri dan had KB |
| `10-01-fnb.md` | Industri 1: F&B (Makanan & Minuman) |
| `10-02-fesyen.md` | Industri 2: Fesyen & Pakaian |
| `10-03-kecantikan.md` | Industri 3: Kecantikan & Penjagaan Kulit |
| `10-04-wangian.md` | Industri 4: Wangian & Minyak Wangi |
| `10-05-ecommerce.md` | Industri 5: E-Commerce & Dropship |
| `10-06-perkhidmatan.md` | Industri 6: Perkhidmatan (Pembersihan, Baik Pulih & Lain-lain) |
| `10-07-pendidikan.md` | Industri 7: Pendidikan & Tuisyen |
| `10-08-makanan-ringan.md` | Industri 8: Makanan Ringan / Snack |
| `10-09-barangan-rumah.md` | Industri 9: Barangan Rumah / Home Products |
| `10-10-kraf.md` | Industri 10: Kraf & Kraftangan |
| `10-11-perkilangan.md` | Industri 11: Perkilangan / Manufacturing |
| `10-12-pembinaan.md` | Industri 12: Pembinaan (Kontraktor Ubah Suai Kecil dan Tukang Pakar) |
| `10-13-serantau-dan-rangka-kerja.md` | Pasaran serantau (enam negara) dan perpustakaan rangka kerja |

## Daftar industri tunggal
Kunci enjin, nama BM, nama English, folder `kb-data/`, fail dalam jadual di atas dan alias carian disimpan di satu tempat sahaja: `kb-loader/kb_loader/industri.json`. Kod membaca daripadanya dan mengenali nama BM dan English sebagai satu industri yang sama (contoh `fesyen` dan `fashion`). Ujian `kb-loader/tests/test_industri.py` memastikan daftar, fail dalam folder ini dan folder `kb-data/` sepadan.

## Tambah industri baharu
1. Tulis fail `docs/10-kb/10-NN-nama.md` dengan tajuk `## INDUSTRY NN:` dan bahagian 1 hingga 16, ikut templat dalam `10-00-templat-dan-proses.md` (proses tambah industri ada di situ).
2. Tambah satu entri dalam `kb-loader/kb_loader/industri.json` (nombor, kunci, nama BM, nama English, nama folder data, nama fail, alias; nama folder sama dengan hujung nama fail). Jadual dalam dokumen ini dikemas kini sama.
3. Bila data kos tiba, buat folder `kb-data/<nama folder dalam daftar>/`. Lajur `industri` dalam CSV boleh ditulis dalam BM atau English; pemuat menukarnya kepada kunci enjin.
4. Tambah entri industri baharu dalam `makna_terbitan` di `app/kamus/kamus.json` (ujian kamus mewajibkannya).
5. Jalankan kedua-dua suite ujian; semua mesti lulus sebelum commit.

## Salinan dalam Project
Setiap fail dalam `docs/10-kb/` disalin ke Project sebagai `claude/<nama fail>`, dan dokumen ini menggantikan salinan lama `claude/10-pangkalan-pengetahuan.md`. Bacaan Project untuk satu industri hanya perlu membuka satu fail. Manifes `docs/sync-manifest.json` merekod saiz dan cincang setiap fail semasa disalin (lihat `python3 -m app.sync_manifest`).
