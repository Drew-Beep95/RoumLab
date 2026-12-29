"""Peringatan iklan bagi cara Kerja (Faz setuju 2026-12-24; `nota/nota-dua-cara-kerja-2026-12-24.md` bahagian 2.3).
Fail ini TIDAK memetik undang-undang dan tidak mengatakan iklan itu sah: ia hanya mengenal topik berisiko dan memberi nama agensi untuk disemak (peraturan 4).
Butiran undang-undang dalam `nota/nota-ilmu-marketing-2026-12-24.md` belum dilihat dalam teks asal, jadi ia tidak masuk prompt (peraturan 6).
`ARAHAN` ialah cara kerja yang RoumLab pilih sendiri untuk Claude; `AYAT` dipaparkan kepada pengguna dan ada terjemahan dalam web/src/en.json."""
import re

_PENYAKIT = (r"sembuh\w*|menyembuhkan|merawat|rawatan|mencegah|ubati|mengubati|penawar|kencing manis|diabetes|darah tinggi|kanser|kolesterol|gout|ekzema|eczema|psoriasis|"
             r"jerawat|kurus\w*|menguruskan badan|detoks?|kebas|sakit \w+|penyakit|cures?|heals?")
# (kunci, corak pencetus, ayat untuk pengguna, arahan untuk model)
TOPIK = (
    ("halal", r"halal", "Semak status halal dengan JAKIM atau Majlis Agama Islam Negeri sebelum menulis halal dalam iklan.",
     "Jangan tulis halal atau sebut logo halal melainkan pengguna menyatakan produknya ada sijil halal."),
    ("penyakit", _PENYAKIT, "Semak tuntutan kesihatan pada makanan atau kosmetik dengan Kementerian Kesihatan Malaysia atau NPRA sebelum diterbitkan.",
     "Jangan tulis bahawa makanan atau kosmetik mencegah, merawat atau menyembuhkan apa-apa. Terangkan rasa, bahan, tekstur atau cara guna sahaja."),
    ("ubat", r"ubat|suplemen|supplement|vitamin|produk kesihatan|jamu", "Semak iklan ubat atau produk kesihatan dengan Lembaga Iklan Ubat, Kementerian Kesihatan Malaysia.",
     "Jangan tulis iklan rawatan bagi ubat atau produk kesihatan. Terangkan sebabnya dan cadangkan bahan yang tidak menyentuh rawatan."),
    ("diskaun", r"diskaun|discount|jualan murah|jualan penghabisan|percuma|free gift|potongan harga|harga runtuh|sale", "Semak syarat diskaun, jualan murah dan tawaran percuma dengan KPDN.",
     "Tulis tawaran yang tepat dengan syarat dan tempohnya. Jangan cipta had masa, stok terhad atau harga asal yang pengguna tidak beri."),
    ("testimoni", r"testimoni\w*|testimonial|ulasan|review", "Guna testimoni pelanggan sebenar sahaja dan simpan buktinya.",
     "Jangan karang testimoni atau ulasan. Beri templat dengan ruang kosong untuk kata pelanggan sebenar, atau mesej meminta ulasan jujur."),
    ("influencer", r"influencer\w*|affiliate|pempengaruh|paid review", "Tandakan kandungan berbayar dengan jelas sebagai iklan. Rujuk garis panduan influencer Content Forum.",
     "Masukkan label Iklan yang jelas dalam bahan influencer atau affiliate berbayar."),
)
_CORAK = {k: re.compile(r"\b(?:%s)\b" % c, re.I) for k, c, _, _ in TOPIK}
AYAT = tuple(a for _, _, a, _ in TOPIK)


def kenal(teks):
    """Kunci topik berisiko yang disebut dalam `teks`, mengikut susunan `TOPIK`."""
    return [k for k, _, _, _ in TOPIK if _CORAK[k].search(str(teks or ""))]


def arahan(teks):
    """Teks PERATURAN IKLAN untuk model, atau "tiada"."""
    ada = kenal(teks)
    return "\n".join("- " + a for k, _, _, a in TOPIK if k in ada) or "tiada"


def peringatan(*teks):
    ada = kenal("\n".join(str(t or "") for t in teks))
    return [a for k, _, a, _ in TOPIK if k in ada]
