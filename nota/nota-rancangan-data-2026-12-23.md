# Nota: rancangan jadual, endpoint dan urutan binaan (2026-12-23)

Status: cadangan untuk disahkan Faz. Tiada kod dibina daripada nota ini lagi. Ia menyatukan keputusan 2026-12-23 dalam dokumen 16: satu jenis akaun, peraturan 5 dilonggarkan, susun atur skrin, folder, Hasil, Laporan dari blok, pautan kongsi, agent mengenal pengguna, tajuk disulitkan dan React dengan Tailwind. Selepas Faz sahkan, butiran masuk dokumen 8 (jika ruang ada; dokumen 8 hampir 60 KB) dan nota ini kekal sebagai rujukan.

## 1. Jadual baharu dan perubahan

Semua teks bebas disulitkan dengan `MESSAGES_KEY` (`app/sulit.py`). Setiap pertanyaan ditapis `user_id` pada lapisan data, dan ruangan, folder, Hasil, laporan atau catatan milik orang lain memberi 403.

| Jadual | Medan penting | Nota |
|---|---|---|
| `rooms` (ubah) | `title` disulitkan, `pinned` (0 atau 1), `project_id` (kosong dibenarkan) | Tajuk lama disulitkan semasa migrasi; carian tajuk di pelayan pada ruangan pengguna sendiri |
| `projects` | `id`, `user_id`, `name` (disulitkan), `created_at`, `updated_at` | Folder; tidak mengubah kuota ruangan |
| `saved_results` | `id`, `user_id`, `project_id`, `room_id`, `message_id`, `kind` (jadual, kiraan, perbandingan, jawapan), `title` (disulitkan), `body_json` (disulitkan; angka kekal dengan nilai, sumber, tarikh dan status), `created_at` | Hasil; angka tidak diubah (peraturan 2) |
| `reports` | `id`, `user_id`, `project_id`, `title` (disulitkan), `blocks_json` (disulitkan, senarai blok dan teks), `model_used`, `created_at` | Laporan dari blok (dokumen 7); satu panggilan Sonnet, dikira 1 ruangan |
| `report_shares` | `id`, `report_id`, `user_id`, `token_hash` (SHA-256), `created_at`, `expires_at`, `revoked_at` | Token mentah dipaparkan sekali sahaja; tiada IP atau emel disimpan |
| `business_profiles` (tambah medan) | `purpose`, `entity_type`, `ssm_number` (disulitkan, tidak disahkan), `sales_type`, `products` (disulitkan), `goals` (disulitkan) | Medan lama kekal (industri, negeri, daerah, saluran, sasaran, tempoh berniaga) |
| `agent_notes` | `id`, `user_id`, `room_id` (kosong dibenarkan), `text` (disulitkan), `source` (pengguna_sebut atau pengguna_isi), `created_at`, `updated_at` | Catatan agent; pengguna boleh lihat, ubah, padam |
| `consents` (tambah) | `agent_memory` (benar atau palsu), `given_at`, `withdrawn_at` | Pilihan Ingat atau Jangan ingat |

Padam ruangan, folder atau akaun membuang baris berkaitan (Hasil, laporan, pautan kongsi dan catatan) dan pautan kongsi serta-merta tidak sah.

## 2. Endpoint (semua perlu sesi kecuali yang dinyatakan)

- **Akaun:** `POST /api/register`, `GET /api/verify`, `POST /api/login`, `POST /api/logout`, `POST /api/password/forgot`, `POST /api/password/reset`, `POST /api/2fa/setup`, `POST /api/2fa/enable`, `POST /api/2fa/disable`, `DELETE /api/account`, `GET /api/quota`.
- **Ruangan:** `GET /api/rooms?q=`, `POST /api/rooms`, `GET /api/rooms/{id}`, `PATCH /api/rooms/{id}` (tajuk, semat, folder), `DELETE /api/rooms/{id}`, `POST /api/rooms/{id}/messages`, `POST /api/rooms/{id}/close`.
- **Folder dan Hasil:** `GET` dan `POST /api/projects`, `GET`, `PATCH` dan `DELETE /api/projects/{id}`, `POST /api/results` (daripada `message_id`), `GET /api/projects/{id}/results`, `DELETE /api/results/{id}`.
- **Laporan:** `POST /api/projects/{id}/reports`, `GET /api/reports`, `GET /api/reports/{id}`, `GET /api/reports/{id}/export?format=pdf|txt`, `DELETE /api/reports/{id}`.
- **Pautan kongsi:** `POST /api/reports/{id}/share` (pulang pautan sekali), `DELETE /api/reports/{id}/share` (batal), dan `GET /r/{token}` yang awam, baca sahaja, tanpa kuki, `noindex`, dihadkan kadar.
- **Profil dan agent:** `GET` dan `PUT /api/account/business`, `GET`, `PATCH` dan `DELETE /api/agent-notes`, `PUT /api/account/memory` (Ingat atau Jangan ingat), `GET /api/reminders` (perbincangan belum habis untuk skrin pembuka).

Kini `app/server.py` hanya ada titik akhir admin, GPS dan kiraan; semua di atas belum wujud.

## 3. Urutan binaan (satu peringkat, ujian, semakan, baru peringkat seterusnya)

1. **Asas pelayan:** daftar, pengesahan, log masuk, 2FA, ruangan, mesej, kuota, disambung kepada modul sedia ada (`auth`, `access`, `channel`, `quota`). Ujian pengasingan (403) dan penyulitan tajuk.
2. **Profil dan agent mengenal pengguna:** medan profil baharu, soalan tujuan, persetujuan Ingat, catatan agent dan skrin "Apa yang agent tahu tentang saya".
3. **Folder, semat, carian tajuk dan Hasil.**
4. **Laporan dari blok, eksport dan pautan kongsi** (pautan dibuka kepada pengguna selepas semakan peguam; dokumen 4 soalan 2 dan 17).
5. **Skrin React dan Tailwind** mengikut peringkat di atas, selepas semakan pustaka (dokumen 8 bahagian 5.8b), dengan rupa daripada Artifact yang Faz sahkan.

Setiap peringkat: ujian baharu, Penyemak bebas atas diff, tiada skrin yang menyambung kepada endpoint yang belum wujud.

## 4. Andaian belum disahkan Faz (mudah diundur)

- Pautan kongsi tamat 30 hari selepas dicipta dan boleh dibatalkan bila-bila masa.
- Paling banyak 50 Hasil dan 20 laporan bagi setiap folder, dan 20 folder bagi setiap pengguna.
- Kos laporan kira-kira USD 0.07 (dokumen 7) belum diukur.
- Peringatan perbincangan belum habis hanya dalam app; emel atau notifikasi menunggu penghantar emel dan tugas berjadual.
