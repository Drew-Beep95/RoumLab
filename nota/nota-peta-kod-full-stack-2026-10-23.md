# Nota Peta Kod dan Gambaran Full Stack

Tarikh: 2026-10-23. Ditulis atas permintaan Faz (belajar asas sambil membina). Ini nota belajar, bukan keputusan. Ringkasan modul diambil daripada ayat pembuka setiap fail dan susunan dalam `app/channel.py`; jika bercanggah, fail kod dan dokumen 6, 7 dan 9 yang betul. Status semasa hanya dalam "Papan status" dokumen 1.

## Bayangkan restoran
- Kod ialah dapur dengan resipi tetap: kerjanya sama setiap kali dan boleh diuji.
- Model (Claude) ialah chef tetamu: pandai menulis dan berfikir, tetapi boleh tersilap.
- Dalam sistem ini, kod mengawal model. Angka, label status, kuota dan disclaimer datang daripada kod; model hanya menulis ayat di bawah kawalan itu.
- Belum ada model sebenar disambung. Dalam ujian, model diganti model palsu.

## Perjalanan satu soalan (`app/channel.py`)
1. Kuota dan kos disemak (`gate`, `quota`, `cost`, `limits`).
2. Safety menapis input (`safety`).
3. Orchestrator menentukan laluan A (ringkas), laluan B (analisis), di luar skop atau ditolak (`orchestrator`).
4. Data Agent mencari data dalam KB dan jadual CSV (`data_agent`, `search`, `kbdata`, `kb`); kod sahaja.
5. Pengiraan khas bila perlu: unjuran (`projection`) dan perbandingan dua industri (`industry_compare`).
6. Jawapan ditulis (`answer_a` atau `analysis_b`, dengan gaya daripada `style`).
7. Semakan output dan Validation (`validation`); kod menyemak angka dan dakwaan.
8. Disclaimer (`disclaimer`) dan Bukti Jawapan (`evidence`): setiap angka ada `record_id`, sumber dan tarikh.
9. Kegagalan menjadi mesej manusiawi melalui `error_handler`, bukan ralat mentah.

## Kumpulan fail dalam `app/`
- Pagar dan kawalan: `safety`, `access`, `quota`, `cost`, `limits`, `gate`.
- Pengguna: `db`, `auth`.
- Data: `kb`, `kbdata`, `search`, `record`, `context`, `flow`.
- Pengiraan: `projection`, `industry_compare`.
- Menulis dan menyemak jawapan: `answer_a`, `analysis_b`, `style`, `validation`, `evidence`, `disclaimer`.
- Bilik kerja dalaman: `server`, `build_command_room`, `build_page`, `portal`, `health_check`, `ringkas`, `dept_agents`, `metrics`.

## Folder lain
`docs/` (dokumen 1 hingga 12, sumber kebenaran), `app/tests/` dan `kb-loader/tests/` (ujian), `kb-data/` (jadual kos CSV), `kb-loader/` (muat data ke pangkalan), `internal/command-room.html` (bilik kerja), `nota/` (nota rujukan), `.claude/agents/` (Pembina, Penyemak, Autofix) dan `.githooks/pre-commit` (menjalankan ujian sebelum commit). Folder `out/` dijana dan tidak masuk git.

## Gambaran full stack: apa yang ada dan apa yang belum
Peta di atas hanya meliputi bahagian enjin (backend). Sistem lengkap ada beberapa lapisan. Lajur status ialah gambaran 2026-10-23; rujuk papan status dokumen 1 untuk keadaan semasa.

| Lapisan | Maksudnya | Rujukan | Status 2026-10-23 |
|---|---|---|---|
| Antara muka (frontend) | skrin yang pengguna nampak, web mobile-first | dokumen 11, langkah 8 | belum dibina; hanya halaman cuba dan bilik kerja dalaman |
| Enjin (backend) | logik soalan, kuota, kos, semakan | `app/`, dokumen 7, langkah 3 hingga 5 | dibina dengan model palsu, kekal separa |
| Akaun | pendaftaran, log masuk, profil, persetujuan | dokumen 8, langkah 1 dan 6 | asas dalaman sahaja; pendaftaran belum |
| Pangkalan data | simpan pengguna, ruangan, data | dokumen 6 dan 8 | SQLite untuk demo; PostgreSQL dengan pgvector belum disahkan |
| Data KB | isi yang dijawab sistem | dokumen 10, `kb-data/`, langkah 2 | 2 daripada 11 industri; data DOSM belum dimuat |
| Model AI | Claude Haiku dan Sonnet menulis jawapan | dokumen 7 dan 8 | belum disambung; Peringkat B |
| Hos dan deploy | pelayan, domain, CDN | dokumen 8 | belum; Peringkat B |
| Keselamatan lanjutan | WAF, had kadar, red-team | langkah 7 | belum; Peringkat C |
| Undang-undang dan privasi | notis, terma, semakan peguam | dokumen 4 | peguam diperlukan sebelum pelancaran awam |
| Ujian penerimaan dan beta | uji dengan pengguna sebenar | langkah 9 | belum; Peringkat C |

Sistem dikira lengkap bila sembilan langkah dalam `docs/feature_list.json` lulus kriteria ujinya dan beta tertutup berjalan (dokumen 1 bahagian 2.3, "Ukuran kemajuan"). Peringkat A ialah kerja tanpa akaun luar; Peringkat B memerlukan kunci dan akaun yang Faz sediakan; Peringkat C ialah langkah 7 dan 9 serta beta.

## Tiga asas untuk menilai
1. Kod lawan model: tanya "bahagian ini kod atau model?" Kod boleh diuji; model boleh tersilap, jadi dipagar.
2. Ujian: satu soalan kepada kod, contohnya "jika pengguna B minta data pengguna A, adakah ditolak?" Ujian hijau tidak membuktikan soalan yang ditanya sudah betul.
3. Cabang dan commit: commit ialah titik simpan; cabang ialah salinan untuk mencuba tanpa mengganggu `main`; Faz memutuskan bila gabung.

## Soalan yang berguna sebelum setuju
- Perubahan ini kod atau model, dan apa berlaku jika ia silap?
- Ada ujian, dan adakah ia menguji kes yang boleh gagal?
- Ia menyentuh peraturan tetap 1 hingga 9, data pengguna, kos atau `main`?
