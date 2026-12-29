"""Kunci jawapan (Faz 2026-12-27): keywords, keypoint dan checkpoint bagi jenis soalan yang kerap.
Kata kunci mengenal jenis soalan. Isi wajib dihantar kepada model bersama soalan. Selepas model menjawab, titik semak kod memeriksa sama ada kerja itu benar-benar dibuat; jika tidak, model diminta membetulkannya sekali.
Tiada panggilan model di sini. Tambah jenis baharu hanya jika satu jenis soalan berulang kali dijawab salah; jangan tulis kunci bagi satu ayat ujian."""
import csv, functools, os, re
from . import carian, kerja

MAKS = 2
_I = re.I
_RM = re.compile(r"RM\s?\d[\d,]*(?:\.\d+)?", _I)
_LANGKAH = re.compile(r"\b(?:langkah|hari ini|esok|minggu ini|mulakan|mula dengan|cuba|today|tomorrow|this week|start (?:with|by)|try)\b", _I)
_PILIH = re.compile(r"\b(?:saya (?:pilih|cadangkan|condong)|pilih\w*|lebih sesuai|lebih baik|dahulukan|i(?:'d| would) (?:pick|choose|go)|better)\b", _I)
_KECIL = re.compile(r"\b(?:hampir sama|lebih kurang sama|sama sahaja|bukan penentu|(?:beza|jurang)\w*[^.\n]{0,30}\b(?:kecil|sikit|sedikit)|almost the same|about the same|small difference)\b", _I)
_TERBESAR = re.compile(r"\bpaling (?:besar|banyak|mengubah|mempengaruhi|menentukan)\b[^.\n]{0,40}\b(?:jumlah|modal|kos)\b|\b(?:jumlah|modal|kos)\b[^.\n]{0,40}\bpaling (?:besar|banyak|mengubah|mempengaruhi)\b", _I)
_ALAT = r"(?:peralatan|perkakas|periuk|dapur|gerai|kedai|khemah|meja|mesin|equipment|stall|kitchen)"
_ADA = r"(?:sudah|dah|memang) (?:ada|punya)|already (?:have|own)"
PERALATAN = re.compile(r"(?:peralatan|perkakas|periuk|dapur|gerai|khemah|meja|equipment)\b", _I)  # label barang modal yang dimiliki sekali sahaja
_PUNYA = re.compile(r"\b%s\b[^.,\n]{0,40}\b(?:%s)\b|\b(?:%s)\b[^.,\n]{0,40}\b%s\b" % (_ALAT, _ADA, _ADA, _ALAT), _I)
_TANYA_PUNYA = re.compile(r"\b(?:ada|punya|milik\w*|have|own)\b[^.?!\n]*\b%s\b[^.?!\n]*\?|\b%s\b[^.?!\n]*\b(?:ada|punya|milik\w*)\b[^.?!\n]*\?" % (_ALAT, _ALAT), _I)
_BILANGAN = re.compile(r"\b(\d{1,4})\s*(?:bungkus|pek|pinggan|hidangan|biji|unit|helai|botol|balang|kotak|packs?|plates?|pieces?)\b", _I)
_SYARAT = re.compile(r"\b(?:jika|kalau|sekiranya|if)\b", _I)
_MENANG = re.compile(r"\b(?:saya (?:pilih|condong|sarankan)|saya cadangkan (?:awak )?(?:mula|pilih|jual)|pilihan saya|i(?:'d| would) (?:pick|choose|go))\b", _I)
_IDEA = re.compile(r"\bidea\b", _I)
_CONTOH = re.compile(r"\b(?:contohnya|misalnya|seperti|antaranya|for example|such as)\b", _I)
_MINTA_SEMAK = re.compile(r"\b(?:tiada data|belum ada data|data(?:nya)?\b.{0,40}\b(?:tiada|belum ada)|tak jumpa|tidak jumpa|no data)\b.*\b(?:semak|tengok|tanya|catat|check)\b", _I | re.S)
_TADI = re.compile(r"\b(?:awak|anda|you)\b[^.\n?]{0,60}\b(?:sebut|cakap|kata|beritahu|tanya|said|mentioned)\w*\b[^.\n?]{0,60}\b(?:tadi|earlier|just now)\b", _I)
_PLATFORM = re.compile(r"RM\s?\d[^.\n]{0,40}\b(?:di|dalam|on|in) (?:Shopee|Lazada|TikTok Shop|Carousell|foodpanda|GrabFood|Lemon8|Mudah)\b|\b(?:di|dalam|on|in) (?:Shopee|Lazada|TikTok Shop|Carousell|foodpanda|GrabFood|Lemon8|Mudah)\b[^.\n]{0,40}RM\s?\d|\bcarian (?:Carousell|Shopee|Lazada)\b", _I)


