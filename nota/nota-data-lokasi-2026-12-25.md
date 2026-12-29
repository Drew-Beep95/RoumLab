# Nota: data lokasi, apa yang boleh disalin dan disimpan (2026-12-25)

Faz mahu app tahu di mana ramai orang, belajar peak hour dan happy hour, dan menyimpan data itu seperti app lain. Status: **langkah 1 dan 2 (bahagian 5) dibina dalam halaman contoh 2026-12-25 selepas Faz setuju; `geo-data/penduduk-belanja-2024.csv`. Yang lain belum diputuskan**. Data dan bahagian 1 hingga 3 disemak bebas pada hari yang sama; ini nota penyelidikan, bukan nasihat undang-undang.

## 1. Data tempat yang boleh disalin
| Data | Kawasan paling kecil | Lesen | Had |
|---|---|---|---|
| Penduduk, DOSM (`population_dun`) | 600 DUN | CC BY 4.0 | Halaman menulis 2020 hingga 2022, tetapi failnya sehingga 2024; Kuala Lumpur, Putrajaya dan Labuan tiada DUN |
| Penduduk, DOSM (`population_parlimen`) | 222 parlimen | CC BY 4.0 | Fail sehingga 2024; mengisi jurang tiga wilayah itu |
| Penduduk, DOSM (`population_district`) | 160 daerah, 166 mulai 2025 | CC BY 4.0 | 2020 hingga 2026 |
| Pendapatan dan belanja isi rumah, DOSM (`hh_income_dun`, `hh_expenditure_dun`) | DUN | CC BY 4.0 | 2019, 2022 dan 2024 sahaja; purata daripada tinjauan |
| Peta kepadatan penduduk, Meta (HDX) | Petak kecil | Creative Commons Attribution | 2019 pada halaman, 2020 pada nama fail |

Semua ini menunjukkan di mana orang **tinggal**, bukan berapa orang yang **lalu** pada satu jam. Peak hour tidak ada di sini.

## 2. Cara app lain menyimpan lokasi
| App | Cara | Sumber |
|---|---|---|
| Google Timeline | Dimatikan pada asalnya; pengguna sendiri menghidupkannya. Google mengumumkan pada Disember 2023 bahawa ia dipindah ke telefon pengguna dan padam automatik asal ialah tiga bulan. Masa sibuk dibuat daripada lokasi tanpa nama, dan lawatan ke tempat sensitif dipadam awal | support.google.com/maps/answer/10077010; blog.google, 12 Disember 2023 |
| Grab Malaysia | Lokasi tepat perlu kebenaran; disimpan selagi perlu, kemudian dipadam, dijadikan tanpa nama atau disekat aksesnya, dengan pengecualian undang-undang dan keselamatan; pengguna boleh minta salinan dan pemadaman | grab.com/my, notis berkuat kuasa 8 Oktober 2025 |
| X-Mode dan Gravy Analytics (penjual data lokasi) | Dikenakan tindakan FTC Amerika kerana menjual lokasi sensitif tanpa persetujuan yang jelas; kedua-duanya disuruh memadam data lama, kecuali ada persetujuan atau data dijadikan tidak sensitif | ftc.gov, Januari dan Disember 2024 |

Kesimpulan: Google dan Grab memang menyimpan, tetapi dengan kebenaran, tempoh dan cara memadam.

## 3. Undang-undang Malaysia
Pindaan PDPA 2024 menaikkan denda melanggar prinsip data kepada sehingga RM1 juta, penjara sehingga tiga tahun, atau kedua-duanya, berkuat kuasa 1 April 2025, dan mewajibkan laporan kebocoran mulai 1 Jun 2025 (Tay & Partners di legal500.com; iapp.org). Peguam perlu mengesahkan cara ia terpakai kepada kita.

## 4. Tiga jenis data, tiga layanan
| Jenis | Contoh | Cadangan |
|---|---|---|
| Data tempat | Penduduk DUN, belanja, pesaing | Salin dan simpan; tulis sumber dan tarikh |
| Kiraan tanpa orang | "Tapak A, Jumaat 8 malam, 64 orang lalu" | Simpan dan belajar daripadanya. Milik pengguna itu; dikongsi hanya jika dia setuju |
| Jejak seseorang | "Pengguna X di sini 8 malam, kemudian di sana 10 malam" | Tidak dikumpul. Ia tidak diperlukan untuk peak hour, dan peraturan 5 tidak membenarkannya |

Peak hour ialah jam dengan kiraan tertinggi. Happy hour ialah cadangan promosi pada jam sunyi, bukan data.
Cadangan had (Andaian): satu malam belum cukup, tunjuk peak hour hanya selepas tiga kiraan pada jam yang sama, dan peta kongsi hanya memaparkan tapak yang dikira oleh sekurang-kurangnya lima pengguna.

## 5. Cadangan susunan
1. Salin penduduk dan belanja DOSM, dengan penyemak bebas (peraturan 6).
2. Soalan "Di mana?" memakai data itu.
3. Alat kira orang dengan tekan telefon: peak hour tapak pengguna sendiri.
4. Peta kongsi, selepas ada pengguna, persetujuan dan semakan peguam.

## 6. Cuaca (soalan Faz 2026-12-25, belum diputuskan dan belum dibina)
| Data | Guna | Had |
|---|---|---|
| Ramalan MET Malaysia melalui API data.gov.my (`/weather/forecast`), CC BY 4.0, dikemas kini setiap hari | Minggu ini: kurangkan masakan atau tukar hari bila hujan diramal | Tujuh hari sahaja; ada peringkat negeri, daerah dan bandar |
| Bilangan hari hujan setahun mengikut stesen, 2000 hingga 2021 (archive.data.gov.my, sumber MET Malaysia) | Simulasi 90 hari: corak hujan ikut kawasan | Setahun sahaja, bukan ikut bulan; lesen dan isi fail belum disemak |

Sekarang simulasi memakai corak hujan Subang untuk semua tempat. Ramalan tujuh hari tidak boleh mengisi 90 hari, jadi kedua-dua data itu mempunyai kerja berlainan. API ini ialah API rasmi, tetapi `app/` hanya dibenarkan menghubungi Resend (peraturan 1), jadi Faz perlu meluluskan satu pengecualian lagi.
Sumber: developer.data.gov.my/realtime-api/weather, dibuka 2026-12-25.
