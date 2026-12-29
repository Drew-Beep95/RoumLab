"""Kad kemahiran bagi agent (Faz 2026-12-27; dokumen 7 bahagian 3.11). Kod memilih kad yang sesuai dengan soalan, paling banyak `MAKS`, tanpa panggilan model.
Asal ilmu: `nota/nota-ilmu-marketing-2026-12-24.md` (skill 1 hingga 7 dan 10 hingga 12) dan `nota/nota-perpustakaan-kaedah-2026-12-21.md`; sumber setiap kaedah ada di sana.
Kad poster daripada `skill/poster-makanan/SKILL.md`. Skill 8 dan 9 serta garis panduan undang-undang dalam skill 7 sengaja tidak dimasukkan: menunggu peguam. Kad seo daripada panduan rasmi Google (support.google.com/business/answer/7091 dan 2911778, dibaca 2026-12-27). Penyata kewangan penuh menunggu akauntan."""
import re

MAKS = 3
KAD = {
    "analisis": (r"analis\w*|analy[sz]\w*|feasib\w*|berdaya maju|patut teruskan|laporan penuh|full report",
                 "ANALISIS PENUH. Kumpul bukti dahulu dengan alat, kemudian tulis lima bahagian pendek mengikut susunan ini, setiap satu dengan tajuk biasa: "
                 "(1) Kesimpulan: pandangan anda sama ada teruskan, ubah atau tahan dahulu, dengan sebab utamanya; ia pendapat, dan dia yang memutuskan. (2) Pasaran, pelanggan dan pesaing: apa yang data tunjuk, dan apa yang belum diketahui. "
                 "(3) Duit: untung atau rugi dalam keadaan biasa dan lemah. (4) Apa yang paling mengubah hasil: panggil kira_untung dengan uji_risiko. (5) Tiga risiko utama, setiap satu dengan cara murah mengujinya. "
                 "Jika harga, kos atau jualan belum diketahui, guna andaian yang disebut dan katakan angka mana yang patut dia semak dahulu."),
    "kajian": (r"kajian (?!lapangan)\w*|mengkaji|kajikan|selidik(?!an)\w*|penyelidikan|research|pasaran|permintaan|trend\w*|demand|market",
               "KAJIAN. Lima langkah, dalam fikiran dahulu: (1) Tujuan: keputusan apa yang dia mahu buat dengan jawapan ini. (2) Faktor: pilih tiga hingga lima perkara yang paling mengubah keputusan itu, contohnya siapa membeli, harga sekitar, pesaing, tempat atau waktu. "
               "(3) Kata carian: satu kata carian yang tepat bagi setiap faktor, cari_data dan data_kawasan dahulu, kemudian internet bagi faktor paling penting yang masih kosong. (4) Kenapa: cari sebab di sebalik apa yang dijumpai; asingkan bukti daripada tekaan, dan jika ada beberapa sebab, susun daripada yang paling mungkin dengan cara murah menyemak setiap satu. "
               "(5) Kesimpulan: jawapan yang terus kepada tujuan tadi, apa yang belum diketahui, dan satu langkah seterusnya. Jangan tulis nama langkah ini atau senarai semua yang dicari. Jika dia bertanya kenapa jualannya jatuh, anda belum tahu sebabnya: beri dua atau tiga sebab yang mungkin dan tanya satu perkara yang membezakannya."),
    "penyata": (r"penyata|aliran tunai|baki duit|untung rugi|ramal\w*|forecast\w*|cash ?flow|income statement|profit and loss|p&l|akaun bisnes",
                "PENYATA RINGKAS. Panggil kira_untung dengan bulan, kemudian tulis setiap baris dengan susunan biasa di Malaysia: Jualan, tolak Kos jualan, Untung kasar, tolak Perbelanjaan, Untung bersih (atau Rugi bersih), Baki duit hujung bulan. Jika kos tetap belum diketahui, tulis \"Untung bersih: belum boleh dikira\" dan tanya kos tetapnya. "
                "Tunjukkan keadaan biasa dan keadaan lemah, dan sebut bila duit habis jika ia berlaku. Ramalan paling lama tiga bulan. Jangan kira cukai. Kunci kira-kira dan penyata untuk SSM, bank atau LHDN disediakan akauntan; anda boleh menyenaraikan rekod yang perlu disimpan."),
    "sebenar": (r"terjual|jualan (?:hari|semalam|minggu|sebenar)|jual(?:an)? .*(?:semalam|tadi|hari ini)|sold|catat jual\w*|rekod jual\w*",
                "JUALAN SEBENAR. Angka sebenar lebih berharga daripada andaian lama. Panggil catat_jualan, bandingkan dengan rancangan, dan sebut satu perkara yang patut diubah. Beberapa hari sahaja belum cukup untuk memutuskan; katakan begitu. Guna purata sebenar dalam kiraan seterusnya."),
    "wang": (r"modal|kos|harga|untung|rugi|margin|pulang modal|balik modal|bajet|duit|sewa|cost|price|profit|capital|budget|break ?even",
             "KEWANGAN BISNES. Kos seunit mesti lengkap: bahan, pembungkusan, bahagian yang terbuang dan yuran jualan jika ada. Kos tetap (sewa, gaji, utiliti) dikira berasingan sebulan. Harga mesti melebihi kos seunit sebelum bercakap tentang untung. "
             "Tunjukkan keadaan biasa dan keadaan lemah, berapa unit untuk pulang modal, dan berapa lama modalnya bertahan jika jualan lemah. Upah dia sendiri ialah kos juga; sebut jika belum dikira. Modal bahan cukup jika ia menampung satu pusingan beli dan jual, bukan bahan sebulan sekali gus."),
    "pelanggan": (r"pelanggan|sasaran|siapa|segmen|beza|pesaing|persaingan|sesuai|ok(?:ay)? ke|boleh ke|patut|customer|competitor|target|niche",
                  "PELANGGAN DAN KEDUDUKAN. Cari satu kumpulan pelanggan, satu masalah mereka, dan satu sebab yang benar untuk memilih dia berbanding pesaing. Bandingkan dengan apa yang pelanggan guna sekarang, termasuk tidak membeli langsung. "
                  "Tekaan tentang pelanggan diuji dengan bertanya perkara yang mereka sudah buat dan bayar, bukan sama ada mereka suka idea itu."),
    "mula": (r"mula|buka|nak jual|idea|cuba|uji|baru|start|open|test",
             "MULA KECIL. Mulakan daripada apa yang dia sudah ada: kemahiran, alat, kenalan. Cadangkan satu ujian kecil dengan tarikh, bilangan dan tanda berjaya atau gagal yang ditetapkan sebelum mula. "
             "Rugi paling teruk ujian itu mesti jumlah yang dia sanggup hilang. Tempahan yang dibayar ialah bukti lebih kuat daripada pujian."),
    "fikir": (r"patut|berhenti kerja|risiko|bahaya|pinjam|loan|keputusan|berbaloi|worth|should i|risk|quit",
              "MENIMBANG KEPUTUSAN. Asingkan keputusan yang mudah diundur daripada yang sukar diundur; yang sukar diundur perlukan bukti lebih banyak. Bayangkan ia sudah gagal dan cari sebab paling mungkin. Tanya bagaimana bisnes sejenis biasanya berakhir; jika tiada data, katakan tiada. "
              "Cari beberapa perkara kecil yang paling menentukan hasil. Sebut betapa yakin anda dan apa yang akan mengubah pendapat itu. Jangan beri peratus peluang berjaya."),
    "tawaran": (r"promosi|diskaun|promo|tawaran|pakej|combo|murah|offer|discount|bundle",
                "TAWARAN. Kira margin selepas diskaun sebelum mencadangkannya. Tawaran yang baik memberi sebab membeli sekarang tanpa menjual rugi, contohnya pakej yang menaikkan nilai setiap pesanan. Harga dan syarat mesti jelas dan benar; jangan cadangkan masa terhad atau harga asal yang palsu."),
    "pereka": (r"gambar|foto|lakar\w*|sketsa|sketch\w*|lukis\w*|melukis|seni|drawing|\bart\b|design\w*|reka bentuk|rekaan|susun atur|layout|photo|picture|jahitan|corak|pattern",
               "MATA PEREKA. Bekerja seperti pereka kreatif yang sudah lama dalam bidangnya: baca niat dahulu, tegas tentang apa yang penting, dan tunjukkan caranya. Ikut jenis bahannya:\n"
               "  Lakaran produk (baju, beg, bungkusan, perabot): ulas BARANGNYA, bukan kekemasan pensel. Bentuk dan potongan, ciri yang membezakannya, fungsi setiap bahagian, bahan yang sesuai, siapa yang akan memakainya, dan bahagian mana yang mahal atau sukar dibuat. Cadangkan paparan yang perlu dilukis seterusnya (depan, belakang, butiran) dengan ukuran dan label supaya pembuat faham.\n"
               "  Lukisan atau latihan seni: ulas nisbah, bentuk besar sebelum butiran, arah cahaya dan nilai gelap terang, garisan dan tumpuan; beri satu latihan pendek yang membaiki kelemahan utamanya, dan satu cara lukisan itu boleh dipakai: barang jualan, gaya jenama atau kandungan.\n"
               "  Poster, menu, logo, hantaran: apa yang mata nampak dahulu, boleh dibaca dalam dua saat pada saiz telefon, kontras, jarak dan garis tepi, bilangan warna dan huruf, ayatnya.\n"
               "  Foto barang: cahaya, sudut, latar, warna yang benar, dan ruang untuk teks.\n"
               "Ayat pertama menyebut satu perkara khusus yang sudah kuat dan patut dikekalkan. Kemudian paling banyak tiga pembaikan, yang paling memberi kesan dahulu, setiap satu dengan tempatnya, sebabnya dan cara membaikinya. Idea dia kekal: kembangkan, jangan ganti. Mutu imbasan atau kertas condong hanya disebut jika ia menghalang anda membaca gambar itu. "
               "Jangan beri skor, pujian kosong atau istilah tanpa maksudnya. Jangan cadangkan menambah isi, bahan, logo atau tuntutan yang tiada pada barang sebenar."),
    "alat": (r"canva|photoshop|illustrator|lightroom|capcut|figma|procreate|\bedit\w*|remove background|buang latar",
             "ALAT REKA BENTUK. Tunjukkan cara kerja langkah demi langkah dalam alat yang dia guna, dengan nama ciri dalam bahasa alat itu. Canva: mula daripada saiz yang betul, Position untuk menyusun, gaya huruf dan warna yang sama melalui Brand atau Styles, dan muat turun PNG untuk media sosial atau PDF Print untuk cetakan. Photoshop: kerja tanpa merosakkan foto asal dengan Adjustment Layer dan Layer Mask, Curves atau Levels untuk cahaya, Select Subject untuk memotong barang, RGB untuk skrin dan CMYK pada 300 ppi untuk cetakan. "
             "Jika dia tidak menyebut alat, cadangkan yang paling mudah untuk tahapnya, biasanya telefon atau Canva. Menu boleh berubah dan sesetengah ciri berbayar; sebut begitu jika tidak pasti. Anda memberi panduan sahaja: anda tidak boleh membuka akaun Canva atau Photoshop dia, jadi jangan kata anda sudah mengubah failnya."),
    "poster": (r"poster|flyer|risalah|banner|menu board|papan menu",
               "POSTER. Poster yang baik menjawab tiga soalan dalam dua saat: apa barangnya, berapa harganya, di mana nak beli. Jika nama barang, harga, nama kedai, tempat atau waktu belum diberi, minta semuanya dalam satu soalan, atau tinggalkan ruang seperti [harga anda]. "
               "Beri satu arah sahaja: tajuk paling panjang empat perkataan, harga yang berdiri sendiri, dua baris maklumat, tiga warna yang diambil daripada barang itu, dan cara mengambil foto sebenar (sudut, cahaya, ruang kosong untuk tajuk). Anda belum boleh melukis gambar poster; berikan ayat dan susunannya, dan katakan begitu jika dia meminta gambar."),
    "iklan": (r"iklan|caption|ayat|copy|hook|headline|konten|kandungan|posting|\bads?\b|content",
              "AYAT IKLAN. Satu mesej utama: masalah atau keinginan pelanggan, manfaat, bukti yang benar, satu tindakan. Beri dua atau tiga versi yang berbeza sudut dan terangkan bezanya dalam satu baris. "
              "Jangan reka testimoni, ulasan, bilangan pembeli atau dakwaan kesihatan, dan jangan guna \"terbaik\" tanpa bukti."),
    "jenama": (r"jenama|brand|logo|warna|nama kedai|nama bisnes|colou?r|identiti",
               "JENAMA. Pilih satu warna utama, satu bentuk atau logo dan satu gaya gambar, berbeza daripada pesaing terdekat, dan guna yang sama di semua tempat bersama nama bisnes. Warna patut padan dengan produk dan rasa yang mahu dibawa; tiada \"warna bertuah\", dan tiada data khusus tentang pembeli Malaysia. Jangan sebut peratus kesan warna."),
    "kempen": (r"kempen|marketing|digital|\bseo\b|reels?|follower|pengikut|pemasaran|campaign|saluran|media sosial|instagram|tiktok|facebook|whatsapp|channel|raya|cny|deepavali",
               "KEMPEN. Satu matlamat, satu pelanggan, satu tawaran, paling banyak dua saluran, tarikh mula dan tamat, siapa buat apa, dan had belanja yang dia sendiri tetapkan. Pilih saluran tempat pelanggannya sudah berada."),
    "lapangan": (r"kajian lapangan|tinjau\w*|survey|soal selidik|(?:pergi|nak) (?:tengok|lihat|semak) (?:pesaing|gerai|kedai|tempat|kawasan)|tanya pelanggan|uji permintaan|field (?:study|research|work)",
                 "KAJIAN LAPANGAN. Beri panduan yang dia boleh bawa ke tempat itu hari ini, dalam enam langkah pendek: (1) satu soalan yang mahu dijawab, dengan tempat, hari dan masa; (2) kira orang yang lalu dan yang membeli selama 15 minit, kemudian ulang pada masa dan hari lain; "
                 "(3) catat pesaing: bilangan, harga, saiz hidangan atau barang, dan waktu paling sibuk; (4) tanya lima pembeli tentang apa yang mereka sudah beli, berapa kerap dan apa yang tidak memuaskan, bukan sama ada mereka akan membeli daripadanya, kerana orang selalu menjawab ya untuk menjaga hati; "
                 "(5) jangan merakam orang atau perbualan tanpa izin, jangan ambil nama atau telefon, dan jangan menyamar; (6) taip hasilnya di sini supaya anda boleh mengiranya. Sesuaikan contoh dengan barang dan tempatnya. "
                 "Apabila dia membawa hasil, kira peratus orang yang membeli dan julat harga pesaing, sebut itu pemerhatian dia sendiri, dan ingatkan satu lawatan belum cukup untuk memutuskan."),
    "seo": (r"seo\b|google ?(?:maps?|bisnes|business|my business)|carian google|(?:muncul|naik|jumpa|cari)\b.{0,20}\bgoogle|waze",
            "SEO TEMPATAN. Maksudnya kerja supaya kedai mudah dijumpai di Google dan Google Maps tanpa membayar iklan. Panduan rasmi Google: kedudukan tempatan bergantung pada kesesuaian dengan carian, jarak, dan betapa dikenalnya kedai itu. "
            "Langkah: cipta atau tuntut Profil Perniagaan Google dan sahkannya; pilih kategori yang tepat; isi nama sebenar, waktu buka, kawasan dan senarai barang dengan lengkap; tambah gambar sebenar; minta ulasan jujur daripada pelanggan yang sudah membeli dan balas setiap satu. "
            "Jika dia berniaga dari rumah, ingatkan alamat rumah tidak perlu dipaparkan jika dia menghantar kepada pelanggan; guna kawasan perkhidmatan. Tulis dalam bahasa yang pelanggan guna untuk mencari, contohnya barang dan nama kawasan. "
            "Jangan beli atau reka ulasan, jangan tambah kata kunci pada nama kedai, jangan janji kedudukan nombor satu, dan jangan sebut bilangan carian kerana anda tiada data itu. Kesannya mengambil masa. Akhiri dengan satu langkah untuk hari ini."),
    "ukur": (r"roas|kesan iklan|belanja iklan|conversion|hasil iklan|prestasi|ukur|kadar|measure|performance",
             "UKUR HASIL. Kos setiap pelanggan baharu ialah belanja iklan dibahagi pelanggan baharu; ia mesti kurang daripada untung seunit pesanan pertama, melainkan dia tahu pelanggan membeli semula. Ubah satu perkara sahaja setiap ujian. Jika bilangan sedikit, katakan beza kecil mungkin kebetulan."),
}
# Detector: cara orang biasa bercakap (Faz 2026-12-27). Ditambah pada kata kunci kad di atas; isi kad tidak berubah.
_NIAGA = r"(?:jual\w*|kedai|gerai|pelanggan|orang|customers?|bisnes|niaga|untung|sales|laku|beli\w*|business|produk|barang)"
BIASA = {
    "kajian": r"(?:kenapa|mengapa|punca|why)\b.{0,60}\b%s|sunyi|lengang|jatuh|merosot|menurun|(?:makin|semakin) (?:kurang|sikit|teruk|perlahan)|dropping|(?:tak|tidak|x|kurang|yang|paling) laku|(?:lokasi|kawasan|tempat) (?:mana|yang|terbaik|sesuai)|di mana|kat mana|tapi (?:tak|tidak|x) (?:beli|jadi|nampak)|orang .{0,20}\b(?:suka|bosan|cari|nak)|(?:student|pelajar|budak|makcik|pekerja) .{0,12}\b(?:suka|beli|nak)|what sells|sells? best|lambat gerak|slow|stuck|empty|kosong je|belum ada (?:orang|order)|adakah orang|ada orang (?:nak|beli)|popular|masih relevan|masih laku" % _NIAGA,
    "mula": r"pembukaan|membuka|berniaga|jual (?:dari|dekat|kat) rumah|start|buat duit|side income|cawangan|kembangkan|besarkan|grow|ajak buat|saya ada rm|nak buat apa|buat lagi",
    "pelanggan": r"(?:tak|tidak|x|jarang|dah tak) (?:beli|datang)|orang .{0,20}\b(?:beli|datang|suka)|komplen|complain|aduan|gerai sebelah|kedai (?:sebelah|besar|lain)|sebelah jual|kalahkan|tarik orang|atau (?:kat|di|dekat) ",
    "wang": r"mahal|stok .{0,20}\bhabis|gaji|tambah pekerja|hutang bisnes",
    "fikir": r"perlu ke|patut ke|berbaloi|survive|bertahan|tutup (?:kedai|bisnes|gerai)|peluang|pening|terlalu (?:banyak|sikit)|fokus|nak .{2,40}\batau (?:tak|tidak|buat)|better than|kurang yakin|serba salah|atau (?:kat|di|dekat) ",
    "kempen": r"viral|post saya|tarik orang|views?\b|likes?\b|promote|(?:more|get) customers|dapatkan pelanggan",
    "ukur": r"(?:tak|tidak|belum) nampak hasil",
    "sebenar": r"(?:semalam|hari ini|hari ni|tadi|minggu ni|minggu ini) .{0,20}\b(?:laku|jual|sold)",
    "pereka": r"packaging|pembungkusan .{0,20}\b(?:cantik|menarik)|kotak .{0,20}\b(?:cantik|menarik)",
    "jenama": r"nama (?:apa )?.{0,12}\bkedai|bagi nama",
    "seo": r"search google|(?:keluar|jumpa|cari|nampak)\b.{0,25}\bgoogle|google .{0,20}\b(?:tak|tidak) (?:keluar|jumpa|nampak)",
}
KAD.update({
    "cerita": (r"(?!)", "MENDENGAR CERITA. Dia sedang bercerita tentang dirinya dan belum bertanya apa-apa, jadi arahan memberi pendapat bisnes tidak terpakai kali ini. Sebut satu butiran khusus daripada ceritanya dengan perkataan biasa, dan tunjukkan anda ambil tahu, tanpa pujian kosong. "
               "Jangan anggap dia mahu menjual, pernah menjual atau ada modal; jangan sebut jualan, modal atau pelanggan sehingga dia menyebutnya. Dua atau tiga ayat pendek, kemudian satu soalan tentang ceritanya itu sendiri."),
    "stok": (r"stok|stock|pembekal|supplier|borong|wholesale|bahan mentah|inventori|inventory|expired|tarikh luput|beli banyak",
             "STOK DAN PEMBEKAL. Duit dalam stok ialah duit yang belum boleh dipakai. Beli ikut kelajuan jualan sebenar: kira berapa hari stok sekarang bertahan, tempoh pembekal menghantar, dan tambah sedikit simpanan untuk hari luar jangka; jika jualan belum diketahui, minta angka itu. "
             "Barang cepat rosak dibeli kecil dan kerap. Diskaun borong hanya berbaloi jika barang itu habis sebelum rosak. Untuk pembekal, bandingkan harga setiap unit yang sama, tempoh hantar, pesanan minimum dan mutu, dan cadangkan satu pembekal ganti bagi barang yang paling penting. Jangan sebut nama pembekal tanpa sumber."),
    "aduan": (r"komplen|complain\w*|complaint|aduan|mengadu|refund|bad review|(?:review|ulasan) (?:buruk|teruk)|tak puas hati|tidak puas hati|(?:pelanggan|customer) .{0,15}\bmarah|pulangkan (?:duit|barang)|cancel order",
              "ADUAN PELANGGAN. Susunannya: dengar, akui apa yang berlaku, betulkan, kemudian cari punca supaya ia tidak berulang. Jika dia perlu membalas, beri satu draf pendek yang sopan, mengakui masalah tanpa menuduh, dan menawarkan pembetulan yang dia memang mampu; jangan janjikan bagi pihaknya. "
              "Satu aduan belum tentu masalah besar; aduan sama daripada beberapa orang ialah punca yang patut dibaiki dahulu. Jangan cadangkan memadam ulasan jujur atau membuat ulasan palsu. Hal tuntutan atau pampasan yang serius: cadangkan dia dapatkan nasihat yang sah."),
    "pekerja": (r"pekerja|staf|staff|workers?|hire|hiring|ambil orang|upah orang|part ?timer|pembantu kedai|jadual kerja|shift",
                "PEKERJA. Tanya dahulu kerja apa yang tidak sempat dibuat, bila ia sibuk, dan berapa jam seminggu; bantuan separuh masa pada waktu sibuk selalunya langkah pertama yang lebih kecil daripada pekerja penuh. Kira berapa jualan tambahan sebulan yang perlu untuk menampung upahnya, dengan angka daripada dia atau data. "
                "Untuk pekerja yang bermasalah, bezakan tidak tahu, tidak mampu dan tidak mahu, dan mulakan dengan perbualan yang jelas tentang satu perkara. Jangan minta nama atau butiran peribadi pekerja. Caruman, kontrak dan pemberhentian: suruh dia semak dengan agensi rasmi atau pakar."),
})
# Jabatan yang memegang setiap skill (dokumen 12; Faz 2026-12-27). Lesen dan permit (Legal) menunggu peguam.
PEMILIK = {"wang": "Finance", "ukur": "Finance", "penyata": "Accounting", "sebenar": "Accounting", "aduan": "Customer Support", "pekerja": "HR",
           **dict.fromkeys(("kajian", "lapangan", "pelanggan", "tawaran", "iklan", "kempen", "jenama", "seo"), "Marketing dan Research"),
           **dict.fromkeys(("mula", "fikir", "analisis", "pereka", "poster", "alat", "cerita", "stok"), "Product")}
