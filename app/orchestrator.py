"""Orchestrator Agent (dokumen 7 bahagian 3.2): kata kunci (kod) dahulu, pengelas Haiku sebagai sandaran.
Laluan mengikut jadual padanan dokumen 1 bahagian 3.1: `A`, `B`, `C`, `out_of_scope`, `rejected`. Orchestrator TIDAK menjawab sendiri.
Tiga isyarat tambahan pada `Route` (bukan laluan baharu): `needs_projection` (kata kunci unjuran, dokumen 7 kemahiran 9), `compare`
([industri1, industri2] bila dua industri berbeza disebut bersama kata banding; lalai laluan A, kata nasihat atau laporan menjadikannya B; kemahiran 11)
dan `calc_topic` (kunci topik pengiraan daripada `kira.pilih_topik`, atau kosong; kata kunci topik tinggal dalam kamus). Unjuran dan perbandingan dua
industri didahulukan: bila salah satunya dikesan, `calc_topic` kosong.
Pengelas ialah fungsi `classifier(system, message) -> (teks, token_input, token_output)`; dalam ujian ia model palsu (tiada kunci, tiada rangkaian).
Output pengelas disahkan oleh kod: laluan mesti salah satu dalam `ROUTES`, industri mesti wujud dalam KB, daerah mesti dalam senarai daerah
yang dikenali. Output yang rosak menjadi ClassifierError (didefinisikan dalam `error_handler.py`; mesej `unclear`), bukan tekaan."""
import json, re
from .kb import INDUSTRY_NAMES
from . import kbdata, kira, niat, search
from .error_handler import ClassifierError, ModelTimeout, estimate_input_tokens
from .style import CLASSIFIER_PROMPT

ROUTES = ("A", "B", "C", "out_of_scope", "rejected")  # C ialah cara Kerja (app/cipta.py, Faz setuju 2026-12-24); A dan B ialah cara Fakta

# Jenis permintaan yang ditolak (peraturan 4): jaminan, pelaburan, nasihat cukai dan undang-undang.
REJECT_KEYWORDS = ["jaminan", "dijamin", "pasti untung", "confirm untung", "pasti berjaya", "nasihat pelaburan", "pelaburan",
                   "melabur", "labur", "saham", "kripto", "crypto", "forex", "nasihat cukai", "elak cukai", "kurangkan cukai",
                   "rancang cukai", "nasihat undang-undang", "saman", "menyaman", "guaman"]
# Nasihat, banding, cadangan, analisis dan laporan ialah laluan B (dokumen 7 bahagian 3.2).
B_KEYWORDS = ["patut ke", "patutkah", "patut", "macam mana nak", "bagaimana nak", "bagaimana untuk", "bandingkan", "banding",
              "berbanding", "vs", "versus", "cadangkan", "cadangan", "nasihat", "analisis", "laporan", "strategi", "sesuai ke",
              "sesuaikah", "elok ke", "untung ke", "rugi ke", "niche"]
A_KEYWORDS = ["apa itu", "apakah", "berapa", "bila", "definisi", "maksud", "senaraikan", "siapa", "di mana", "yang mana"]
REPORT_KEYWORDS = ["laporan"]
# Isyarat unjuran (dokumen 7 kemahiran 9): bukan laluan baharu, hanya isyarat pada Route; empat laluan kekal.
PROJECTION_KEYWORDS = ["unjuran", "berapa untung", "titik pulang modal", "break even", "pendapatan sebulan"]
# Dua industri berbeza dalam satu soalan bersama kata banding (search.COMPARE_WORDS) ialah laluan A (Haiku) melainkan ada kata nasihat.
COMPARE_ADVICE_KEYWORDS = ["patut", "patutkah", "cadangkan", "nasihat"]
# Perkataan bisnes umum supaya soalan tanpa nama industri (contoh "berapa kos sewa") tidak dianggap luar skop.
BUSINESS_WORDS = ["modal", "bisnes", "perniagaan", "kos", "harga", "untung", "margin", "pasaran", "pesaing", "persaingan", "lesen",
                  "permit", "risiko", "jual", "jualan", "kedai", "pelanggan", "gaji", "sewa", "usahawan", "sme", "pendapatan",
                  "stok", "pembekal", "pemasaran", "pembiayaan", "ssm", "sst"]
# Daerah Wilayah Persekutuan dan Selangor (skop geografi Fasa 1, dokumen 1).
DISTRICTS = ["Kuala Lumpur", "Selangor", "Gombak", "Hulu Langat", "Hulu Selangor", "Klang", "Kuala Langat", "Kuala Selangor",
             "Petaling", "Sabak Bernam", "Sepang"]


class Route:
    def __init__(self, route, industry=None, districts=None, needs_report=False, source="keyword", usage=None,
                 needs_projection=False, compare=None, calc_topic=""):
        self.route, self.industry = route, industry
        self.districts, self.needs_report = list(districts or []), bool(needs_report)
        self.needs_projection = bool(needs_projection)  # isyarat untuk modul Unjuran Pendapatan, bukan laluan
        self.compare = list(compare or [])  # [industri1, industri2] bagi Perbandingan Dua Industri, atau kosong
        self.calc_topic = calc_topic or ""  # kunci topik pengiraan (app/kira.py), atau kosong
        self.source = source  # keyword, haiku atau fallback
        self.usage = usage  # (token_input, token_output) jika pengelas dipanggil

    def as_dict(self):
        return {"route": self.route, "industry": self.industry, "districts": self.districts,
                "needs_report": self.needs_report, "needs_projection": self.needs_projection, "compare": self.compare,
                "calc_topic": self.calc_topic, "source": self.source}


