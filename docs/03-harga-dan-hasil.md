# Marketing Tools 03: Harga dan Hasil

Dokumen ini menerangkan strim hasil, struktur harga dan kos operasi. Harga tier belum dikunci.

## Harga dan hasil

### 7.1 Strim hasil
| Strim | Bila | Butiran |
|---|---|---|
| Langganan | Fasa 2 | Free, RM19 dan RM39 sebulan (draf asal Faz, belum final) |
| Platform iklan | Fasa 3  | SME mengiklan kepada pengguna SME lain dalam Marketing Tools |
| Laporan premium | Fasa 3 | Sekali bayar RM19.90 setiap laporan |

Strategi Fasa 1: 100% percuma dengan had 8 ruangan sebulan dalam 500,000 token sebulan dan tanpa API berbayar; bina pangkalan pengguna dahulu; ciri baharu dimonetisasi kemudian, ciri sedia ada kekal percuma.

### 7.2 Tier (Fasa 2 dan seterusnya, belum final)
Harga di bawah ialah draf asal Faz dan perlu disemak berdasarkan kos sebenar setiap pengguna dan kesanggupan bayar SME sebelum dikunci. Faz 2026-12-21: harga permulaan pengguna tunggal boleh ialah RM39 sebulan (padan dengan Pro dalam draf); harga syarikat (SME) bermula kira-kira RM1,199 sebagai cadangan tinggi Faz, DITAHAN dan belum dikunci. Kedua-duanya Fasa 2 (bayaran ditangguh ke Fasa 2) dan bukan Bersumber.
- Free: awam, output asas, had ruangan bulanan
- Starter RM19 sebulan: pembeza belum ditentukan kerana laporan penuh dan sejarah ruangan kini percuma dalam Fasa 1
- Pro RM39 sebulan: pembeza belum ditentukan kerana data demografi dan risk checker kini percuma dalam Fasa 1

### 7.3 Struktur harga: pengguna tunggal berbanding syarikat multi-user
Harga dalam draf asal (RM19, RM39, RM19.90) dikekalkan; satu-satunya angka baharu ialah cadangan syarikat bermula kira-kira RM1,199 (Faz 2026-12-21, DITAHAN, belum dikunci, tiada kajian harga atau temu bual SME lagi).

| | Pengguna tunggal (individu atau SME kecil) | Syarikat (multi-user) |
|---|---|---|
| Unit harga | Per akaun | Per ruang kerja (workspace) dan bilangan pengguna (seat) |
| Kuota | Had laporan bulanan per akaun | Kuota dikongsi untuk seluruh pasukan |
| Model | Haiku dan Sonnet | Haiku, Sonnet dan Opus (Fasa 2 berbayar) |
| Mod interaksi | Ruangan sembang berpandu | Soal jawab berstruktur berasaskan profil bisnes |
| Ciri tambahan | Kuota laporan lebih besar (pembeza tier ditentukan dalam kajian harga) | Sejarah dikongsi, pentadbir, pelbagai profil bisnes |
| Harga | RM19 (Starter), RM39 (Pro), RM19.90 (laporan) | Cadangan Faz bermula kira-kira RM1,199 (ditahan, belum dikunci); perlu kajian harga |

- Tier Syarikat untuk satu bisnes atau pasukan sahaja; tier Agency digugurkan
- Agent berasaskan kod (Workspace dan Permission, Profil dan Onboarding, Billing dan Quota, mod Soal Jawab Syarikat) termasuk percuma dalam tier syarikat kerana kos marginal hampir sifar; hanya ciri berkos berulang (LLM berat, data live seperti Competitor, Alert dan Trend dalam Fasa 2) dipertimbangkan sebagai add-on berbayar
- Tier berbayar mesti ada had bulanan mengikut bilangan laporan, kerana pengguna yang menggunakan kuota penuh boleh melebihi harga langganan
- Lantai kos (andaian, belum diukur): laporan Sonnet kira-kira RM0.27, laporan Opus kira-kira RM0.54 (pada USD 1 = RM4.07); harga tidak boleh di bawah kos kuota yang diberi

### 7.4 Kos operasi dan titik pulang modal
- Kos operasi Fasa 1 dianggar kira-kira USD 137 hingga 150 sebulan (kira-kira RM558 hingga RM611 pada USD 1 = RM4.07; harga AWS belum disahkan); butiran dalam dokumen 8 (bahagian kos)
- Bajet Claude API Fasa 1: USD 100 sebulan (kira-kira USD 3.30 sehari). Pagar amaran pada 60, 80 dan 100% (USD 60, 80 dan 100), siling keras 110% (USD 110). Dianggar menampung 30 hingga 60 pengguna aktif sehari (andaian, belum diukur). Jika dikongsi sama rata, 20 pengguna beta kira-kira USD 5 seorang sebulan dan 50 pengguna kira-kira USD 2 seorang; butiran dalam dokumen 8
- Dashboard dalaman tidak menambah kos API (tiada panggilan luar; pelayan Python kecil dengan SQLite, simpanan sangat kecil kerana hanya kiraan). Di komputer Faz ia percuma; jika mahu diakses dalam talian, ia memerlukan hos pelayan, yang dianggap sudah termasuk dalam anggaran hos di atas (belum disahkan)
- Fasa 1 ialah beta dengan had 50 akaun (daftar terus, kod jemputan sebagai suis pilihan), jadi tiada hasil dalam Fasa 1; kos ditanggung sendiri sehingga Fasa 2
- 30 pelanggan RM19 sebulan = RM570; 50 pelanggan = RM950. Angka ini belum mengambil kira kos Claude bagi pengguna berbayar

### 7.5 Nada pemasaran kepada SME
Agensi pemasaran mengenakan bayaran yang tinggi untuk kajian pasaran. Marketing Tools memberi gambaran awal pasaran berasaskan data awam dengan kos yang jauh lebih rendah. Marketing Tools tidak menggantikan kajian primer. Perbandingan nombor harga agensi tidak digunakan sehingga disahkan.