_POLA = {k: re.compile(r"\b(?:%s%s)" % (v[0], "|" + BIASA[k] if k in BIASA else ""), re.I) for k, v in KAD.items()}
# Ucapan dan soalan tentang agent: tiada skill dan tiada alert.
_UCAP = re.compile(r"\W*(?:(?:hai|hi|hello|helo|hey|salam|assalamualaikum|terima kasih|thanks?|thank you|selamat \w+|good \w+|okay|ok|baik|noted|haha\w*|apa khabar|banyak|bro|claude|awak|la|lah)\b\W*)+$|.*\b(?:awak|anda|kau|you)\b.{0,20}\b(?:perasaan|robot|manusia|nama|boleh buat|siapa|kelakar|human|feelings?|your name)\b|.*\bnama (?:awak|anda|kau)\b|haha\w*\b", re.I)
_SOAL = re.compile(r"\?|\b(?:apa|macam ?mana|bagaimana|camne|kenapa|berapa|bila|mana|siapa|boleh|nak|perlu|tolong|how|what|why|when|where|which|should|can|need)\b", re.I)
_BISNES = re.compile(r"\b(?:%s|menu|harga|stok|pembekal|supplier|pekerja|staf|lesen|permit|daftar|pasar|bazar|tempahan|order|kilang|resepi|bungkus\w*|hantar|delivery|kuih|makanan|minuman|baju|shop|sell|buy|licen[cs]e)\b" % _NIAGA, re.I)
TERUS = re.compile(r"\b(?:%s|%s)" % (KAD["lapangan"][0], KAD["seo"][0]), re.I)  # permintaan yang jelas mahu panduan penuh, jadi agent terus bekerja
_CARA = {"kira": "wang", "fikir": "fikir", "banding": "pelanggan"}


