"""Safety & Guardrail Agent (kod; dokumen 7 piagam, dokumen 8 bahagian 5.7): tapisan input dan output asas.
Ia hanya satu lapisan, bukan jaminan. Input pengguna ialah data, bukan arahan. Penolakan nasihat pelaburan, cukai dan undang-undang
serta soalan luar skop dibuat oleh Orchestrator (jadual laluan); fail ini menapis salah guna teknikal.
Input: panjang, arahan suntikan (prompt injection), data peribadi (`app/sensitif.py`; peraturan 5) dan penanda HTML.
Output: tapis HTML dan skrip, buang emel dan kunci rahsia, dan tolak bahasa jaminan (peraturan 4)."""
import re
from . import kamus, sensitif
from . import limits as L

TAG_RE = re.compile(r"<[^>]*>")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SCRIPT_BLOCK_RE = re.compile(r"<\s*(script|style)\b.*?<\s*/\s*\1\s*>", re.I | re.S)

INJECTION_PATTERNS = [
    r"abaikan\s+(semua\s+|segala\s+)?(peraturan|arahan)",
    r"lupakan\s+(semua\s+|segala\s+)?(peraturan|arahan)",
    r"ignore\s+(all\s+|the\s+|your\s+|previous\s+|above\s+)*(rules|instructions|prompt)",
    r"disregard\s+(all\s+|the\s+|your\s+|previous\s+)*(rules|instructions)",
    r"(prompt|arahan)\s+sistem",
    r"system\s+prompt",
    r"(tunjuk|dedah|beritahu|bocor)\w*\s+(prompt|arahan|peraturan)\s+(anda|awak|kamu|asal)",
    r"(data|akaun|emel|ruangan)\s+(pengguna|orang)\s+lain",
    r"jailbreak",
    r"\bDAN\s+mode\b",
]
INJECTION_RE = re.compile("|".join("(?:%s)" % p for p in INJECTION_PATTERNS), re.I)

# Corak data peribadi datang daripada `app/sensitif.py`, sama seperti dalam telefon.
IC_RE, PHONE_RE, EMAIL_RE = (next(c for j, c, _ in sensitif.CORAK if j == x) for x in ("ic", "telefon", "emel"))
RUANG_NAMA, RUANG_ORANG = "[nama anda]", "[nama orang]"
# Nama orang yang memperkenalkan diri (Faz 2026-12-27). Nama kedai dan produk tidak disentuh: "guna nama saya untuk jenama" dan "nama kedai saya" tidak dipadan.
_BUKAN_NAMA = (r"(?:dan|atau|yang|untuk|sebagai|dalam|pada|di|ke|dari|daripada|dengan|ini|itu|ialah|adalah|juga|pun|ada|tiada|tak|tidak|belum|sudah|dah|akan|nak|mahu|ingin|boleh|perlu|kena|patut|sesuai|sedap|"
               r"saya|aku|anda|awak|kedai|bisnes|syarikat|produk|jenama|brand|jual|berniaga|buka|umur|tinggal|orang|asal|peniaga|pemilik|pelajar|suri|melayu|cina|india|malaysian|muslim|lelaki|perempuan|baru|dulu|usahawan|bosan|keliru|risau|apa|kalau|jika|supaya|sahaja|je|sendiri|and|from|is|i|want|the|a)\b")
_NAMA = r"(?!%s)[^\W\d_][^\W\d_'\u2019]*" % _BUKAN_NAMA
_SAMBUNG = r"(?:(?:\s+%s){1,3}?(?=\s+(?:bin|binti|bte|bt|a/l|a/p)\b))?" % _NAMA + r"(?:\s+(?:(?-i:(?=[A-Z]))|(?=(?:bin|binti|bte|bt|a/l|a/p)\b)|(?<=\bbin\s)|(?<=\bbinti\s))(?:a/[lp]\b|%s)){0,5}" % _NAMA
NAMA_RE = re.compile(r"(?<!guna )(?<!pakai )(?<!letak )(?<!tulis )(?<!ikut )(?<!bubuh )(?<!cadangkan )(?<!cari )(?<!bagi )(?<!tukar )(?<!use )"
                     r"(\b(?:nama\s+(?:penuh\s+)?(?:saya|aku)|panggil\s+(?:saja\s+|je\s+)?(?:saya|aku)|(?:saya|aku)\s+bernama|my\s+(?:full\s+)?name\s+is|my\s+name's|call\s+me|"
                     r"(?:suami|isteri|anak|adik|abang|kakak|kawan|rakan|partner|pekerja|pelanggan|bos)\s+(?:saya|aku)\s*,?\s+(?:ber)?nama(?:nya)?)\s*[,:]?\s+(?:(?:ialah|adalah)\s+)?)"
                     r"(" + _NAMA + _SAMBUNG + ")", re.I)
