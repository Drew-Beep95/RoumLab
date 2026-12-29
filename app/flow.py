"""Aliran tiga dimensi (dokumen 2, bahagian 4.13a): apa dijual (industri), cara jual (model daripada bahagian 13), lokasi (negeri, boleh dilangkau).
Satu soalan satu masa. Tiada model AI; semua teks daripada KB. Dibina untuk F&B dahulu, Fesyen menyusul 2026-12-22 (Faz); industri lain menyusul."""
import re
from .record import build_record

LINE = re.compile(r"^-\s*(.+?),\s*RM([\d,]+)\s+hingga\s+([\d,]+)(\+?)\s*(?:\((.*)\))?\s*$")
FLOW_INDUSTRIES = {"fnb", "fashion"}
MODEL_STOP = {"kecil", "sewa", "besar", "biasa", "fashion", "online", "seller", "dengan", "sendiri"}  # kata umum yang bukan pembeza model
STATE_ALIASES = {"kuala lumpur": "KL", "pulau pinang": "Penang"}
LESEN = re.compile(r"lesen|permit|pendaftaran|sijil", re.I)
STATE_LINE = re.compile(r"^-\s*\*\*(.+?)\*\*")


def parse_models(text):
    """Pulangkan (senarai model, bilangan baris tidak dapat dihuraikan). Baris tidak dikenali tidak ditekaan."""
    models, bad = [], 0
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        m = LINE.match(line)
        if not m:
            bad += 1
            continue
        models.append({"name": m.group(1), "min": int(m.group(2).replace(",", "")), "max": int(m.group(3).replace(",", "")),
                       "plus": bool(m.group(4)), "includes": m.group(5) or ""})
    return models, bad


def model_words(name):
    base = re.sub(r"\(.*?\)", " ", name.lower())
    return [w for w in re.findall(r"[a-z0-9]+", base) if len(w) >= 4 and w not in MODEL_STOP]


def states_of(rec6):
    out = []
    for line in (rec6.get("text") or "").splitlines():
        m = STATE_LINE.match(line.strip())
        if m:
            out.append({"name": m.group(1), "line": line.strip()})
    return out


def flow_data(idx):
    """Data tertanam untuk JS: model (dengan baris asal) dan negeri bagi setiap industri aliran."""
    d = {}
    for ind in FLOW_INDUSTRIES:
        r13, r6 = idx.get(ind, {}).get(13), idx.get(ind, {}).get(6)
        if not r13:
            continue
        models, bad = parse_models(r13["text"])
        if bad or not models:
            continue
        lines = [l.strip() for l in r13["text"].splitlines() if l.strip()]
        d[ind] = {"models": [{"name": m["name"], "line": ln, "words": model_words(m["name"])} for m, ln in zip(models, lines)],
                  "states": states_of(r6) if r6 else []}
    return d


def _hit(norm, kw):
    return (" " + kw + " ") in norm or (" " + kw + "s ") in norm


def match_model(norm, models):
    """Indeks model yang disebut dalam soalan; None jika tiada atau seri (maka ditanya)."""
    sc = [sum(1 for w in m["words"] if _hit(norm, w)) for m in models]
    top = max(sc) if sc else 0
    if not top or sc.count(top) != 1:
        return None
    return sc.index(top)


def match_state(norm, states):
    for alias, real in STATE_ALIASES.items():
        if _hit(norm, alias):
            for s in states:
                if s["name"] == real:
                    return s["name"]
    for s in states:
        if _hit(norm, s["name"].lower()):
            return s["name"]
    return None


def negeri_kb(nama, states):
    """Nama negeri dalam KB (rekod bahagian 6) bagi nama negeri yang diberi (nama KB atau nama DOSM seperti W.P. Kuala Lumpur dan Pulau Pinang).
    None jika KB tiada baris negeri itu: tiada baris negeri lain dipinjam dan tiada nama ditekaan."""
    kunci = str(nama or "").lower()
    if kunci.startswith("w.p. "):
        kunci = kunci[5:]
    calon = STATE_ALIASES.get(kunci, nama)
    return next((s["name"] for s in states if s["name"] == calon), None)


def flow_result(q_norm, ind, idx, fd, model=None, location=None):
    """model: nama model dipilih (butang); location: nama negeri atau 'langkau'. Pulang dict mode='flow'.
    Nama negeri yang KB tiada barisnya (contoh Kedah) dianggap 'langkau', supaya jadual negeri lain tidak dilabel dengan negeri itu."""
    models, states = fd["models"], fd["states"]
    names = [m["name"] for m in models]
    mi = names.index(model) if model in names else match_model(q_norm, models)
    base = {"mode": "flow", "industries": [ind], "models": names, "states": [s["name"] for s in states],
            "model": None, "location": None, "ask": None, "records": [], "unanswered": False, "message": "",
            "julat": None, "status_julat": None, "lesen": False}
    if mi is None:
        base["ask"] = "model"
        return base
    base["model"] = names[mi]
    if location and location != "langkau":
        location = negeri_kb(location, states) or "langkau"
    loc = location or match_state(q_norm, states)
    base["location"] = loc
    recs = []
    r13c = build_record(idx[ind][13])
    r13c["text"] = models[mi]["line"]
    r13c["title"] += " (model dipilih: " + names[mi] + ")"
    mm = models[mi]["line"]
    parsed = parse_models(mm)[0]
    if parsed:  # julat modal bagi tahap amaran (app/amaran.py); "RM30,000+" ialah julat terbuka tanpa had atas
        base["julat"] = {"min": parsed[0]["min"], "max": None if parsed[0]["plus"] else parsed[0]["max"]}
        base["status_julat"] = r13c.get("status")
    recs.append(r13c)
    for no in (12, 5):
        rec = idx[ind].get(no)
        if rec:
            recs.append(build_record(rec))
            if no == 12:  # bahagian 12: lesen dan pendaftaran; hanya jika KB benar-benar menyebutnya (bukan Tiada data)
                base["lesen"] = rec.get("status") != "Tiada data" and bool(LESEN.search(rec.get("text") or ""))
    if loc and loc != "langkau":
        rec8, rec6 = idx[ind].get(8), idx[ind].get(6)
        if rec8:
            recs.append(build_record(rec8))
        if rec6:
            c6 = build_record(rec6)
            line = next((s["line"] for s in states if s["name"] == loc), None)
            if line:
                c6["text"] = line
                c6["title"] += " (" + loc + ")"
            recs.append(c6)
    base["records"] = recs
    if not loc:
        base["ask"] = "location"
    return base