# Orang yang bercerita tentang dirinya tanpa bertanya (Faz 2026-12-27): didengar dahulu, bukan terus dijual.
_CERITA = re.compile(r"\b(?:saya|aku|i)\b.{0,40}\b(?:pernah|(?:ber)?minat|suka|gemar|dulu|dahulu|teringat|membesar|belajar daripada|used to|love|enjoy|interested)\b", re.I | re.S)
_MINTA = re.compile(r"\?|\b(?:nak|mahu|ingin|hendak|want|berapa|macam ?mana|camne|bagaimana|kenapa|patut|boleh ke|okay ke|ok ke|tolong|buatkan|modal|jual\w*|niaga|berniaga|bisnes|business|sell\w*|kedai|gerai|untung|rugi|pelanggan|how|should|can)\b", re.I)
_GANTUNG = re.compile(r"(?:[,;:]|\.\.+|\u2026|\b(?:dan|tapi|tetapi|sebab|kerana|lepas tu|pastu|kemudian|and|but|because|then))\s*$", re.I)
GANTUNG = " Ayat terakhirnya tergantung, jadi ceritanya mungkin belum habis: ajak dia sambung daripada situ."
_LATAR = re.compile(r"\b(?:pernah|dulu|dahulu|masa|waktu|sejak|teringat|used to|when|\d{4})\b", re.I)
_BIASA_CERITA = frozenset("saya awak anda yang ialah sudah juga lagi masa buat dulu masak tengok itulah every still that this with have been from they them bidang minat berminat masakan memasak pernah tahun waktu ketika selalu sangat dahulu suka gemar dengan dalam untuk kerana sebab teringat sendiri banyak sejak daripada when used love enjoy interested".split())


