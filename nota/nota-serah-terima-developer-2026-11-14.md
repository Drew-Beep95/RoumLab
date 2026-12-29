# Nota Serah Terima untuk Developer (Marketing Tools, Roum Sdn Bhd)

Tarikh: 2026-11-14. Ditulis untuk developer yang mungkin membantu Faz (belum pasti). Status semasa projek hanya dalam "Papan status" di awal `docs/01-ringkasan-dan-keputusan.md`; nota ini tidak mengulangnya. Jika bercanggah dengan dokumen 1 hingga 15 (dokumen 14 dan 15 ialah log keputusan), dokumen yang betul.

## 1. Apa ini
Marketing Tools (nama sementara) ialah alat penyelidikan pasaran berasaskan AI untuk SME dan bakal usahawan Malaysia, dalam Bahasa Melayu. Setiap angka ada sumber, tarikh dan status (Bersumber, Anggaran, Lapuk, Tiada data). Fasa 1: percuma, beta tertutup dengan kod jemputan, KL dan Selangor, bajet Claude API USD 100 sebulan. Faz ialah pemilik produk dan tiada latar belakang kod; kod dibina dengan bantuan agent AI dan disemak.

## 2. Keadaan sebenar (jujur)
- Belum boleh dilancarkan kepada pengguna sebenar. Enjin dalaman wujud dan diuji, tetapi model Claude sebenar belum disambung (ujian guna model palsu), tiada skrin awam mobile-first, tiada pendaftaran pengguna sebenar, dan belum ada hos atau domain.
- Yang wujud: enjin soalan dan semakan dalam `app/`, pemuat data dalam `kb-loader/`, data kos CSV dalam `kb-data/` (dua industri), pelayan dashboard dalaman (SQLite) dan bilik kerja dalaman. Peta kod dalam `nota/nota-peta-kod-full-stack-2026-10-23.md`.
- Kemajuan rasmi: sembilan langkah binaan dalam `docs/feature_list.json` (takrif dalam dokumen 9 bahagian 5). Rujuk fail itu untuk status terkini.
- Yang developer boleh ambil: Peringkat B (kunci API, hos, model sebenar, pangkalan data produksi) dan sebahagian Peringkat C (keselamatan lanjutan, ujian penerimaan). Pembahagian dalam `nota/nota-mula-binaan-2026-10-22.md`.

## 3. Cara jalankan dan uji di komputer sendiri
Perlu Python 3 (enjin guna pustaka standard kecuali `cryptography` untuk 2FA dalam `requirements.txt` root, dipasang dengan `pip install -r requirements.txt`; `kb-loader/requirements.txt` untuk pemuat).
```
git clone https://github.com/Drew-Beep95/ProjectGILA.git
git config core.hooksPath .githooks
python3 -m unittest discover -s app/tests -t .
python3 -m unittest discover -s kb-loader/tests
python3 -m app.server        # halaman cuba di 127.0.0.1:8765, bilik kerja di /internal
```
Repo ini peribadi; Faz menjemput anda sebagai collaborator. Pelayan membaca token admin daripada pemboleh ubah persekitaran `ADMIN_TOKEN`.

Semua ujian mesti lulus sebelum commit. Hook pra-commit menjalankannya dan menolak kunci `sk-ant-`.

### Agent kerja dalam repo
Folder `.claude/` (tersembunyi) memegang tiga agent kod (Pembina, Penyemak, Autofix) dan daftar agent. `app/dept_agents.py` menjana definisi 11 jabatan daripada dokumen 12, dan `app/handoff.py` mengendalikan serah tugas antara jabatan dengan model palsu. Hook pra-commit menghalang cabang `agent/*` mengubah `CLAUDE.md`, `.claude/`, `.githooks/`, dokumen 4 dan `test_rules.py`; perubahan itu dibuat pada `main` selepas Penyemak semak dan Faz luluskan. Label Aras 1 hingga 3 dan model mengikut Aras untuk kerja dalaman ada dalam dokumen 12 A.9 (diluluskan 2026-11-17).