GEO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "geo-data", "penduduk-belanja-2024.csv")
EJAAN = {"brp": "berapa", "brapa": "berapa", "mcm": "macam", "mcmana": "macam mana", "camne": "macam mana", "camna": "macam mana", "nk": "nak", "bukak": "buka", "xtau": "tak tahu", "xtahu": "tak tahu", "taktau": "tak tahu", "tau": "tahu", "klau": "kalau", "kalo": "kalau", "hrga": "harga", "utk": "untuk", "dgn": "dengan", "bisnis": "bisnes"}


@functools.lru_cache(maxsize=1)
def _nama_tempat():
    with open(GEO, encoding="utf-8", newline="") as f:
        return frozenset(r[k].lower() for r in csv.DictReader(f) for k in ("negeri", "parlimen", "dun") if len(r[k]) > 3)


def _dua_tempat(soalan):
    """Benar jika soalan membanding dua tempat yang dikenal, contohnya "shah alam atau klang", dalam huruf besar atau kecil."""
    m = re.search(r"([\w ]+?)\s+(?:atau|or|vs)\s+([\w ]+)", soalan.lower())
    hujung, mula = (m.group(1).split(), m.group(2).split()) if m else ([], [])
    return any(" ".join(hujung[-n:]) in _nama_tempat() for n in (1, 2, 3) if len(hujung) >= n) and any(" ".join(mula[:n]) in _nama_tempat() for n in (1, 2, 3))


def _dikira(k):
    return bool(k.untung or k.hasil)


def _dicari(k):
    return bool(k.web or any(x in k.kerja for x in (carian.CARI, kerja.CARI)))


def punya(cerita):
    """Benar jika dia menyebut peralatan, dapur atau gerainya sudah ada."""
    return bool(_PUNYA.search(cerita))


def bilangan(cerita):
    """Bilangan unit yang dia sendiri sebut, contohnya "50 bungkus"."""
    return {int(n) for n in _BILANGAN.findall(cerita) if int(n)}


def minat(k):
    """Benar jika salah satu pilihan disebut dalam ceritanya di luar ayat yang meminta perbandingan itu."""
    ayat = [a for a in re.split(r"(?<=[.!?])\s+|\n", k.cerita.lower()) if not re.search(r"\b(?:banding|beza|compare|versus|vs)", a)]
    return any(n in a for n in k.banding.get("nama", ()) for a in ayat)


def _ikut_syarat(k, teks):
    """Modal hampir sama dan tiada minat yang disebut: syarat bagi setiap pilihan, bukan pemenang."""
    return not k.banding or not k.banding["kecil"] or minat(k) or len(_SYARAT.findall(teks)) >= 2 and not _MENANG.search(teks)


def _awal(teks):
    """Perenggan pertama yang ada isi."""
    return next((b for b in teks.split("\n") if b.strip()), "")