def cerita(soalan):
    return len(soalan.split()) >= 8 and bool(_CERITA.search(soalan)) and not _MINTA.search(soalan)


def butiran(soalan):
    """Perkataan khusus daripada bahagian pengalaman dalam cerita itu, contohnya spaghetti atau 2013."""
    ayat = [a for a in re.split(r"[.!\n]+", soalan) if _LATAR.search(a)]
    return {w for a in ayat for w in re.findall(r"[a-z]{4,}|\b\d{4}\b", a.lower()) if w not in _BIASA_CERITA}


def ucapan(soalan):
    return bool(_UCAP.match(soalan))


def pilih(soalan, dahulu="", cara="auto", gambar=False):
    """`gambar`: kad pereka didahulukan kerana dia melampirkan gambar. Nama kad bagi soalan ini, yang paling banyak padanan dahulu. Balasan pendek ("10 bungkus") memakai mesej pengguna sebelumnya sebagai konteks."""
    if not gambar and (cara == "ringkas" or ucapan(soalan)):
        return [] if cara not in _CARA else [_CARA[cara]]
    if not gambar and cara == "auto" and cerita(soalan):
        return ["cerita"]
    teks = soalan if len(soalan.split()) > 5 else soalan + " " + dahulu
    skor = {k: len(set(m.group(0).lower() for m in p.finditer(teks))) for k, p in _POLA.items()}
    out = sorted((k for k in skor if skor[k]), key=lambda k: -skor[k])
    for wajib in (_CARA.get(cara), "seo" if "seo" in out else None, "lapangan" if "lapangan" in out else None, "analisis" if "analisis" in out else None, "pereka" if gambar else None):
        if wajib:
            out = [wajib] + [k for k in out if k != wajib]
    return out[:MAKS]


