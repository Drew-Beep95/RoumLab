# Nota: Sumber sempadan daerah untuk GPS (semakan 2026-12-21)

Atas persetujuan Faz (pilihan 1, 2026-12-21). Soalan: dari mana datang poligon sempadan 160 daerah supaya butang "guna lokasi saya" boleh menukar koordinat kepada daerah, dan apa lesennya. Ini nota penyelidikan, bukan nasihat undang-undang. Bahagian Calon datang daripada halaman yang dibaca melalui carian dan WebFetch. Bahagian Hasil padanan datang daripada dua fail yang dimuat turun selepas Faz membenarkan hos (fail geoBoundaries kini dalam `geo-data/`; CSV DOSM asal 24 MB kekal di luar repo dan hanya senarai 166 daerah disimpan dalam `geo-data/daerah-dosm.csv`). Status angka dan lesen bagi calon sempadan ialah Anggaran kerana tiada satu pun daripada agensi Malaysia yang memiliki data itu.

## Calon
| Calon | Lesen | Daerah | Tahun data | Catatan | Status |
|---|---|---|---|---|---|
| geoBoundaries gbOpen, Malaysia ADM2 | CC BY 3.0 mengikut metadata geoBoundaries; terma rujukannya (citypopulation.de) tidak dapat dibuka kerana laman itu menolak robot | 160 | 2020 (sumber dikemas kini Mei 2023, binaan Nov 2026) | Sumber asal ialah citypopulation.de, sebuah laman swasta, bukan agensi Malaysia. Bilangan 160 sama dengan bilangan daerah DOSM | Anggaran |
| HDX, Malaysia Subnational Administrative Boundaries (UNHCR, penyumbang OCHA ROAP) | CC BY untuk Organisasi Antara Kerajaan (nama pada halaman HDX); tiada format sitasi dinyatakan | Tidak dinyatakan | Fail ditanda 2021-02-11, halaman diubah 2023-04-04 | Medan kaedah dan komen kosong; bilangan daerah dan padanan dengan DOSM tidak diketahui | Anggaran |
| GeoJSON komuniti (nullifye dan fork mptwaktusolat) | Tiada lesen dinyatakan | Tidak dinyatakan | Tidak diketahui | Sebahagian poligon dilukis tangan daripada peta Wikipedia; tidak boleh dipakai tanpa lesen | Tidak boleh dipakai |
| JUPEM Global Map 2013 (salinan perpustakaan universiti) | Hak guna tidak dilihat | Tidak dinyatakan | 2013 | Berasaskan peta 1:25 000. Laman Pusat Geospatial Negara menyenaraikan Perintah Yuran (data ukur dan pemetaan, 2010), jadi pengeluaran semula data JUPEM mungkin berbayar; belum disahkan | Belum disahkan |
| GeoPostcodes | Komersial berbayar | Tidak dinyatakan | Tidak dinyatakan | Bercanggah dengan keputusan tanpa data berbayar (2026-09-30) | Ditolak |

Tiada set poligon sempadan daerah rasmi dengan lesen terbuka ditemui pada OpenDOSM atau data.gov.my dalam carian ini (satu laman direktori berkata data.gov.my ada GeoJSON, tetapi tidak disahkan untuk daerah). Status: Tiada data.

## Hasil padanan nama dengan DOSM (fail dimuat turun 2026-12-21)
Fail: geoBoundaries MYS ADM2 versi ringkas (GeoJSON, 1.1 MB) dan CSV `population_district` OpenDOSM (451,668 baris, 2020 hingga 2026, Bersumber daripada DOSM).
- **DOSM:** 160 daerah bagi 2020 hingga 2024, tetapi 166 daerah bagi 2025 dan 2026 (enam baharu: Membakut di Sabah; Gedong, Lingga, Pantu, Sebuyau dan Siburan di Sarawak). Angka 160 dalam dokumen kita sah bagi 2020 hingga 2024 sahaja.
- **geoBoundaries:** 159 ciri dalam fail ringkas, walaupun metadata API menyebut 160 (fail penuh belum diperiksa). 154 nama sepadan terus dengan DOSM selepas normalisasi.
- **Nama berbeza (5):** Kuala Lumpur (DOSM: W.P. Kuala Lumpur), Labuan (W.P. Labuan), Kulaijaya (DOSM: Kulai), Ledang (DOSM: Tangkak) dan Nabawan / Persiangan (DOSM: Nabawan). Kemungkinan besar daerah yang sama dengan nama lama atau panjang, tetapi geometri belum dibanding dan ini belum disahkan.
- **Tiada dalam geoBoundaries (7):** W.P. Putrajaya dan enam daerah baharu 2025 di atas. Titik di kawasan itu akan jatuh ke daerah jiran atau tiada padanan, jadi perlu peraturan jatuh balik (contoh paparkan negeri sahaja).
- Jadi 159 daripada 166 daerah DOSM 2026 ada padanan nama (154 tepat, 5 dengan nama berbeza). Kualiti geometri (pantai, pulau, sempadan negeri) belum diuji.

## Belum disahkan
- Lesen sebenar citypopulation.de bagi sempadan itu (terma tidak boleh dibuka dalam sesi ini); geoBoundaries sendiri menyatakan CC BY 4.0 secara umum tetapi CC BY 3.0 bagi Malaysia, jadi pernyataan atribusi mesti ikut metadata negara itu.
- Ketepatan di pantai, pulau dan sempadan negeri, dan koordinat di luar Malaysia.

## Keputusan Faz (2026-12-21, "Setuju 1")
Guna geoBoundaries sebagai sumber sempadan, dengan langkah "sahkan daerah anda" (pengguna boleh betulkan daripada senarai) dan jatuh balik ke negeri bagi tujuh daerah yang tiada poligon (W.P. Putrajaya dan enam daerah baharu 2025). Dibina 2026-12-21 selepas Faz mengesahkan senarai ("Setuju 1"): `app/lokasi.py`, `geo-data/` dan `app/tests/test_lokasi.py` (23 ujian). Belum ada titik akhir API, skrin atau teks persetujuan PDPA bagi lokasi.

## Cadangan reka bentuk (dilaksanakan dalam modul, kecuali persetujuan PDPA)
- Padanan titik ke daerah dibuat di pelayan kita dengan fail sempadan tempatan (pustaka standard Python), tanpa panggilan ke perkhidmatan luar.
- Koordinat tidak disimpan; hanya nama daerah dipakai dalam ruangan. Pengguna sentiasa boleh membetulkan daerah daripada senarai.
- Persetujuan PDPA dan notis ringkas dipaparkan sebelum pelayar meminta lokasi. Sama ada koordinat yang dihantar sementara ke pelayan ialah data peribadi ialah soalan peguam 29 dalam dokumen 4, tempat draf teks persetujuan lokasi dan syarat teknikalnya juga ditulis (2026-12-21).

## Sumber
- geoBoundaries API, MYS ADM2: https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM2/
- HDX, Malaysia Subnational Administrative Boundaries: https://data.humdata.org/dataset/malaysia-administrative-level-0-2-boundaries
- Repositori GeoJSON komuniti: https://github.com/mptwaktusolat/malaysia.geojson
- OpenDOSM, penduduk mengikut daerah (160 daerah): https://open.dosm.gov.my/data-catalogue/population_district
- Pusat Geospatial Negara (Perintah Yuran): https://www.nres.gov.my/en-my/Core/Geospatial/Pages/default.aspx