# jenis: (kata kunci, perlu kerja penuh, isi wajib, [(semakan (k, teks) benar jika lulus, arahan jika gagal)])
JENIS = {
    "banding_modal": (re.compile(r"\b(?:banding\w*|beza\w*|compare|difference)\b[^.\n]{0,40}\b(?:modal|kos (?:mula|buka)|capital|start[- ]?up cost)\b|\bmodal\b[^.\n]{0,60}\b(?:berbanding|lawan|vs|versus)\b", _I), True,
                      "BANDING MODAL. Dia mahu jumlah modal bagi setiap pilihan, bukan harga bahan. Panggil banding_modal sekali dengan barang yang sama jenisnya bagi setiap pilihan: peralatan, bahan pusingan pertama, pembungkusan dan simpanan kecil. Angka yang tiada dalam data ialah andaian anda; jangan berhenti kerana data satu pilihan tiada. "
                      "Asasnya 30 unit bagi setiap pilihan melainkan dia menyebut bilangan lain, dan jawapan menyebut asas itu. Apa yang dia sudah ada, contohnya periuk, dapur atau gerai, bernilai RM0 dan tidak ditanya lagi; masukkan hanya alat yang belum ada. "
                      "Yang wajib hanya ini: kedua-dua jumlah dalam perenggan pertama dengan perkataan \"andaian\", dan sebab bezanya seperti yang alat itu beri. Selebihnya bebas: susun mengikut keadaan dia, dan jangan senaraikan semula setiap barang. "
                      "Ikut kesimpulan alat itu. Jika bezanya kecil, katakan modal bukan penentu: jika dia sudah menyebut minat pada satu pilihan, condong kepadanya; jika tidak, jangan umumkan pemenang, tetapi beri syarat bagi setiap satu (\"pilih ini jika...\"). Tambah satu idea yang bermula dengan \"Satu idea:\". Jika bahagian terbesar ialah peralatan dan dia belum menyebutnya, soalan penutup bertanya sama ada dia sudah memilikinya.",
                      [(lambda k, t: bool(k.banding) and len(_RM.findall(_awal(t))) >= 2, "Dia minta banding modal, tetapi perenggan pertama tiada jumlah modal bagi kedua-dua pilihan. Panggil banding_modal dengan barang yang sama jenisnya bagi setiap pilihan (angka tanpa data ialah andaian), kemudian mulakan jawapan dengan kedua-dua jumlah itu dan perkataan \"andaian\"."),
                       (lambda k, t: not k.banding or not k.banding["kecil"] or bool(_KECIL.search(t)), "Beza modalnya kecil berbanding andaian yang dipakai. Katakan modal hampir sama dan bukan penentu, kemudian beri sebab lain untuk memilih."),
                       (_ikut_syarat, "Modal hampir sama dan dia belum menyatakan minat, jadi jangan umumkan pemenang. Beri syarat bagi setiap pilihan: \"pilih yang ini jika...\", \"pilih yang itu jika...\"."),
                       (lambda k, t: not k.banding or bool(_IDEA.search(t)), "Tiada idea segar. Tambah satu ayat yang bermula dengan \"Satu idea:\", lahir daripada pilihan itu sendiri dan tanpa angka baharu."),
                       (lambda k, t: not k.banding or not k.banding.get("asas") or bool(re.search(r"(?<![\d.,])%d(?![\d.,]*\d)" % k.banding["asas"], t)), "Sebut asas kiraan itu, iaitu berapa unit bagi setiap pilihan."),
                       (lambda k, t: not k.banding or not punya(k.cerita) or not _TANYA_PUNYA.search(t), "Dia sudah memberitahu peralatannya ada. Buang soalan itu dan tanya perkara lain yang mengubah keputusan."),
                       (lambda k, t: not k.banding or all(k.banding["besar"] in a.lower() for a in re.split(r"(?<=[.!?])\s+|\n", t) if _TERBESAR.search(a)), "Anda menyebut perkara yang salah sebagai bahagian yang paling besar atau paling mengubah jumlah modal. Guna bahagian terbesar yang diberi oleh banding_modal.")]),
    "tunai": (re.compile(r"cash ?flow|aliran tunai|baki duit|duit (?:habis|cukup)|modal .*(?:tahan|cukup)", _I), True,
              "ALIRAN DUIT. Jika harga, kos seunit dan bilangan jualan sudah ada, panggil kira_untung SEKARANG dengan bulan 3 dan modalnya; jangan tawarkan untuk mengira. Isi wajib: untung kasar sebulan, baki duit hujung bulan pertama dan bulan ketiga, dan sebutan bahawa kos tetap belum ditolak jika ia belum diketahui. "
              "Modal bahan dinilai mengikut pusingan: berapa hari stok boleh dibeli dengan modal itu sebelum duit jualan masuk, bukan kos bahan sebulan penuh sekali gus.",
              [(lambda k, t: k.penyata or not k.angka_ada, "Angka sudah cukup tetapi aliran duit belum dikira. Panggil kira_untung dengan bulan 3 serta harga, kos, bilangan dan modal yang dia beri, kemudian tulis untung kasar dan baki duitnya."),
               (lambda k, t: not k.penyata or len(_RM.findall(t)) >= 2, "Hasil aliran duit tiada dalam jawapan. Tulis untung kasar sebulan dan baki duit.")]),
    "untung": (re.compile(r"\b(?:untung|rugi|berbaloi|profit)\b[^.\n]{0,15}\b(?:tak|ke|tidak|or not)\b\s*\??", _I), True,
               "UNTUNG ATAU RUGI. Panggil kira_untung dengan harga dan kos yang dia beri. Ayat pertama: untung atau rugi, dan berapa RM seunit. Kemudian satu cara membaikinya: harga paling rendah yang tidak rugi, atau kos yang patut dikurangkan.",
               [(lambda k, t: _dikira(k) or not k.angka_ada, "Dia memberi harga dan kos tetapi anda belum mengira. Panggil kira_untung, kemudian jawab untung atau rugi dan jumlah seunit dalam ayat pertama.")]),
    "perubahan": (re.compile(r"\b(?:kalau|jika|bagaimana kalau|macam ?mana kalau|what if|if)\b[^.\n]{0,40}\b(?:harga|kos|jualan|sewa|price|cost|sales)\b[^.\n]{0,25}\b(?:naik|turun|tambah|kurang|jatuh|up|down|drop\w*|increase\w*)\b", _I), True,
                  "JIKA SESUATU BERUBAH. Guna angka yang sudah ada dalam perbualan ini; jangan minta semula. Panggil kira_untung dengan medan perubahan yang dia sebut (beza atau peratus). Isi wajib: untung seunit dan untung sebulan sebelum dan selepas, dan berapa banyak jualan boleh turun sebelum hasilnya sama seperti sekarang. Jika tiada angka langsung dalam perbualan, beri satu contoh kiraan bertanda andaian.",
                  [(lambda k, t: _dikira(k), "Kesan perubahan itu belum dikira. Guna harga, kos dan jualan daripada perbualan ini, panggil kira_untung dengan medan perubahan, dan tulis hasil sebelum dan selepas."),
                   (lambda k, t: bool(_RM.search(t)), "Jawapan tiada jumlah RM. Tulis untung sebelum dan selepas perubahan itu.")]),
    "modal": (re.compile(r"\b(?:berapa modal|modal berapa|berapa kos (?:mula|buka)|kos (?:mula|buka)[^.\n]{0,30}berapa|how much (?:capital|to start)|start[- ]?up cost)\b", _I), True,
              "BERAPA MODAL. Ayat pertama ialah satu jumlah atau julat RM. Kira dengan alat kira: peralatan, bahan pusingan pertama, pembungkusan dan simpanan kecil, dan namakan langkah akhirnya jumlah_modal. Setiap angka yang bukan daripada data atau sumber diisytiharkan andaian, dan ayat yang memakainya menyebut \"andaian\". Kemudian pecahan pendek, perkara yang belum termasuk seperti sewa, dan cara mula dengan lebih murah.",
              [(lambda k, t: bool(_RM.search(_awal(t))), "Dia bertanya berapa modal, tetapi ayat pertama tiada jumlah RM. Mulakan dengan jumlah atau julat itu dan sebut \"andaian\" dalam ayat yang sama jika ia dibina daripada andaian.")]),
    "tempat": (re.compile(r"\b(?:kawasan|tempat|lokasi|daerah|bandar) mana\b|\bdi mana (?:nak|patut|sesuai)|\bwhich (?:area|place|location)\b", _I), True,
               "MEMILIH TEMPAT. Panggil data_kawasan bagi setiap tempat yang dia sebut. Pilih satu dahulu dan terangkan sebabnya dengan penduduk atau belanja isi rumah, kemudian sebut keadaan yang akan menukar pilihan itu. Data itu tentang orang yang tinggal di situ, bukan bilangan pembeli, jadi jangan kata permintaannya kuat. Akhiri dengan satu cara murah menguji tempat itu.",
               [(lambda k, t: any(x == kerja.KAWASAN for x in k.kerja), "Anda belum melihat data tempat itu. Panggil data_kawasan bagi setiap tempat, kemudian pilih satu."),
                (lambda k, t: bool(_PILIH.search(t)), "Dia meminta pilihan. Pilih satu tempat dahulu dengan sebabnya, dan sebut bila pilihan itu akan berubah.")]),
    "pesaing": (re.compile(r"\b(?:siapa|apa|senarai|who)\b[^.\n]{0,25}\b(?:pesaing|competitors?|saingan)\b|\bpesaing\b[^.\n]{0,20}\b(?:siapa|apa)\b", _I), True,
                "SIAPA PESAING. Cari di internet jika data kita tiada. Isi wajib: beberapa nama yang benar-benar dijumpai dalam sumber, jenis pesaing lain termasuk pilihan tidak membeli langsung, dan satu cara menyemak pesaing dalam kawasannya. Jangan reka nama; jika carian tidak memberi nama, katakan begitu.",
                [(lambda k, t: _dicari(k), "Anda belum mencari. Cari pesaing itu dalam data atau internet dahulu, kemudian jawab.")]),
    "harga": (re.compile(r"\bharga\b[^.\n]{0,40}\bberapa\b|\bberapa harga\b|\bharga pasaran\b|\bhow much (?:is|are|does)\b", _I), True,
              "HARGA PASARAN. Mulakan dengan satu julat bagi jenis yang paling biasa. Selepas itu paling banyak dua jenis lain, dari murah ke mahal, tanpa julat yang bertindih atau bercanggah. Jangan sebut platform bersama harga. Akhiri dengan maksudnya jika dia mahu menjualnya. Jika data dan carian kedua-duanya tiada, katakan tiada data dan minta dia semak satu harga yang jelas di tempatnya.",
              [(lambda k, t: bool(_RM.search(_awal(t))) or not k.data and not k.wang_sumber and bool(_MINTA_SEMAK.search(t)), "Dia bertanya harga, tetapi ayat pertama tiada harga. Mulakan dengan satu julat RM daripada angka yang ada sumber, kemudian tulis semula jawapan penuh."),
               (lambda k, t: len({x.replace(" ", "") for x in _RM.findall(t)}) <= 7, "Terlalu banyak harga dan sesetengahnya mungkin bercanggah. Tinggalkan satu julat utama dan paling banyak dua jenis lain, dari murah ke mahal, dan pastikan setiap julat selari."),
               (lambda k, t: not _PLATFORM.search(t), "Jangan sebut nama platform bersama harga. Tulis harganya sahaja.")]),
    "jualan": (re.compile(r"\b(?:semalam|hari ini|tadi|minggu (?:ini|lepas)|yesterday|today)\b[^.\n]{0,30}\b(?:jual|terjual|laku|dapat|sold|made)\b[^.\n]{0,40}\d|\b(?:terjual|sold)\b[^.\n]{0,10}\d", _I), False,
               "JUALAN YANG SUDAH BERLAKU. Guna angkanya: panggil catat_jualan, sebut jumlah itu dan purata RM seunit yang alat itu beri. Jelaskan ia jualan, belum untung. Kemudian satu perkara berguna untuk dibuat esok, dan tanya satu perkara sahaja, contohnya kos seunit. Jika jualan itu belum dicatat, tawarkan untuk mencatatnya. Jangan balas dengan soalan sahaja.",
               [(lambda k, t: bool(re.search(r"\d", t)) and len(t.split()) >= 8, "Dia memberi angka jualan sebenar tetapi jawapan tidak memakainya. Sebut jualannya, purata seunit, satu langkah untuk esok dan satu soalan.")]),
    "idea": (re.compile(r"\b(?:tak|tidak|x) ?tahu\b[^.\n]{0,20}\b(?:jual|buat|niaga|bisnes)\b|\bnak jual apa\b|\bapa (?:yang )?(?:sesuai|patut|boleh)\b[^.\n]{0,20}\bjual\b|\bidea (?:bisnes|jualan|niaga)\b|\bwhat (?:should|can) i sell\b", _I), False,
             "MENCARI IDEA. Beri dua atau tiga contoh barang atau khidmat yang munasabah dengan modalnya, setiap satu dengan sebab yang pendek, sebagai pendapat. Kemudian tanya satu soalan tentang kemahiran atau alat yang dia sudah ada supaya boleh memilih. Jangan bertanya tanpa memberi contoh.",
             [(lambda k, t: bool(_CONTOH.search(t)) or t.count("\u2022") >= 2, "Dia meminta idea tetapi tiada satu pun contoh. Beri dua atau tiga contoh yang muat dengan modalnya, kemudian satu soalan.")]),
    "mula": (re.compile(r"\bhow\b(?! (?:much|many))|\b(?:macam ?mana|bagaimana|camne|mcm ?mana)\b[^.\n]{0,20}\b(?:nak|mula|buat|jual|buka)\b|\bcara (?:nak |untuk )?(?:mula|jual|buka|buat)\b|\b(?:nak|mahu) mula\b[^.\n]*\b(?:macam ?mana|bagaimana|how)\b", _I), False,
             "CARA MULA. Dia bertanya caranya, jadi beri jalannya: dua atau tiga langkah pertama yang kecil, dengan bilangan dan tempoh, contohnya berapa dibuat dan kepada siapa ditawarkan, dan tanda bila patut diteruskan. Kemudian satu soalan jika perlu. Jangan bertanya tanpa memberi langkah.",
             [(lambda k, t: bool(_LANGKAH.search(t)), "Dia bertanya cara mula tetapi tiada langkah. Beri dua atau tiga langkah kecil yang boleh dibuat minggu ini.")]),
}