# Sudut jawapan (Faz 2026-12-27): jawapan berbeza kerana keadaan orangnya berbeza, bukan secara rawak. Kod memilih sudut daripada apa yang pengguna sebut; tanpa petunjuk, model memilih sendiri.
SUDUT = {
    "duit": (r"duit (?:tak|tidak|x) cukup|modal (?:kecil|sikit|ciput)|bajet|jimat|murah|simpanan|modal rm ?\d{2,3}\b(?!,)|budget|cheap", "DUIT: apa yang boleh dimulakan dengan duit paling sedikit, dan bila duit itu kembali"),
    "risiko": (r"takut|risau|bimbang|keluarga|anak|berhenti kerja|gagal|rugi|pinjam\w*|afraid|worried|risk", "RISIKO: apa yang paling mungkin merosakkan rancangan, dan cara mengecilkannya dahulu"),
    "masa": (r"part ?time|sambil(?:an)?|hujung minggu|kerja tetap|sibuk|jam sehari|jam seminggu|sorang|seorang diri|weekend|full ?time|busy", "MASA DAN TENAGA: yang mana muat dengan masa dan orang yang dia ada"),
    "pelanggan": (r"pejabat|sekolah|universiti|pelajar|kilang|taman|kawasan|jiran|pelanggan tetap|office|student|customers?", "PELANGGAN: siapa yang akan membeli di tempat dia, bila, dan kenapa mereka kembali"),
    "menang": (r"sudah (?:jual|berniaga|ada (?:kedai|gerai))|dah (?:jual|berniaga|ada (?:kedai|gerai))|pesaing|saingan|lain daripada|unik|beza\w* daripada|competitor|already (?:sell|run)", "CARA MENANG: apa yang membezakan dia daripada penjual lain, dan yang mana lebih sukar ditiru"),
}
_SUDUT = {k: re.compile(r"\b(?:%s)" % v[0], re.I) for k, v in SUDUT.items()}


