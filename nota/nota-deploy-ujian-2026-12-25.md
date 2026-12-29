# Nota: deploy ujian (Faz setuju bahagian 1 pada 2026-12-25)

Untuk Faz seorang, bukan pengguna sebenar. Hos: Railway pelan Hobby di Singapura. Emel: Resend.

## Status
- Siap dalam `main`: sandaran dan pemulihan (`app/sandaran.py`), IP pelanggan daripada `X-Real-IP`, had tiga hash kata laluan serentak, henti tertib (SIGTERM), halaman jana kunci (`internal/jana-kunci.html`), kunci pendaftaran kepada satu emel (`emel_sahaja`).
- Siap dalam `main` juga: penghantar emel (`app/emel.py`), pintu mula (`app/mula.py`), `Dockerfile`. Faz membenarkan satu pengecualian peraturan 1 (2026-12-25): `app/emel.py` ke `https://api.resend.com/emails` sahaja, dan ujian `test_rules.py` diketatkan pada masa sama.
- Seterusnya: Faz membuka akaun Railway dan Resend, dipandu satu demi satu.

## Fakta hos (disemak 2026-12-25 pada laman rasmi Railway dan Resend)
- Railway Hobby menyekat SMTP, jadi emel dihantar melalui HTTPS. Sandaran volume tiada pada Hobby.
- `railway.json` tidak lagi diterima untuk projek baharu; `Dockerfile` dikesan sendiri. Wilayah, volume dan semakan kesihatan ditetapkan di papan pemuka.
- Volume dipasang sebagai root; pintu mula menyerahkannya kepada pengguna biasa dan melepaskan kuasa root.
- Resend mewajibkan pengepala User-Agent. Tanpa domain sendiri, `onboarding@resend.dev` hanya sampai kepada emel pemilik akaun Resend.

## Pemboleh ubah (Faz isi sendiri di Railway, tidak pernah dalam chat)
| Nama | Datang daripada |
|---|---|
| `ADMIN_TOKEN`, `MESSAGES_KEY`, `TOTP_KEY` | halaman jana kunci |
| `RESEND_API_KEY` | akaun Resend, kebenaran menghantar sahaja |
| `ANTHROPIC_API_KEY` (pilihan) | akaun Claude Console, dengan had belanja bulanan yang kecil; tanpa kunci ini agent belum menjawab |
| `EMEL_UJIAN` | emel Faz; satu-satunya emel yang boleh mendaftar |
| `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | 15, supaya pelayan sempat berhenti dengan tertib (belum disahkan) |

## Sebelum orang lain masuk
- Dasar Privasi (`web/src/undang.js`) menyebut pangkalan data di Malaysia dan tidak menamakan Resend. Semasa ujian, pangkalan berada di Railway Singapura. Notis mesti sepadan dengan hos sebenar sebelum pendaftaran dibuka.
- Hos pengguna sebenar ialah AWS Malaysia (keputusan 2026-12-24). Kunci Claude boleh diletak di Railway semasa ujian (Faz setuju 2026-12-26, menggantikan keputusan 2026-12-25) kerana hanya emel Faz boleh mendaftar.

## Belum diuji
- Imej Docker sebenar (sesi ini tidak boleh mencapai Docker Hub; kandungannya disimulasi dan pelayan berjalan), Railway sebenar, Resend sebenar, Claude sebenar dan telefon sebenar.
