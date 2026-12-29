"""Pengecaman niat cara Kerja (laluan C; Faz setuju 2026-12-24, `nota/nota-dua-cara-kerja-2026-12-24.md`). Kod sahaja, tiada model.
Fakta: pengguna mahu tahu apa yang benar. Kerja: pengguna mahu sesuatu ditulis, direka, dirancang, dinilai atau dibaiki, atau cara mengurus pelanggan dan promosi.
Bila kedua-duanya tiada, Orchestrator meneruskan peraturan lama dan pengelas Haiku menentukan."""
import re

_BAHAN = (r"poster|caption|kapsyen|slogan|tagline|nama|logo|warna|skrip|video|iklan|fly(?:er|ier)|risalah|banner|bunting|sepanduk|brochure|brosur|hashtag|hook|copywriting|ayat|"
          r"deskripsi|kandungan|content|konten|post|posting|reels?|kempen|campaign|promosi|promo|tawaran|pakej|mesej|whatsapp|emel|email|menu|papan tanda|pembungkusan|packaging|"
          r"label|jenama|brand|branding|testimoni|testimonial|ulasan|balasan|surat|pitch|(?:pelan|strategi|plan) (?:pemasaran|marketing|jualan|media sosial)")
_BUAT = (r"tulis\w*|karang\w*|reka|rekakan|rekabentuk|buat|buatkan|buatlah|hasilkan|sediakan|siapkan|jana|janakan|cadang|cadangkan|cadangan|rancang|rancangkan|susun|susunkan|cipta|ciptakan|"
         r"write|create|design|make|suggest|plan")
_JARAK = r"[ \t]+(?:(?!berapa\b)[\w-]+[ \t]+){0,4}"  # bahan mesti dekat dengan kata kerja, dalam ayat yang sama
# Topik yang jawapannya mesti benar atau terkawal (peraturan 2 dan 4). Ia hanya menjadi Kerja bila ayat bermula dengan arahan jelas ("Rancang kempen dan berapa kosnya").
_TOPIK_FAKTA = re.compile(r"\b(?:berapa|kos|modal|untung|margin|pasaran|pembekal|supplier|lesen|permit|peraturan|undang-undang|akta|cukai|sst|ssm|sdn bhd|daftar|mendaftar|pendaftaran|"
                          r"pinjaman|loan|hutang|geran|grant|kontrak|insurans|takaful|labur|melabur|pelaburan|saham|how much|cost)\b", re.I)
_KIRA = re.compile(r"\b(?:perjanjian|kontrak|agreement|wasiat|surat saman|unjuran|kiraan|pengiraan|laporan|titik pulang|break ?even)\b", re.I)  # kerja kod sedia ada, dan dokumen undang-undang yang tidak dikarang (peraturan 4)
_FAKTA = re.compile(r"^\W*(?:berapa|apa itu|apa maksud|apakah maksud|bila|siapa|di mana|senaraikan|how much|what is)\b", re.I)
_BISNES = re.compile(r"\b(?:buka|mula|mulakan|memulakan|buat)\s+(?:satu\s+)?(?:bisnes|kedai|servis|perniagaan|syarikat)\b", re.I)  # "nak buat bisnes banner" ialah soalan pasaran
_ARAHAN = re.compile(r"^\W*(?:(?:tolong|sila|boleh|bolehkah|please|hai|ok|okay|awak|anda)\W+){0,3}(?:%s)%s(?:%s)\b" % (_BUAT, _JARAK, _BAHAN), re.I)
_PINTA = re.compile(r"\b(?:%s)%s(?:%s)\b" % (_BUAT, _JARAK, _BAHAN), re.I)
_MAHU = re.compile(r"\b(?:nak|mahu|bagi|beri|perlukan|need)[ \t]+(?!buka|jual|mula)(?:[\w-]+[ \t]+){0,2}(?:%s|idea)\b" % _BAHAN, re.I)
_SESUAI = re.compile(r"\b(?:nama|warna|slogan|tagline|logo|tema|gaya|reka bentuk|caption)\b.*\b(?:sesuai|elok|menarik|sedap|terbaik|patut|cantik)\b|"
                     r"\b(?:sesuai|elok|menarik|sedap|terbaik|patut|cantik)\b.*\b(?:nama|warna|slogan|tagline|logo|tema|reka bentuk|caption)\b", re.I | re.S)