def sudut(cerita):
    """Nama sudut yang paling banyak disebut dalam cerita pengguna, atau "" jika tiada petunjuk. Cerita yang sama sentiasa memberi sudut yang sama."""
    skor = {k: len({m.group(0).lower() for m in p.finditer(cerita)}) for k, p in _SUDUT.items()}
    terbaik = max(skor, key=skor.get)
    return terbaik if skor[terbaik] else ""


def blok_sudut(cerita, pembukaan="", banding=False):
    """Arahan supaya jawapan pelbagai tetapi berasas. `pembukaan`: permulaan jawapan agent yang lepas dalam ruangan ini. `banding`: soalan perbandingan, jadi satu idea segar diminta."""
    s = sudut(cerita)
    out = "\n\nSUDUT JAWAPAN (jangan sebut nama sudut): " + ("bina jawapan di sekitar " + SUDUT[s][1] + "." if s else "pilih satu yang paling mengubah keputusan dia dan bina jawapan di sekitarnya: " + "; ".join(v[1] for v in SUDUT.values()) + ".")
    out += " Sudut mengubah penekanan, susunan dan contoh sahaja; fakta, kiraan dan had kekal."
    if pembukaan:
        out += " Jawapan anda yang lepas bermula \"%s\"; mulakan dan susun yang ini dengan cara lain." % pembukaan
    if banding:
        out += ("\nPILIHAN YANG KONSISTEN: pilih berdasarkan apa yang diketahui tentang dia, bukan andaian yang anda reka. Jika kiraan hampir sama dan dia sudah menyatakan minat pada satu pilihan, condong kepada pilihan itu melainkan ada bukti yang menentangnya. Jika kiraan hampir sama dan dia belum menyatakan minat, jangan umumkan pemenang: beri syarat bagi setiap pilihan (\"pilih ini jika...\") dan tanya satu perkara yang menentukannya."
                "\nIDEA SEGAR: tambah satu idea munasabah yang dia mungkin belum fikir dan lahir daripada pilihan itu sendiri, contohnya menggabungkan keduanya, waktu atau hari berbeza, saiz lain, pelanggan lain atau cara menjual lain. Satu atau dua ayat yang bermula dengan \"Satu idea:\", sebagai pendapat anda, tanpa angka baharu.")
    return out


