# Nota Perbincangan: Token, Lejar dan Idea Penambahbaikan

Tarikh: 2026-10-11. Sumber: perbincangan Faz dan Claude. Ini nota rujukan, bukan dokumen keputusan. Dokumen 1 dikemas kini dengan log dan perkara terbuka sahaja.

## 1. Keputusan yang Faz setuju
- Token yang dimaksudkan ialah token kredit dalam aplikasi (unit kita sendiri, pengguna beli). Bukan model AI sendiri, bukan kripto.
- Lejar token ditangguh ke Fasa 2.
- Fasa 1 guna jadual sedia ada sahaja, tiada lejar baharu.
- Kekal RAG biasa dengan tapisan metadata untuk Fasa 1 (Graph RAG dinilai semula hanya jika log soalan tak terjawab menunjukkan soalan berantai sering gagal).

## 2. Token kredit dalam aplikasi (Fasa 2)
- Baki token ialah nombor dalam pangkalan data kita, bukan aset yang berpindah. Wang pengguna masuk melalui gerbang pembayaran; kos Claude API dibayar kepada Anthropic dalam USD. Beza harga ialah margin.
- Unit token: cadangan Claude ialah ikut nombor token Claude sebenar (input dan output) ditukar kepada unit kita melalui kadar dalam konfigurasi. Belum diputuskan Faz.
- Token hanya untuk guna dalam aplikasi, tidak boleh dipindah milik atau ditebus jadi wang.
- Kadar tukaran (berapa token untuk satu soalan Haiku atau Sonnet) ditetapkan selepas kos sebenar diukur.

## 3. Fasa 1: yang sudah ada dalam dokumen 8
- `messages` simpan `input_tokens` dan `output_tokens`; `rooms` simpan `tokens_used`; `daily_costs` simpan kos harian; kaunter kuota dalam Redis.
- Pengguna hanya nampak ruangan dan peratus, bukan token (keputusan 2026-10-02). Token kredit untuk dibeli akan mengubah ini, jadi keputusan itu mesti dibuka semula untuk Fasa 2.

## 4. Reka bentuk lejar Fasa 2 (cadangan)
- Dua jadual: `token_account` (baki) dan `token_ledger` (catatan tambah sahaja).
- Jenis catatan: grant, purchase, usage, refund, expiry.
- Lajur lejar: user_id, type, amount, balance_after, model, input_tokens, output_tokens, cost_usd_est, request_id, created_at, prev_hash, row_hash.
- Peraturan: tiada ubah atau padam baris (pembetulan guna baris refund); `request_id` elak caj dua kali; tahan token sebelum jawapan dan selesaikan selepas; kadar dalam konfigurasi; lejar tidak simpan teks soalan.
- Pembetulan selepas semak dokumen 8: guna rantai hash bagi setiap pengguna (bukan satu rantai global) supaya padam akaun, yang memadam semua baris pengguna, tidak memutuskan rantai orang lain.
- Cap hash ialah bukti ubah suai, bukan perlindungan mutlak. Untuk lebih kukuh, simpan hash terkini setiap hari di tempat berasingan.

## 5. Kenapa bukan blockchain
- Data di blockchain sukar dipadam; ini bercanggah dengan hak padam PDPA dan peraturan padam akaun dalam dokumen 8.
- Membina rangkaian sendiri melebihi bajet dan skop Fasa 1. Kripto membawa isu undang-undang di Malaysia (perlu peguam dan Suruhanjaya Sekuriti).
- Idea yang diambil daripada NEAR hanyalah idea seni bina, bukan teknologinya.

## 6. Idea NEAR berbanding sistem Marketing Tools
- Intent routing: sudah ada (Orchestrator: laluan A, B, luar skop, ditolak).
- Sharding: sudah ada (tapisan metadata industri dan negara sebelum carian vektor).
- Privasi: sudah kuat (emel tidak dihantar ke Claude, penapis user_id dalam kod).
- Jurang: bukti data. Setiap angka ada sumber, tarikh dan status, tetapi tidak dapat dijejak kepada rekod KB tertentu.

## 7. Tiga lapisan tambahan yang dicadangkan (nombor 1 dipilih 2026-10-16)
1. Lapisan Bukti Jawapan (cadangan Claude): kod lekatkan `record_id` dan versi pada setiap angka dalam `figures`; jadual agregat `record_usage` (tarikh, record_id, bilangan guna, bilangan "Tidak Membantu"), tanpa identiti. Tiada kos token tambahan. Tujuan: kesan rekod KB yang menyebabkan jawapan tidak membantu.
2. Lapisan Rantai: pecahkan soalan berantai kepada dua carian. Kos lebih tinggi; tunggu data `unanswered_log`.
3. Laluan lebih halus dalam Orchestrator: tambah laluan kos atau peraturan melalui kod; tunggu log salah-route seminggu.

## 8. Perkara tertunggak
- Lapisan tambahan: Faz memilih nombor 1 (Lapisan Bukti Jawapan) pada 2026-10-16; nombor 2 dan 3 belum dipilih.
- (Selesai) Baris log RAG biasa sudah ada dalam dokumen 1 (2026-10-11).
- Dokumen 3 (harga dan hasil) dan 4 (undang-undang dan privasi) belum disemak untuk topik ini.
- Perlu disahkan peguam atau akauntan: tempoh simpanan rekod transaksi, SST untuk perkhidmatan digital, dasar bayaran balik dan tarikh luput token.
- Perlu dinyatakan dalam notis privasi: sandaran 30 hari, dan pengecam pelayar tetap (HMAC, dipadam selepas 90 hari; dokumen 4 soalan 14).
- Pilih gerbang pembayaran Malaysia (FPX atau kad); yuran belum disemak.

## 9. Topik pembelajaran luaran (sebelum ini dalam sesi)
- Claude Code Mods (diumumkan 1 Oktober 2026, aktif dari v2.1.287): fungsi JavaScript atau TypeScript kecil yang mengubah antara muka, menulis semula prompt atau menghalang tool call. Dimatikan dengan `--safe-mode`; semak dengan `/plugin`. Pasang hanya yang difahami. Disimpan sebagai rujukan.
- Cross-session messaging (v2.1.224, 7 Ogos 2026): sesi hantar mesej teks kepada sesi lain pada mesin yang sama. macOS dan Linux sahaja.
- RAG biasa berbanding Graph RAG: RAG biasa sesuai untuk KB 16 bahagian yang sudah ditag. Graph RAG menambah kos pengekstrakan LLM dan risiko hubungan direka, jadi ditangguh.
- Jawapan AI Mode Google tentang NEAR dalam tangkapan skrin ialah bukan sumber rasmi; angka 100,000 transaksi sesaat dan dakwaan "sempurna untuk Marketing Tools" tidak patut dipercayai tanpa semakan. Nasihat memegang kripto bukan asas keputusan.