_URUS = re.compile(r"\b(?:macam ?mana|bagaimana|cara|tips?|idea|how to)\b.*\b(?:tarik|menarik|layan|melayan|pujuk|dapatkan|mendapatkan|kekalkan|tambah|balas|membalas|urus|uruskan|handle|naikkan|tingkatkan|"
                   r"lariskan|pasarkan|memasarkan|promosikan|promosi|mempromosikan|iklankan|kenalkan|jenamakan|attract)\b.*\b(?:pelanggan|customers?|pembeli|followers?|pengikut|aduan|komen|ulasan|review|"
                   r"produk|jenama|kedai|bisnes|perniagaan|gerai|jualan|sales)\b", re.I | re.S)
_PILIH = re.compile(r"\b(?:patut|perlu|elok|should)\b.*\b(?:guna|gunakan|pakai|pilih|letak|use)%s(?:%s)\b" % (_JARAK, _BAHAN), re.I | re.S)  # "patut ke saya guna pembungkusan kertas?"
_ELOK = r"\b(?:okay|okey|ok|kemas|cantik|menarik|elok|jelas|bagus|sesuai)\s*(?:ke|tak|tidak|kah)\b"
_NILAI = re.compile(r"\b(?:%s)\b.*%s|%s.*\b(?:%s)\b|\b(?:semak|baiki|perbaiki|betulkan|nilaikan|kritik)\b.*\b(?:%s)\b" % (_BAHAN, _ELOK, _ELOK, _BAHAN, _BAHAN), re.I | re.S)
_ULANG = re.compile(r"\b(?:pendekkan|panjangkan|ringkaskan|terjemah\w*|translate|versi|shorten|rewrite|tulis semula|buat semula)\b", re.I)
_UBAH = re.compile(r"\b(?:lagi|tadi|tukar|ubah|baiki|betulkan|tambah|buang|ganti|lebih|kurangkan|cuba lagi|yang (?:pertama|kedua|ketiga|keempat|kelima|atas|bawah)|nombor \d)\b", re.I)


def fakta(q):
    """Soalan tentang apa yang benar atau terkawal: bermula dengan berapa, bila dan sebagainya, atau menyentuh kos, lesen, pinjaman dan lain-lain tanpa arahan jelas untuk membuat sesuatu."""
    return bool(_FAKTA.search(q) or _KIRA.search(q)) or bool(_TOPIK_FAKTA.search(q) and not _ARAHAN.search(q))


def kerja(q):
    """Benar jika soalan ini sendiri jelas meminta kerja."""
    s = _BISNES.sub("jual", q)
    if fakta(s):
        return False
    return any(p.search(s) for p in (_PINTA, _MAHU, _SESUAI, _URUS, _PILIH, _NILAI))


def sambungan(q, terakhir):
    """Benar jika soalan ini membaiki jawapan terakhir dalam ruangan. `terakhir` ialah "kerja", "fakta" atau None."""
    if terakhir is None or fakta(q):
        return False
    return bool(_ULANG.search(q)) or (terakhir == "kerja" and bool(_UBAH.search(q)))


# "Pelaburan untuk buka kedai" bermaksud modal; "pelaburan dalam francais" kekal ditolak (peraturan 4).
_MODAL = re.compile(r"\bpelaburan(?=\s+(?:awal\s+|permulaan\s+)?(?:untuk|nak|bagi|jika|kalau|kalau nak|jika nak)\s+(?:nak\s+)?(?:buka|membuka|mula|mulakan|memulakan)\b)", re.I)
_LABUR = re.compile(r"\b(?:saham|unit amanah|dana|pulangan|emas|hartanah|kripto|crypto|forex|labur|melabur|pelabur|nasihat|skim)\b", re.I)
_JAMIN = re.compile(r"\bjaminan\s+(?:wang (?:di)?kembali\w*|(?:pe)?mulangan wang|pulangan wang|bayaran balik|kualiti|kesegaran|kepuasan|waranti|asli|tulen|puas hati|100% (?:halal|asli|tulen|segar|puas hati)|\d+\s*(?:hari|minggu|bulan|tahun))\b", re.I)


def jernih(q):
    """Soalan dengan "pelaburan" bermaksud modal ditukar kepada "modal", untuk laluan dan carian data sahaja. Teks pengguna yang disimpan tidak diubah."""
    return q if _LABUR.search(q) else _MODAL.sub("modal", q)


def tanpa_jaminan_barang(q):
    return _JAMIN.sub(" ", q)
