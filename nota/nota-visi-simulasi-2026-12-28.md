# Nota: visi simulasi dan susunan data (2026-12-28)

Status: visi jangka panjang, bukan skop Fasa 1. Faz setuju ia ditulis sebagai nota; tiada apa dibina dan tiada keputusan skop diambil.

## 1. Visi Faz
- Satu tempat untuk kaji, simulasi dan uji sesuatu sebelum dibuat di dunia sebenar.
- Bermula dengan penyelidikan pasaran, kemudian kejuruteraan, robotik dan seni bina.
- Simulasi bukan sahaja mengenal nombor, graf dan ayat, tetapi juga reka bentuk dan bentuk alatan penyelidikan, fizikal dan digital.
- Saintis muda boleh belajar dan menguji di situ.
- Suatu masa nanti, mungkin robot penjual atau promoter. Sebab itu tingkah laku dan ciri pengguna dikaji dengan teliti, dan data yang luas diperlukan.
- Marketing Tools akan digabungkan dengan kerja keselamatan siber Faz.

## 2. Keadaan sebenar hari ini
- Simulasi: `app/simulasi.py` mengira nombor bisnes sebagai julat (dokumen 2 bahagian 4.13b). Ia belum disambung ke sembang, tidak belajar daripada data dan tidak mengenal reka bentuk atau alatan.
- Industri ialah data yang dibaca satu agent, bukan agent berasingan. Sebelas jabatan ialah bilik dalaman untuk mengurus syarikat.
- Data masih kecil: CSV kos dalam `kb-data/` dan teks dalam `docs/10-kb/`. Jumlah baris mengikut status ada dalam papan status dokumen 1.
- Projek keselamatan siber berasingan. Cara gabungan belum diputuskan.

## 3. Susunan yang dicadangkan (belum diputuskan)
1. Data industri yang boleh dipercayai.
2. Simulasi bisnes yang menggunakan data itu.
3. Kajian tingkah laku pengguna daripada data berkumpulan yang dipersetujui.
4. Simulasi reka bentuk digital.
5. Fizikal dan robotik. Ini perlukan enjin 3D dan fizik, kepakaran setiap bidang dan semakan pakar.

Gabungan dengan keselamatan siber: satukan di peringkat hab, data kekal berasingan.

## 4. Susunan data yang dicadangkan (belum diputuskan)
- Satu fakta satu rekod: industri, kategori, tempat, tempoh data, tarikh sumber, pautan, jenis sumber dan status. Ini sambungan skema `kb-data/README.md`.
- Tiga lapisan diasingkan: sumber mentah (pautan dan tarikh), rekod fakta yang sudah disemak, dan ringkasan. Agent membaca ringkasan atau rekod yang berkaitan sahaja, supaya kos token rendah.
- Fakta lama tidak ditimpa: rekod baharu ditambah dengan tarikhnya, supaya perubahan boleh dikaji.
- Bidang baharu (contoh kejuruteraan) menambah jenis rekod baharu, tidak mengubah yang lama.
- Pangkalan: PostgreSQL dengan pgvector apabila saiz memerlukan. Pemuat teks untuknya ada dalam `kb-loader/` tetapi belum diuji dengan pangkalan sebenar.
- Cabaran utama sekarang ialah mengumpul dan menyemak data, bukan ruang simpanan.

## 5. Had yang kekal
Peraturan tetap dalam `CLAUDE.md` terpakai pada semua bidang: tiada scraping, tiada angka direka, tiada data peribadi orang lain, dan tingkah laku pengguna tidak dikaji sebagai profil individu.
