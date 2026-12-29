# Nota: makmal uji bisnes (perbincangan 2026-12-25, belum diputuskan)

Sambungan bahagian "Makmal uji bisnes sebelum duit keluar" dalam `nota/nota-rujukan-idea-2026-10-22.md`. Tiada kod dibina. Kad 10 ciri yang sudah disemak bebas ada dalam `nota/nota-ciri-makmal-2026-12-25.md`; baris Inisiatif, Personaliti dan Pembelian semula di bawah belum disemak bebas.

## Arah yang Faz nyatakan
- Data harga bersumber ialah perkara biasa; aplikasi perlu lebih kuat.
- Gabungkan perangai peniaga dengan kejutan. Pelanggan rawak, kerana peniaga belum mengenal pelanggannya.
- Visi: semua industri, pengguna baharu, sole dan enterprise, dengan berjuta ujian yang disokong ciri, tingkah laku dan kebarangkalian yang dikaji.
- Dipersetujui: garis berhenti ditetapkan sebelum mula, dan semakan mingguan tiga angka (jualan, kos, baki tunai).

## Reka bentuk yang dicadangkan
- Tiga lapisan: peniaga (modal, perangai), pelanggan (rawak, tersembunyi), dunia (kejutan). Dikira kod hari demi hari, bukan AI berlakon.
- Lima corak duit bagi 12 industri: barang cepat rosak, jual stok, jual masa, projek, buat pukal. Saiz ditambah sebagai blok; enterprise terakhir.
- Simpan corak, bukan kes: 10 ciri dengan 4 tahap memberi 1,048,576 gabungan.
- Setiap kebarangkalian ada kad: nilai atau julat, sumber, tarikh, negara dan status.
- Enjin mencari perkara tidak pasti yang paling mengubah keputusan, kemudian mencadangkan ujian sebenar yang paling murah untuk menjawabnya.

## Bukti yang dijumpai
| Bahagian | Dapatan | Sumber |
|---|---|---|
| Cara urus | 26 soalan tentang pemasaran, stok, rekod dan kewangan di tujuh negara; amalan lebih baik meramalkan kadar bertahan lebih tinggi | McKenzie dan Woodruff, nber.org/papers/w21505 |
| Inisiatif | Latihan inisiatif menaikkan untung 30% berbanding kumpulan kawalan (Togo, 1,500 peniaga) | Campos dan rakan, Science 2017 |
| Terlalu yakin | 62% usahawan melebihkan ramalan jualan tahun pertama (Cassar 2010, dipetik Nesta) | media.nesta.org.uk |
| Personaliti | Bukti lemah atau bercampur, jadi guna tingkah laku dan bukan jenis personaliti | emerald.com/neje 23/1 |
| Pembelian semula | Taburan binomial negatif (NBD) menerangkan kekerapan beli | Ehrenberg; openresearch.lsbu.ac.uk |
| Kadar bertahan Malaysia | 72.5% selepas lima tahun (kohort 2020 hingga 2025), dipetik daripada DOSM oleh listing.my | DOSM Business Demography |

## Had yang ditemui
- Statistik DOSM itu meliputi syarikat berdaftar dengan SSM di bawah Akta Syarikat, jadi kita anggap gerai dan milikan tunggal tidak termasuk.
- Data tingkah laku peniaga kecil Malaysia ada, tetapi sampelnya kecil dan setempat (kad 1 hingga 3); data pelanggan Malaysia juga ada (kad Tambahan), kecuali kadar datang semula.
- Model dengan terlalu banyak ciri membesarkan silap kecil. Mula dengan 10 ciri sahaja.
- Data gerai pasar malam kita tidak cukup: sewa tapak, peralatan, bekas dan jualan semuanya Tiada data. Trak makanan sewa lebih lengkap untuk contoh pertama, walaupun kebanyakannya Anggaran.
