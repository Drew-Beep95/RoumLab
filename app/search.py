"""Carian KB berasaskan kata kunci (tanpa embedding dan tanpa model).
Padanan awal (alias industri dan kata kunci bahagian) ialah permulaan; tambah dari log soalan tak terjawab."""
import re
from .kb import INDUSTRY_NAMES, KUMPULAN_ADA, industry_sections
from .record import build_record
from .flow import FLOW_INDUSTRIES, flow_data, flow_result
from . import kbdata

# Alias industri (BM dan English) datang daripada daftar industri tunggal (kb-loader/kb_loader/industri.json).
from kb_loader.industri import ALIASES as INDUSTRY_ALIASES  # noqa: E402

# Nombor bahagian 1 hingga 16 dalam dokumen 10.
SECTION_KEYWORDS = {
    1: ["saiz pasaran", "saiz", "besar pasaran", "market size"],
    2: ["pembeli", "pelanggan", "consumer", "siapa beli", "sasaran"],
    3: ["trend", "tren", "semasa"],
    4: ["peluang", "masuk pasaran", "entry"],
    5: ["risiko", "bahaya", "risk", "cabaran"],
    6: ["negeri", "demografi", "populasi", "selangor", "johor", "penang", "sabah", "sarawak", "kelantan", "perak", "kl"],
    7: ["saluran", "online", "channel", "jual online"],
    8: ["lokasi", "kedai fizikal", "premis", "tempat"],
    9: ["harga", "pricing", "harga pasaran", "berapa harga"],
    10: ["pesaing", "persaingan", "saingan", "competitor"],
    11: ["musim", "puncak jualan", "raya", "seasonal"],
    12: ["peraturan", "lesen", "licence", "license", "halal", "kkm", "ssm", "permit"],
    13: ["modal", "kos permulaan", "startup", "belanja mula"],
    14: ["pendapatan", "untung", "keuntungan", "margin", "revenue"],
    15: ["pemasaran", "marketing", "strategi", "promosi", "iklan"],
    16: ["petua", "tips", "nasihat"],
}
# Padanan terdekat: perkataan yang tidak pasti masuk industri mana; dipaparkan dengan label "padanan terdekat, sila sahkan".
NEAR_ALIASES = {
    "fnb": ["ayam", "tukang masak", "chef", "masak", "memasak", "burger", "pizza", "sate"],
    "services": ["tukang"],
    "construction": ["contractor", "kontraktor", "pendawaian"],
}
# Rekod negara dalam KB (kod negara huruf kecil).
COUNTRY_ALIASES = {
    "id": ["indonesia", "indo"], "sg": ["singapura", "singapore"], "bn": ["brunei"],
    "th": ["thailand", "thai"], "ph": ["filipina", "philippines"],
    "me": ["arab saudi", "saudi", "uae", "emiriah", "gcc", "teluk"],
}
COMPARE_WORDS = ["bandingkan", "banding", "berbanding", "vs", "versus"]
COMPARE_SECTIONS = [13, 14, 10, 5]  # modal, potensi pendapatan, pesaing, risiko (bila dua industri dibandingkan tanpa bahagian dinyatakan)
DEFAULT_SECTIONS = [1, 13, 5]  # saiz pasaran, modal permulaan, risiko utama
# Soalan "nak buka / nak mula / macam mana": praktikal dahulu, ikut susunan ini (modal, lesen, peluang masuk, risiko). Tiada saiz pasaran.
START_INTENT = ["nak buka", "nak mula", "nak jual", "nak jadi", "nak berniaga", "berminat", "macam mana", "bagaimana", "buka kedai", "mula bisnes", "mula berniaga"]
START_SECTIONS = [13, 12, 4, 5]


def normalize(q):
    q = q.lower().replace("&", " & ")
    return " " + re.sub(r"[^a-z0-9&\- ]+", " ", q) + " "


def _hit(norm, kw):
    return (" " + kw + " ") in norm or (" " + kw + "s ") in norm


def match_industries(q):
    norm = normalize(q)
    scores = {}
    for ind, kws in INDUSTRY_ALIASES.items():
        n = sum(1 for k in kws if _hit(norm, normalize(k).strip()))
        if n:
            scores[ind] = n
    return sorted(scores, key=lambda i: -scores[i])


def match_sections(q):
    norm = normalize(q)
    hits = [no for no, kws in SECTION_KEYWORDS.items() if any(_hit(norm, normalize(k).strip()) for k in kws)]
    return sorted(hits)