NAMA = {"banding_modal": "Banding modal", "tunai": "Aliran duit", "untung": "Untung atau rugi", "perubahan": "Jika sesuatu berubah", "modal": "Berapa modal", "tempat": "Memilih tempat", "pesaing": "Siapa pesaing",
        "harga": "Harga pasaran", "jualan": "Jualan yang sudah berlaku", "idea": "Mencari idea", "mula": "Cara mula"}  # untuk papan corak soalan
BELUM = "Belum dikenal"


def kenal(soalan):
    """Jenis soalan, paling banyak `MAKS`, mengikut susunan `JENIS`."""
    soalan = re.sub(r"\w+", lambda m: EJAAN.get(m.group(0).lower(), m.group(0)), soalan)
    out = [n for n, (kata, _, _, _) in JENIS.items() if kata.search(soalan) or n == "tempat" and _dua_tempat(soalan)]
    if len(re.findall(r"\d[\d,.]*", soalan)) < 2:  # "untung tak?" tanpa harga dan kos ialah minta pendapat, bukan kiraan
        out = [n for n in out if n != "untung"]
    return ([n for n in out if n != "mula"] or out)[:MAKS]  # "macam mana cash flow" ialah soalan duit, bukan cara mula


def perlu_kerja(soalan):
    return any(JENIS[n][1] for n in kenal(soalan))


def blok(jenis):
    return "" if not jenis else "\n\nISI WAJIB BAGI SOALAN INI (jangan sebut senarai ini; ia mengatasi arahan umum tentang senarai dan tawaran):\n" + "\n".join("- " + JENIS[n][2] for n in jenis)


def semak(jenis, k, teks, ada_sejarah):
    """Arahan pembetulan bagi titik semak yang gagal."""
    isu = [arahan for n in jenis for lulus, arahan in JENIS[n][3] if not lulus(k, teks)]
    if not ada_sejarah and _TADI.search(teks):
        isu.append("Ini mesej pertama, jadi dia belum menyebut apa-apa \"tadi\". Buang rujukan itu, atau tulis \"dalam sembang lain\" jika ia benar-benar mengubah jawapan.")
    return isu
