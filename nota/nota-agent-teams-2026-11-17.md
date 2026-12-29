# Nota kajian agent teams (2026-11-17)

Nota rujukan, bukan keputusan. Tiada fail agent, kod atau dokumen 12 diubah. Skop pilihan Faz: 14 agent (Pembina, Penyemak, Autofix dan 11 jabatan). Dibaca daripada repo pada commit 067f6e6 dan halaman rasmi Claude Code (dibuka 2026-11-17, pautan di hujung).

## 1. Apa itu agent teams
Agent teams ialah ciri percubaan Claude Code. Satu sesi menjadi ketua dan sesi lain menjadi rakan pasukan; setiap rakan ada tetingkap konteks sendiri, berkongsi senarai tugas dan boleh bermesej terus sesama mereka. Ia ditutup secara lalai dan dihidupkan dengan tetapan `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. Ia berbeza daripada subagent yang kita pakai sekarang: subagent membuat satu kerja dan memulangkan hasil kepada pemanggil sahaja.

Perkara daripada halaman rasmi yang penting bagi kita:
- Kos: token jauh lebih banyak daripada satu sesi dan naik mengikut bilangan rakan. Tiada angka pengganda diberi pada halaman agent teams atau halaman kos, jadi kos sebenar bagi kita ialah Tiada data sehingga diukur. Panduan halaman kos: guna Sonnet untuk rakan dan pastikan tugas kecil dan berdiri sendiri.
- Sesuai untuk kerja selari yang bebas (kajian, semakan dari beberapa sudut, hipotesis bersaing). Untuk kerja berurutan, suntingan fail yang sama atau banyak kebergantungan, halaman itu mengesyorkan satu sesi atau subagent.
- Saiz permulaan yang disyorkan ialah 3 hingga 5 rakan.
- Fail `.claude/agents/` boleh dipakai terus sebagai rakan: senarai `tools` dan `model` dihormati dan isi fail ditambah sebagai arahan. Rakan juga memuatkan `CLAUDE.md`.
- Pintu mutu melalui hook: `TaskCompleted` boleh menghalang tugas ditanda siap dan `TeammateIdle` boleh menyuruh rakan terus bekerja (kedua-duanya melalui kod keluar 2).
- Had: rakan mewarisi mod kebenaran ketua dan tidak boleh ditetapkan berasingan semasa dicipta; pelan rakan diluluskan automatik tanpa semakan ketua; tiada pasukan bersarang; rakan tidak dipulihkan selepas sesi disambung semula; status tugas boleh ketinggalan; perlu sesi interaktif.
- Bila ciri ini hidup, subagent yang diberi nama oleh Claude dilancarkan sebagai rakan pasukan walaupun kita tidak meminta pasukan.

## 2. Keadaan 14 agent kita sekarang
Dua jenis agent yang berbeza, dan agent teams hanya menyentuh jenis pertama.

| Jenis | Siapa | Di mana | Kos token |
|---|---|---|---|
| Agent kod (Claude Code) | Pembina, Penyemak, Autofix | `.claude/agents/`, daftar `.claude/daftar-agent.md` | token langganan setiap kali dipanggil |
| Agent jabatan (kod produk) | 11 jabatan | dijana `app/dept_agents.py` daripada dokumen 12; serah oleh `app/handoff.py` | sifar sekarang (penjawab palsu); Claude API di Peringkat B |

Semakan yang dijalankan dalam ingatan sahaja (tiada fail ditulis): `dept_agents.build_all()` menjana 11 definisi tanpa ralat, panjang 878 hingga 1095 aksara (had 1200), dan matriks serah ada 101 pasangan. Folder `out/agent/` belum dijana, jadi semakan fail lapuk tidak bermakna lagi. Maksudnya teks sembilan butir yang Faz luluskan 2026-11-15 lulus penghurai, penapis frasa terlarang dan had saiz. Ini semakan bentuk, bukan semakan makna.

## 3. Dapatan
1. Kerja kod kita berurutan (Pembina, kemudian Penyemak, kemudian gabung selepas Faz setuju). Itu jenis kerja yang halaman rasmi sendiri kata lebih sesuai dengan subagent.
2. Risiko tambahan kepada kebebasan Penyemak dalam pasukan. Fail Penyemak melarang dia membaca laporan Pembina, tetapi rakan pasukan boleh bermesej terus dan berkongsi senarai tugas (sistem menambah alat mesej dan tugas pada rakan dalam proses yang sama). Larangan itu hanya arahan, tiada kunci teknikal. Subagent yang diberi nama juga boleh bermesej sesama mereka, jadi kebebasan sebenar bergantung pada apa yang diberi dalam prompt.
3. Mod kebenaran rakan diwarisi daripada ketua dan tidak boleh ditetapkan berasingan semasa dicipta. Penyemak kekal tanpa alat Edit dan Write kerana senarai `tools` dihormati. Bash miliknya dihadkan (git diff, log, show, status) oleh arahan sahaja; ini sudah benar sekarang dan bukan sesuatu yang khusus pada agent teams. Hook pra-commit melindungi fail terkawal pada cabang `agent/*` jika diaktifkan pada klon itu.
4. Jabatan bukan agent Claude Code. Menjadikan 11 jabatan sebagai rakan pasukan memerlukan 11 fail agent baharu (dokumen 1 bahagian 2.3 mencatat ia belum dibuat kerana kos tetap setiap sesi), dan melebihi saiz 3 hingga 5 yang disyorkan.
5. Jurang Aras pada sembilan jabatan. Tingkah laku mereka menulis "bila tiada tugas diberi, buat tugas Aras 1", tetapi hanya tugas CTO serta Marketing dan Research yang berlabel aras. Agent sembilan jabatan itu tidak dapat tahu tugas mana Aras 1. Ini sudah terbuka dalam bahagian 2.3 (label aras belum diputuskan); pada pendapat saya wajar diputuskan sebelum model disambung.
6. Butir Marketing dan Research tidak seragam dengan sepuluh jabatan lain: Tingkah laku tiada ayat inisiatif Aras 1 dan serah tiga baris (A.8), dan Tanda kepada Faz tiada ayat peraturan 8. Butir ini memang menunggu semakan Faz (bahagian 2.3).
7. Pintu mutu tiga agent kod hampir seragam, dengan dua beza kecil: Autofix tiada baris "keputusan dan andaian sendiri" yang ditambah kepada Pembina dan Penyemak pada 2026-11-14, dan hanya Autofix menyebut Aras (fail Pembina dan Penyemak tidak).
8. Pintu mutu yang sudah ada: dua suite ujian, berhenti selepas dua kegagalan, baca diff penuh, Penyemak bebas, hook pra-commit, tahap A.3, serta `semak_serah` dan `_semak_jawapan` bagi jabatan. Hook `TaskCompleted` hanya menambah nilai jika pasukan dipakai.

## 4. Pilihan untuk Faz
| Pilihan | Apa berubah | Kos dan risiko |
|---|---|---|
| A. Kekal subagent, tanpa agent teams | Hanya dua pembetulan kecil dapatan 7 (melalui Penyemak, pada `main`), jika Faz mahu | paling murah; tiada risiko baharu |
| B. Percubaan sekali, baca sahaja | Satu semakan selari 3 rakan pada satu diff (contoh sudut peraturan, ujian dan ejaan), tanpa menulis kod, untuk mengukur token sebenar | token lebih tinggi untuk sekali; ciri percubaan; perlu Claude Code interaktif |
| C. Pasukan 14 agent | 11 fail agent baharu dan pasukan besar | paling mahal; melebihi syor saiz 3 hingga 5; risiko kepada kebebasan Penyemak |

Cadangan: A sekarang, B hanya jika Faz mahu angka token sebenar, C tidak disyorkan. Bagi 11 jabatan, kerja yang lebih berguna ialah label aras (dapatan 5) dan semakan butir Marketing dan Research (dapatan 6), bukan agent teams.

## 5. Belum disahkan
- Kos token sebenar pasukan pada pelan Pro: Tiada data.
- Sama ada agent teams boleh dihidupkan dalam sesi Claude Code di web atau telefon: tidak diuji.
- Makna teks sembilan butir berbanding tugas setiap jabatan: hanya bentuk yang disemak.

## 6. Peta tiga lapisan (cadangan Faz 2026-11-17, belum diputuskan)
Faz menjawab bahawa "external" bermaksud pengguna Marketing Tools (peniaga PKS) dilayan oleh agent. Faz juga mencadangkan tiga lapisan di bawah dan setuju ia dicatat sebagai cadangan sahaja. Tiada fail agent dibina dan tiada dokumen diubah.

| Lapisan | Siapa | Dijalankan oleh | Untuk siapa |
|---|---|---|---|
| Kerja dalaman | 11 jabatan sebagai agent teams (cadangan) | Claude Code interaktif | kerja Faz sendiri |
| Produk luaran | kod kita memanggil Claude API (Peringkat B) | pelayan produk | pengguna PKS |
| Agent produk | Validation, Memory, Recommendation dan lain-lain (dokumen 7) | kod; model dipanggil bila perlu | pengguna PKS |

- 11 jabatan (dokumen 12) kekal dalaman. Yang melayan pengguna ialah 11 agent produk dalam dokumen 7, iaitu set berbeza dengan nama dan tugas berbeza.
- Agent produk kebanyakannya kod. Validation ialah kod (Haiku untuk laporan penuh sahaja), Memory ialah kod (Haiku meringkas ruangan, penapis `user_id` dalam kod pada lapisan data) dan Recommendation ialah kod tanpa panggilan model tambahan.
- Storan sasaran: PostgreSQL dengan pgvector (pengguna, ruangan, mesej, ringkasan, KB) dan Redis (kuota, ruangan awam sementara). PostgreSQL belum disediakan dan menunggu Peringkat B; setakat ini `app/db.py` memakai SQLite sebagai pengganti demo.
- Jika 11 jabatan dijadikan agent teams dalaman: fail agent dijana daripada dokumen 12 (bukan ditaip semula), dan ketua memilih 3 hingga 5 jabatan bagi setiap tugas, bukan kesemua 11.

Cadangan Faz ini berbeza sedikit daripada cadangan saya di bahagian 4 (pilihan A, kekal subagent); keputusan di tangan Faz. Belum diputuskan: sama ada 11 fail agent dalaman dibina, dan kos token sebenar pasukan (Tiada data).

## 7. Draf rancangan merge (Faz setuju 2026-11-17, belum dibina)
Maksud: kekalkan `app/dept_agents.py` sebagai penjana (doc 12 tetap satu sumber fakta) tetapi keluarannya menjadi fail agent Claude Code. `app/handoff.py`, portal dan bilik kerja tidak dibuang.

| Langkah | Apa berubah | Siapa putuskan |
|---|---|---|
| 1 | Tambah pengepala `name`, `description`, `tools`, `model` pada setiap definisi (bentuk sama seperti `penyemak.md`) | Faz: nilai `tools` dan `model` |
| 2 | Tulis ke `.claude/agents/<id>.md`, bukan `out/agent/`; tiga agent kod sedia ada tidak disentuh | Faz |
| 3 | Kekalkan semakan sedia ada: had 1200 aksara, frasa terlarang, rujukan peraturan 1 hingga 9 dan A.9, cap sumber | tiada keputusan baharu |
| 4 | Kemas kini `app/tests/test_dept_agents.py` dan `app/health_check.py` untuk lokasi dan pengepala baharu (ujian tidak dilemahkan) | Faz lulus selepas Penyemak semak |
| 5 | HR daftar 11 agent dalam `.claude/daftar-agent.md` | Faz lulus |
| 6 | Ubah pada `main`, bukan cabang `agent/*` (`.claude/` dilindungi di sana), dan Penyemak semak diff | Faz |

Cadangan lalai bagi langkah 1 (untuk disahkan Faz): `tools` hanya baca (Read, Glob, Grep) kerana rakan pasukan mewarisi kebenaran ketua; `model` Sonnet (tiga agent kod sedia ada juga `sonnet`; saranan Sonnet pada halaman kos hanya dibaca daripada petikan carian, belum disahkan pada halaman penuh). Kos sebenar masih Tiada data. Syarat: label Aras bagi sembilan jabatan (bahagian 8) diputuskan dahulu.

Disahkan pada halaman agent teams (dibuka semula 2026-11-17): model rakan dipilih mengikut urutan nama dalam arahan ketua, `model` dalam definisi agent, pemboleh ubah `CLAUDE_CODE_SUBAGENT_MODEL`, kemudian model ketua; model rakan tetap selepas ia dicipta, jadi memadankan model dengan Aras dibuat oleh ketua semasa mencipta rakan, bukan oleh rakan sendiri. Rakan boleh memanggil subagent sendiri tetapi hanya dalam latar depan; rakan tidak boleh mencipta rakan lain.

## 8. Draf penutup jurang doc 12 (cadangan, doc 12 belum diubah)
Pembetulan kepada bahagian 3 dapatan 5: sembilan jabatan itu sebenarnya tiada satu pun label Aras. Kiraan awal saya (Accounting ada satu) salah kerana skrip semak terbawa baris Lampiran A. CEO, Compliance dan Risk, Finance, Legal, Security, Product, Customer Support, HR dan Accounting semuanya perlu diberi label.

Peraturan yang dipakai ialah jadual A.9: Aras 1 boleh diundur dan dalam jabatan sendiri; Aras 2 fokus jabatan, ditetapkan CEO atau Faz; Aras 3 menyentuh peraturan tetap, data kerajaan, kunci, padam, deploy, wang, undang-undang, atau menerbit dan menghantar ke luar. Bila ragu, saya pilih aras lebih tinggi.

| Jabatan | Tugas | Aras cadangan |
|---|---|---|
| CEO | Baca dashboard; jejak keputusan tertunggak | 1 |
| | Semak syarat sebelum pelancaran awam (bahan sahaja) | 2 |
| | Luluskan kelompok kod jemputan | 3 |
| Compliance dan Risk | Jejak daftar risiko | 1 |
| | Jejak 28 soalan peguam; semak notis privasi; semak asal data dan hak guna sumber KB; semak nama jenama (carian sahaja) | 2 |
| Finance | Pantau kos berbanding bajet; kemas kini kos bulanan; semak angka dan formula | 1 |
| | Semak harga AWS; tentukan kos belum dianggar | 2 |
| Legal | Jejak daftar entiti SSM | 2 |
| | Draf Terma, Dasar Privasi, Disclaimer; ringkasan dan 28 soalan untuk peguam; jaga peraturan asal data | 3 |
| Security | Amaran berasaskan peraturan kod | 1 |
| | Keselamatan AI (prompt injection) dan semakan input | 2 |
| | Pertahanan bot; kunci, rahsia dan pengasingan data; semakan sebelum pelancaran | 3 |
| Product | Baca maklum balas Membantu dan Tidak Membantu | 1 |
| | Jaga skop, aliran soalan, senarai semak 9 langkah, lima peraturan Fasa 1, urutan dalaman dan tiga ukuran kualiti | 2 |
| | Kriteria kejayaan beta; reka bentuk UI/UX awam | 3 |
| Customer Support | Baca maklum balas dan soalan tak terjawab | 1 |
| | Mesej had harian dan kesalahan (teks tetap) | 2 |
| | Hantar kod jemputan; jawab pertanyaan pengguna beta (termasuk padam ruangan atau akaun) | 3 |
| HR | Lapor bilangan agent dan token | 1 |
| | Jaga daftar agent; had tetap setiap agent; tandakan agent bertindih | 2 |
| | Permohonan agent baharu; cadangan penamatan (fail dikeluarkan selepas Faz setuju, peraturan 7) | 3 |
| Accounting | Rekod kos dengan resit; penyata kos bulanan; templat buku rekod | 2 |
| | Bahan untuk akauntan berlesen (cukai, SST) | 3 |

Soalan terbuka untuk Faz: rekod kos Accounting dikira Aras 2 kerana hanya merekod dan tidak membayar; jika Faz mahu sebarang tugas wang menjadi Aras 3, tugas itu naik.

Dua tambahan pada butir Marketing dan Research (teks sama seperti jabatan lain), serta satu semakan saiz:
- Tingkah laku, tambah: "bila tiada tugas diberi, buat tugas Aras 1 dan catat dalam ringkasan; serah tugas dengan tiga baris (A.8)" (dua ayat dalam satu butir).
- Tanda kepada Faz, tambah: "dan permintaan yang bercanggah dengan peraturan tetap (peraturan 8)".
- Semakan saiz: definisi Marketing dan Research sekarang 878 aksara, jadi tambahan itu kekal di bawah had 1200.

Jika Faz setuju, doc 12 diubah kemudian: label dalam bentuk "(Aras N)" di hadapan setiap tugas (seperti CTO), A.9 dikemas kini daripada "percubaan pada CTO dan Marketing dan Research" kepada semua jabatan, kemudian langkah tetap selepas keputusan (grep, log doc 14, ujian, semakan diff).

## Sumber
- Halaman rasmi agent teams: https://code.claude.com/docs/en/agent-teams (dibuka 2026-11-17)
- Halaman rasmi kos: https://code.claude.com/docs/en/costs (hanya petikan carian dibaca, halaman penuh tidak dapat dibuka)
- Repo: `.claude/agents/`, `.claude/daftar-agent.md`, `app/dept_agents.py`, `app/handoff.py`, `docs/12-tugas-jabatan-dalaman.md` pada commit 067f6e6
