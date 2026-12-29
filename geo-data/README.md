# geo-data: sempadan daerah untuk GPS

Data untuk menukar koordinat kepada daerah (`app/lokasi.py`). Keputusan Faz 2026-12-21; sebab dan semakan sumber dalam `nota/nota-sempadan-gps-2026-12-21.md`.

## Fail
| Fail | Isi | Sumber dan lesen |
|---|---|---|
| `geoBoundaries-MYS-ADM2_simplified.geojson` | 159 poligon daerah (ADM2, versi ringkas, 1.1 MB), tidak diubah | geoBoundaries gbOpen, Malaysia ADM2. Tahun diwakili 2020, sumber dikemas kini Mei 2023, binaan Nov 2026. Sumber asal data: citypopulation.de. Lesen: Creative Commons Attribution 3.0 mengikut metadata geoBoundaries (rantaian terma citypopulation.de belum disahkan; lamannya menolak robot). Muat turun 2026-12-21 daripada `www.geoboundaries.org` |
| `daerah-dosm.csv` | 166 daerah DOSM: negeri, daerah, tahun mula, nama poligon, jenis padanan | Senarai daerah daripada CSV `population_district` OpenDOSM (storage.dosm.gov.my), Bersumber. Lajur `nama_poligon` dan `padanan` dibuat oleh kita (nama sama selepas normalisasi, lima alias, tujuh tiada poligon) |
| `penduduk-belanja-2024.csv` | 613 kawasan: 600 DUN, dan 13 parlimen di tiga Wilayah Persekutuan yang tiada DUN. Penduduk (orang) dan purata belanja isi rumah sebulan (RM, nominal), kedua-duanya tahun 2024 | OpenDOSM, `population_dun`, `population_parlimen`, `hh_expenditure_dun` dan `hh_expenditure_parlimen` (storage.dosm.gov.my), Rasmi, Bersumber, CC BY 4.0. Muat turun 2026-12-25. Penduduk 2024 ialah anggaran pertengahan tahun DOSM, bukan banci, tepat kepada 100 orang terdekat; halamannya masih menulis 2020 hingga 2022 tetapi failnya ada 2024. Belanja ialah purata kasar isi rumah daripada tinjauan HIES. Nama ikut fail penduduk. Disemak bebas 2026-12-25: 613 baris sama dengan sumber |

## Atribusi (mesti dipaparkan bila sempadan ini digunakan)
- Sempadan daerah: geoBoundaries (Runfola, D. et al. 2020, geoBoundaries: A global database of political administrative boundaries, PLOS ONE 15(4): e0231866), data asal citypopulation.de, lesen CC BY 3.0.
- Senarai daerah dan negeri, penduduk dan belanja isi rumah: Data source: Department of Statistics Malaysia. Kita tidak mendakwa DOSM menyokong analisis atau padanan kita.

## Had yang diketahui
- Sempadan mewakili tahun 2020, jadi tujuh daerah tiada poligon: W.P. Putrajaya dan enam daerah baharu 2025 (Membakut, Gedong, Lingga, Pantu, Sebuyau, Siburan). Titik di kawasan itu jatuh ke daerah jiran (contoh titik Putrajaya jatuh dalam Sepang), jadi hasil GPS sentiasa perlu disahkan pengguna.
- Lima nama berbeza dipadankan sebagai alias (Kuala Lumpur, Labuan, Kulaijaya ke Kulai, Ledang ke Tangkak, Nabawan / Persiangan ke Nabawan). Padanan ini nama sahaja dan belum disahkan geometri.
- Versi ringkas: sempadan dilicinkan, jadi titik tepat di pantai atau garis sempadan boleh tersasar.
- Sumber ini bukan agensi Malaysia dan tiada set sempadan rasmi berlesen terbuka ditemui (Tiada data).

## Integriti
SHA-256 fail GeoJSON (diuji oleh `app/tests/test_lokasi.py`): `fba4e24c997582ab1ccf5a45df3d2004519c83a5d4c77ef7af27e6e86749d365`