## 4. Seni bina sasaran (sudah diputuskan Faz, belum dibina)
- Pangkalan data: PostgreSQL dengan pgvector (dokumen 6 dan 8). SQLite hanya untuk demo.
- Backend Claude API melalui Railway proxy (Singapore); kunci API hanya di pelayan, sebagai pembolehubah persekitaran, tidak pernah dalam kod, log atau frontend.
- Firewall: Cloudflare Free. Had kuota aplikasi dan suis henti kos dalam kod.
- Model: Haiku dan Sonnet mengikut laluan (dokumen 7). Embedding: calon Voyage AI, bersyarat ujian Bahasa Melayu.
- Anggaran kos Fasa 1: kira-kira USD 137 hingga 150 sebulan jumlah (anggaran belum disahkan; harga hos belum disemak). Butiran dokumen 8 bahagian kos.
- Penerima data di luar Malaysia (Anthropic, Railway, Voyage AI) mesti dinyatakan dalam notis privasi.

## 5. Peraturan tetap (wajib; butiran dalam `CLAUDE.md` dan dokumen 4)
1. Tiada scraping platform; sumber hanya laman rasmi, API rasmi, data terbuka atau input pengguna.
2. Tiada angka atau sumber direka; tiada data bermaksud "tiada data".
3. Kata sendiri; atribusi DOSM dan data.gov.my.
4. Bukan nasihat kewangan, pelaburan, undang-undang atau cukai.
5. Data pengguna minimum: emel dan kata laluan (hash sahaja); tiada IC, telefon, nama penuh. Data diasingkan mengikut `user_id`.
6. Data KB baharu wajib disemak penyemak bebas.
7. Jangan padam fail atau data tanpa tanya Faz.
8. Jika permintaan bercanggah dengan peraturan, berhenti dan beritahu Faz.
9. Tiada typo dalam teks yang pengguna nampak, prompt dan dokumen.
Ujian `app/tests/test_rules.py` menguatkuasakan sebahagian; jangan lemahkan ujian.

## 6. Bacaan mengikut urutan
1. `CLAUDE.md` dan "Papan status" dokumen 1.
2. Dokumen 2 (skop Fasa 1), dokumen 6 (seni bina dan data), dokumen 7 (agent, model, prompt), dokumen 8 (kuota, akaun, API, keselamatan, kos), dokumen 9 bahagian 5 (urutan binaan).
3. Dokumen 4 (undang-undang dan privasi) sebelum menyentuh data pengguna.
4. Dokumen 11 (reka bentuk UI/UX awam; reka bentuk sebenar belum dimulakan).

## 7. Perkara belum diputuskan atau ditahan (jangan teruskan tanpa Faz)
- Cara jual dan jejak leads serta pemantau luar ditahan. Harga model disahkan 2026-12-22 (dokumen 8 bahagian 7).
- Hos akhir (AWS ap-southeast-5 untuk pangkalan data, harga belum disemak) dan domain.
- Peguam dan SSM mesti selesai sebelum pelancaran awam; beta kecil dengan kod jemputan lebih ringan tetapi PDPA tetap terpakai.
- Faz sedang menilai permintaan pengguna sebenar; arah produk (dokumen 13) masih draf.

## 8. Apa Faz perlu sediakan untuk developer
- Akses repo (undangan GitHub) dan akaun hos atau langganan yang dipilih.
- Kunci API Claude dan Voyage (simpan sebagai rahsia, bukan dalam repo).
- Keputusan pada perkara dalam bahagian 7 yang menyentuh kerja developer.

## 9. Cara kerja bersama
Satu topik satu cabang, ujian lulus sebelum commit, baca `git diff` penuh, dan commit pada penghujung topik. Agent tidak menggabung ke `main`; Faz atau developer menggabungnya selepas semakan. Cabang yang sudah digabung dipadam, dan setakat 2026-11-17 hanya `main` dan `auto-semakan-2026-11` kekal.