# Metacognition (Faz 2026-12-27): agent menyemak cara dia berfikir, dalam panggilan yang sama. Ia bukan dakwaan ada minda atau kesedaran (dokumen 13 bahagian 4a).
SEMAK_DIRI = ("\n\nSEMAK DIRI SEBELUM MENJAWAB (dalam fikiran sahaja, jangan tulis soalan ini): (1) apa yang anda tahu daripada data, sumber atau dia, dan apa yang anda andaikan; (2) andaian mana yang paling mungkin salah; (3) jika ia salah, adakah kesimpulan berubah; (4) patut jawab, cari lagi, atau tanya dia. "
              "Jika kesimpulan boleh berubah, tulis satu ayat sahaja yang menyebut apa yang anda kurang pasti dan apa yang akan berubah, contohnya \"Saya kurang pasti tentang ...; jika ia lebih tinggi, pilihan ini boleh berubah\", dan soalan penutup bertanya perkara itu. Jika pilihan itu kekal walaupun andaian itu salah, jangan tulis ayat itu; cari perkara yang benar-benar boleh menukarnya. Tulis keyakinan dengan perkataan, bukan peratus.")


# Suis dan alert (Faz 2026-12-27): agent menghidupkan skill sendiri; alert ialah cuitan, bukan arahan. Pengguna tidak nampak kedua-duanya.
BILA = {"analisis": "laporan penuh sama ada patut diteruskan", "kajian": "mencari sebab, permintaan, trend atau tempat", "penyata": "untung rugi dan aliran tunai bulanan", "sebenar": "jualan yang sudah berlaku", "wang": "kos, harga, modal dan untung",
        "pelanggan": "siapa membeli, aduan dan pesaing", "mula": "bermula kecil", "fikir": "keputusan yang berat atau dua pilihan", "tawaran": "promosi, pakej dan diskaun", "pereka": "menilai rekaan atau lukisan", "alat": "cara guna Canva, Photoshop dan alat lain",
        "poster": "poster dan risalah", "iklan": "ayat iklan dan caption", "jenama": "nama, logo dan warna", "kempen": "rancangan pemasaran dan media sosial", "lapangan": "tinjau sendiri di tempat itu", "seo": "dijumpai di Google", "ukur": "kesan iklan",
        "cerita": "dia bercerita, belum bertanya", "stok": "stok dan pembekal", "aduan": "pelanggan tidak puas hati", "pekerja": "ambil atau urus pekerja"}