def _any(norm, words):
    return any(search._hit(norm, search.normalize(w).strip()) for w in words)


def find_districts(q):
    norm = search.normalize(q)
    return [d for d in DISTRICTS if search._hit(norm, search.normalize(d).strip())]


def find_industry(q, rows=None):
    inds = search.match_industries(q)
    if not inds:
        inds = kbdata.category_industries(q, search.kb_rows() if rows is None else rows)
    return inds[0] if inds else None


def find_industries(q, rows=None):
    """Semua industri yang disebut (alias industri dahulu, kemudian kategori kb-data), tanpa pendua, mengikut susunan padanan."""
    inds = list(search.match_industries(q))
    for i in kbdata.category_industries(q, search.kb_rows() if rows is None else rows):
        if i not in inds:
            inds.append(i)
    return inds


def keyword_route(q, rows=None, terakhir=None):
    """Laluan daripada kata kunci sahaja. Pulang (laluan atau None jika tidak memadai, ringkasan isyarat)."""
    q = niat.jernih(q)
    norm = search.normalize(q)
    industry = find_industry(q, rows)
    districts = find_districts(q)
    needs_report = _any(norm, REPORT_KEYWORDS)
    needs_projection = _any(norm, PROJECTION_KEYWORDS)
    inds = find_industries(q, rows)
    compare = inds[:2] if len(inds) >= 2 and search.has_compare_word(q) else []
    calc_topic = "" if needs_projection or compare else kira.pilih_topik(q)  # unjuran dan perbandingan dua industri didahulukan
    business = (bool(industry) or bool(search.match_countries(q)) or bool(search.match_near(q, [])) or needs_projection
                or bool(calc_topic) or _any(norm, BUSINESS_WORDS))
    b_kw, a_kw = _any(norm, B_KEYWORDS), _any(norm, A_KEYWORDS)
    sig = {"industry": industry, "districts": districts, "needs_report": needs_report, "business": business, "a": a_kw, "b": b_kw,
           "needs_projection": needs_projection, "compare": compare, "calc_topic": calc_topic}
    if _any(search.normalize(niat.tanpa_jaminan_barang(q)), REJECT_KEYWORDS):
        return "rejected", sig
    if niat.kerja(q):
        return "C", sig
    if compare:  # lalai A (Haiku); kata nasihat atau laporan menjadikannya B
        sig["industry"] = compare[0]
        return ("B" if needs_report or _any(norm, COMPARE_ADVICE_KEYWORDS) else "A"), sig
    if not calc_topic and not needs_projection and niat.sambungan(q, terakhir):
        return "C", sig
    if business and b_kw:
        return "B", sig
    if business:
        return "A", sig
    if terakhir == "kerja" and not niat.fakta(q):
        return "C", sig  # susulan bebas selepas jawapan Kerja ("yang ceria sikit"); prompt menolak perkara di luar bisnes
    return None, sig  # tiada isyarat bisnes: kata kunci tidak memadai


def _parse_classifier(text):
    t = str(text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        d = json.loads(t)
    except ValueError:
        raise ClassifierError("output pengelas bukan JSON")
    if not isinstance(d, dict) or d.get("route") not in ROUTES:
        raise ClassifierError("laluan pengelas tidak sah")
    industry = d.get("industry")
    industry = industry if industry in INDUSTRY_NAMES else None
    raw_d = d.get("districts") if isinstance(d.get("districts"), list) else []
    districts = [x for x in DISTRICTS if x in raw_d]
    return d["route"], industry, districts, d.get("needs_report") is True


def classify(question, classifier=None, rows=None, terakhir=None):
    """Kelaskan satu soalan (sudah ditapis Safety). Kata kunci dahulu; pengelas hanya bila tiada isyarat bisnes.
    `terakhir` ialah cara jawapan terakhir dalam ruangan ("kerja", "fakta" atau None), supaya "pendekkan lagi" dikenal sebagai sambungan."""
    route, sig = keyword_route(question, rows, terakhir)
    if route is not None:
        return Route(route, sig["industry"], sig["districts"], sig["needs_report"], "keyword",
                     needs_projection=sig["needs_projection"], compare=sig["compare"], calc_topic=sig["calc_topic"])
    if classifier is None:  # tanpa pengelas: tekaan kata kunci paling selamat
        guess = "B" if sig["b"] else ("A" if sig["a"] else "out_of_scope")
        return Route(guess, sig["industry"], sig["districts"], sig["needs_report"], "fallback", needs_projection=sig["needs_projection"],
                     calc_topic=sig["calc_topic"])
    message = "<soalan>\n%s\n</soalan>" % question
    try:
        text, tin, tout = classifier(CLASSIFIER_PROMPT, message)
    except ModelTimeout as exc:
        exc.usage = (estimate_input_tokens(CLASSIFIER_PROMPT, message), 0)  # ANDAIAN belum diukur
        raise
    try:
        r, industry, districts, needs_report = _parse_classifier(text)
    except ClassifierError as exc:
        exc.usage = (tin, tout)  # token sudah dibelanjakan; pemanggil mesti mencatat kosnya
        raise
    return Route(r, industry or sig["industry"], districts or sig["districts"], needs_report or sig["needs_report"], "haiku", (tin, tout),
                 needs_projection=sig["needs_projection"], calc_topic=sig["calc_topic"])