def has_compare_word(q):
    norm = normalize(q)
    return any((" " + w + " ") in norm for w in COMPARE_WORDS)


_ROWS = []


def kb_rows():
    """Baris kb-data dimuat sekali (fail kecil). Ujian menghantar rows=... terus kepada search()."""
    if not _ROWS:
        _ROWS.extend(kbdata.terkini(kbdata.load_rows()))
    return _ROWS


def is_start_intent(q):
    norm = normalize(q)
    return any(_hit(norm, normalize(k).strip()) for k in START_INTENT)


def match_near(q, exclude):
    norm = normalize(q)
    sc = {i: sum(1 for k in kws if _hit(norm, normalize(k).strip())) for i, kws in NEAR_ALIASES.items() if i not in exclude}
    sc = {i: n for i, n in sc.items() if n}
    top = max(sc.values()) if sc else 0
    return [i for i, n in sc.items() if n == top]  # hanya skor tertinggi, supaya padanan terdekat tidak melebar


def match_countries(q):
    norm = normalize(q)
    return [c for c, kws in COUNTRY_ALIASES.items() if any(_hit(norm, normalize(k).strip()) for k in kws)]


UNANSWERED_MSG = ("Tiada padanan dalam KB untuk soalan ini, jadi tiada jawapan direka. Cuba nyatakan industri atau negara, "
                  "atau soalan ini mungkin di luar data kita (contoh harga komoditi atau aplikasi). Industri yang ada: ")


def search(q, records, model=None, location=None, rows=None, industry=None):
    """Pulangkan dict: records (rekod dokumen 10), data_rows (baris kb-data), industries, sections, default_used, unanswered, message.
    Tiada kad dan tiada jadual perbandingan; dua industri + kata banding hanya mengembalikan bahagian sama untuk kedua-duanya."""
    rows = kb_rows() if rows is None else rows
    inds = match_industries(q)
    if not inds and industry in INDUSTRY_NAMES:  # petunjuk industri daripada Orchestrator; tidak mengubah apa-apa bila tiada
        inds = [industry]
    if not inds:  # kategori dalam kb-data (contoh "cloud kitchen") menunjuk ke industrinya
        inds = kbdata.category_industries(q, rows)
    near = [] if inds else match_near(q, inds)
    ctry = match_countries(q)
    secs = match_sections(q)
    use_inds = inds or near
    if not use_inds and not ctry:
        return {"records": [], "data_rows": [], "data_rows_total": 0, "industries": [], "sections": secs, "default_used": False,
                "near": False, "countries": [], "unanswered": True,
                "message": UNANSWERED_MSG + ", ".join(KUMPULAN_ADA.values()) + "."}
    idx = industry_sections(records)
    data_rows, total = kbdata.find_rows(q, rows, use_inds)
    if inds and len(inds) == 1 and inds[0] in FLOW_INDUSTRIES and not (set(secs) - {6}) and (is_start_intent(q) or model):
        fd = flow_data(idx).get(inds[0])
        if fd:
            res = flow_result(normalize(q), inds[0], idx, fd, model, location)
            res.update({"data_rows": data_rows, "data_rows_total": total})
            return res
    compare = bool(inds) and len(inds) >= 2 and has_compare_word(q)
    default_used = not secs
    if compare:
        use = secs or COMPARE_SECTIONS
    else:
        use = secs or (START_SECTIONS if is_start_intent(q) else DEFAULT_SECTIONS)
    out_inds = use_inds[:2]  # paling banyak dua industri
    pairs = [(ind, no) for no in use for ind in out_inds] if compare else [(ind, no) for ind in out_inds for no in use]
    only_data = bool(data_rows) and default_used and not compare and not is_start_intent(q)  # soalan tentang kos: baris data sahaja
    if only_data:
        pairs = []
    recs = []
    for ind, no in pairs:
        rec = idx.get(ind, {}).get(no)
        if rec:
            c = build_record(rec)
            c["near"] = not inds
            recs.append(c)
    by_id = {r["id"]: r for r in records}
    for c in ctry:
        rec = by_id.get("kb-regional-" + c)
        if rec:
            recs.append(build_record(rec))
    return {"records": recs, "data_rows": data_rows, "data_rows_total": total, "industries": out_inds, "sections": use,
            "default_used": default_used and bool(use_inds) and not only_data, "near": bool(near) and not inds, "countries": ctry,
            "compare": compare, "unanswered": False, "message": ""}