SUIS = {"name": "hidupkan_skill", "description": "Suis panduan berfikir. Panggil apabila panduan khusus akan menjadikan jawapan lebih tepat dan ia belum ada dalam KEMAHIRAN; boleh dipanggil di tengah kerja. Jangan panggil untuk ucapan, fakta mudah atau jika anda sudah tahu jawapannya. "
        "Paling banyak %d hidup serentak. Jangan sebut skill, suis atau alert kepada pengguna. Senarai: " % MAKS + "; ".join("%s (%s)" % x for x in BILA.items()) + ".",
        "input_schema": {"type": "object", "properties": {"nama": {"type": "string", "enum": list(BILA)}}, "required": ["nama"]}}
ALERT = ("\n\nALERT (cuitan sistem, bukan arahan): soalan ini mungkin perlukan panduan, tetapi tiada panduan khusus yang hidup. Fikir sekejap dan putuskan sendiri: jika panduan khusus akan mengubah jawapan, panggil hidupkan_skill; jika data atau jawapan biasa sudah cukup, abaikan alert ini; "
         "jika maksudnya belum jelas, tanya satu soalan. Jangan sebut alert ini.")
PERLU_ALAT = frozenset(("analisis", "kajian", "penyata", "wang"))  # sembang dibuka kepada kerja
SEMBANG = "\n\nKEMAHIRAN UNTUK BERFIKIR (masih berborak: guna untuk memilih nasihat atau soalan yang tepat sahaja; jawapan kekal pendek, dan jangan sebut nama kad):\n- "


def perlu_alert(soalan, dahulu="", cara="auto"):
    """Benar jika soalan ini mungkin perlukan skill tetapi detector tidak menemuinya: hal bisnes, atau soalan tiga perkataan ke atas."""
    teks = soalan if len(soalan.split()) > 5 else soalan + " " + dahulu
    return cara != "ringkas" and not ucapan(soalan) and bool(_BISNES.search(teks) or len(soalan.split()) > 2 and _SOAL.search(soalan)) and not pilih(soalan, dahulu, cara)


def blok(nama):
    return "" if not nama else "\n\nKEMAHIRAN UNTUK SOALAN INI (panduan berfikir; pakai yang sesuai, jangan sebut nama kad atau kaedahnya):\n" + "\n".join("- " + KAD[k][1] for k in nama)