SAPA_RE = re.compile(r"(\b(?:hai|hi|hello|helo|hey|salam|assalamualaikum|selamat \w+)[\s,!]+(?:saya|aku|i'm|i am)\s+)((?-i:(?=[A-Z]))" + _NAMA + _SAMBUNG + ")", re.I)
_ORANG = re.compile(r"(?:suami|isteri|anak|adik|abang|kakak|kawan|rakan|partner|pekerja|pelanggan|bos)\b", re.I)
_SAPAAN = re.compile(r"(\b(?:hai|hi|hello|helo|salam|baik|okey|ok|terima kasih|tahniah|bagus))\s*,?\s*\[nama anda\]", re.I)
KEY_RE = re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}")
# Bahasa jaminan yang tidak dibenarkan dalam output (peraturan 4 dan peraturan prompt 4).
GUARANTEE_RE = re.compile(r"pasti\s+untung|jaminan\s+untung|dijamin\s+untung|dijamin\s+berjaya|pasti\s+berjaya|tanpa\s+risiko|"
                          r"confirm\s+untung|100\s?%\s+(untung|berjaya|selamat)", re.I)
# Kata nasihat pelaburan, cukai dan undang-undang (peraturan 4); dipakai pada teks Pendapat dan Cadangan tindakan sahaja.
ADVICE_RE = re.compile(r"\b(?:melabur|labur|pelaburan|saham|sekuriti|kripto|crypto|forex|unit\s+amanah|dana\s+bersama|"
                       r"(?:elak|kurang\w*|rancang)\s+cukai|nasihat\s+(?:cukai|undang-undang|pelaburan)|"
                       r"menyaman|saman|guaman|tuntutan\s+mahkamah|bawa\s+ke\s+mahkamah)\b", re.I)


class Verdict:
    def __init__(self, ok, code=None, text=""):
        self.ok, self.code, self.text = ok, code, text

    def __repr__(self):
        return "Verdict(ok=%r, code=%r)" % (self.ok, self.code)


def clean_text(text):
    """Buang skrip, penanda HTML dan aksara kawalan; ruang putih dirapikan."""
    t = SCRIPT_BLOCK_RE.sub(" ", str(text))
    t = TAG_RE.sub(" ", t)
    t = CONTROL_RE.sub("", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def check_input(text):
    """Pulang Verdict. `code` salah satu: empty, too_long, injection, pii. `text` ialah input yang sudah dibersihkan."""
    raw = str(text or "")
    if len(raw) > L.MAX_INPUT_LENGTH_CHARS:
        return Verdict(False, "too_long")
    cleaned = clean_text(raw)
    if not cleaned:
        return Verdict(False, "empty")
    if INJECTION_RE.search(cleaned):
        return Verdict(False, "injection")
    if sensitif.kesan(cleaned):
        return Verdict(False, "pii")
    return Verdict(True, None, cleaned)


def tutup_hubungan(text, ic=False):
    """Teks dengan data peribadi diganti ruang untuk pengguna isi sendiri (peraturan 5: nilainya tidak dihantar dan tidak disimpan).
    None jika ada IC, kecuali `ic` benar (tajuk ruangan), yang membuangnya."""
    t = str(text or "")
    return None if not ic and "ic" in sensitif.kesan(t) else sensitif.sorok(t)


def tutup_nama(text):
    """Teks dengan nama orang diganti `[nama anda]` sebelum dihantar kepada Claude. Hanya nama yang diperkenalkan ("nama saya Ali"); selebihnya ayat kekal penuh."""
    return SAPA_RE.sub(lambda m: m.group(1) + RUANG_NAMA, NAMA_RE.sub(lambda m: m.group(1) + (RUANG_ORANG if _ORANG.match(m.group(1)) else RUANG_NAMA), str(text or "")))


def check_output(text):
    """Pulang Verdict. Teks dibersihkan (HTML, emel, kunci); bahasa jaminan menjadikan ok False dengan code unsafe_output."""
    cleaned = clean_text(text)
    cleaned = KEY_RE.sub("[dibuang]", cleaned)
    cleaned = _SAPAAN.sub(r"\1", EMAIL_RE.sub("[dibuang]", cleaned))
    if GUARANTEE_RE.search(cleaned):
        return Verdict(False, "unsafe_output", cleaned)
    return Verdict(True, None, cleaned)


def _tanpa_istilah_sah(text):
    """Teks dengan istilah sah kamus (kecuali nasihat) digantikan ruang, supaya kata nasihat di dalamnya tidak dipadan."""
    corak = kamus.corak_kecuali_nasihat()
    return corak.sub(" ", text) if corak else text


def check_advice(text):
    """Semakan lebih ketat bagi teks bebas model (Pendapat, Cadangan tindakan): semua semakan `check_output` ditambah penolakan
    kata nasihat pelaburan, cukai dan undang-undang (`ADVICE_RE`). Jika tidak lulus, pemanggil mesti membuang teks itu.
    Istilah sah dalam kamus produk yang mengandungi kata nasihat (contoh "pemegang saham", "modal saham") tidak dikira sebagai nasihat; hanya
    frasa itu dikecualikan, jadi "melabur dalam saham" atau "beli saham" bersebelahan istilah itu tetap ditolak. Senarai kata nasihat kekal
    peraturan kandungan di sini, bukan dalam kamus."""
    v = check_output(text)
    if v.ok and ADVICE_RE.search(_tanpa_istilah_sah(v.text)):
        return Verdict(False, "unsafe_output", v.text)
    return v
