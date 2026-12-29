# ProjectGILA

Alat kajian pasaran AI untuk SME Malaysia. Nama produk ialah RoumLab (dipilih 2026-12-23, semakan cap dagang belum dibuat); "Marketing Tools" ialah nama kerja projek. Satu calon nama (Mark.mart) disebut sekali dan belum disemak (log dokumen 15).

## Isi
- `docs/` : dokumen 1 hingga 16 (strategi, keputusan, pengguna dan skop, harga, undang-undang, pelan fasa 2 dan 3, spesifikasi teknikal, ujian, pangkalan pengetahuan, reka bentuk UI/UX, tugas jabatan dalaman, asas produk, log keputusan dan arkibnya). Mulakan dengan `01-ringkasan-dan-keputusan.md`.
- `app/` : enjin market research (carian KB dan data kos, aliran soalan, perbandingan bahagian demi bahagian dalam sembang) tanpa model, serta skrip bina halaman awam dan bilik kerja. Lihat `app/README.md`.
- `internal/` : `command-room.html`, bilik kerja dalaman syarikat (fail super agent yang dipakai semula, dijana dengan `python3 -m app.build_command_room`).
- `web/` : skrin pengguna (React dan Tailwind), dihidang oleh `app/server.py`. Lihat `app/README.md`.
- `kb-data/` : jadual data kos CSV, satu folder bagi setiap industri (`fnb/`, `fesyen/`); satu baris bagi setiap item, ada sumber, tarikh dan status. Enjin `app/` membacanya terus; `kb-loader` Laluan 2 memuatkannya ke pangkalan demo SQLite. Lihat `kb-data/README.md`.
- `kb-loader/` : skrip pemuat pangkalan pengetahuan (dokumen 10) ke PostgreSQL + pgvector. Lihat `kb-loader/README.md`.
- `skill/` : skill kerja untuk agent, satu folder bagi setiap kerja. Yang pertama ialah `skill/poster-makanan/SKILL.md`; belum disambung kepada web app.

## Status
Status semasa ada dalam "Papan status" di awal `docs/01-ringkasan-dan-keputusan.md`. Jangan simpan status di sini supaya tidak basi.
