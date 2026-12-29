"""Bina rekod English daripada RawRecord dan jalankan peraturan pengesahan (dokumen 6 bahagian 4.2 dan 4.6)."""
import hashlib, math, re
from . import config as C
from .dates import parse_ym, fmt_ym, add_months, months_between, ym_of

NUM = re.compile(r"\d[\d,.]*\d|\d")
WORD = re.compile(r"\S+")


def estimate_tokens(s):
    return math.ceil(len(s) / C.CHARS_PER_TOKEN)


def longest_common_run(a, b):
    """panjang (bilangan perkataan) urutan perkataan sama paling panjang antara dua teks"""
    wa = [w.lower().strip(".,;:()\"'") for w in WORD.findall(a)]
    wb = [w.lower().strip(".,;:()\"'") for w in WORD.findall(b)]
    if not wa or not wb:
        return 0
    pos = {}
    for j, w in enumerate(wb):
        pos.setdefault(w, []).append(j)
    best = 0
    prev = {}
    for w in wa:
        cur = {}
        for j in pos.get(w, []):
            cur[j] = prev.get(j - 1, 0) + 1
            best = max(best, cur[j])
        prev = cur
    return best


def parse_cap(cap_line):
    """'> Data setakat: x | Jenis sumber: y' -> (dict label->nilai, ralat)"""
    out, errs = {}, []
    parts = [p.strip() for p in cap_line[1:].strip().split(" | ")]
    for p in parts:
        label, sep, val = p.partition(": ")
        label = label.strip()
        if not sep or not val.strip():
            errs.append(f"label cap kosong atau salah format: '{p[:40]}'")
            continue
        if label not in C.LABELS:
            errs.append(f"label cap tidak dikenali: '{label}'")
            continue
        if label in out:
            errs.append(f"label cap berulang: '{label}'")
            continue
        out[label] = val.strip()
    return out, errs


def _ym_field(rec, errs, name, val, required=False):
    if val is None:
        if required:
            errs.append(f"{name} wajib")
        return None
    t = parse_ym(val)
    if not t:
        errs.append(f"{name} bukan format YYYY-MM: '{val}'")
    return t


def build_record(raw, as_of, strict_copy=False):
    """Pulangkan (rekod dict, ralat list, amaran list)."""
    errs, warns = [], []
    asof_ym = ym_of(as_of)
    rid = (f"kb-{raw.key}-{raw.section_no:02d}" if raw.kind == "industry_kb"
           else f"kb-regional-{raw.key.lower()}" if raw.kind == "regional"
           else f"kb-framework-{raw.key}")
    body_text = "\n".join(raw.body)
    digit_lines = [l for l in raw.body if re.search(r"\d", l)]
    rec = {
        "id": rid, "type": raw.kind,
        "industry": raw.key if raw.kind == "industry_kb" else None,
        "section_no": raw.section_no,
        "section_title": raw.title,
        "text": body_text,
        "facts": "\n".join(digit_lines) or None,
        "meaning": raw.maksud, "sme_implication": raw.implikasi,
        "country": "MY" if raw.kind != "regional" else raw.key,
        "geography": "Malaysia" if raw.kind != "regional" else raw.title,
        "language": "ms",
    }
    if raw.kind == "framework":
        rec.update(source="Rangka kerja umum", source_url=None, source_type=None, data_year_month=None,
                   source_published_on=None, retrieved_on=None, effective_from=None, effective_until=None,
                   updated_on=asof_ym and fmt_ym(asof_ym), reviewed_by=None, reviewed_on=None, next_review=None,
                   change_frequency=None, superseded_by=None, status=None, needs_verification=False,
                   risk_level="normal", audience="both", conflict_note=None, authority=None,
                   value_min=None, value_max=None, unit=None)
        if not rec["text"]:
            errs.append("rangka kerja tanpa kandungan")
        return rec, [f"{rid}: {e}" for e in errs], warns

    for k, v in (("source", None), ("source_url", None), ("source_type", None), ("data_year_month", None),
                 ("source_published_on", None), ("retrieved_on", None), ("effective_from", None),
                 ("effective_until", None), ("updated_on", fmt_ym(asof_ym)), ("reviewed_by", None),
                 ("reviewed_on", None), ("next_review", None), ("change_frequency", None), ("superseded_by", None),
                 ("status", None), ("needs_verification", True), ("risk_level", "normal"), ("audience", "both"),
                 ("conflict_note", None), ("authority", None), ("value_min", None), ("value_max", None), ("unit", None)):
        rec.setdefault(k, v)
    if not raw.cap_line:
        return rec, [f"{rid}: baris cap tiada (baris {raw.line_no})"], warns
    cap, e = parse_cap(raw.cap_line)
    errs += e
    if not raw.maksud:
        errs.append("baris Maksud tiada")
    if not raw.implikasi:
        errs.append("baris Implikasi untuk SME tiada")
    if not raw.body:
        errs.append("bahagian tiada kandungan")

    # --- wajib: Data setakat, Jenis sumber
    ds = cap.get("Data setakat")
    unknown_date = False
    dym = None
    if ds is None:
        errs.append("Data setakat wajib")
    elif ds.startswith("tidak diketahui"):
        unknown_date = True
        rec["data_year_month"] = "unknown"
    else:
        dym = parse_ym(ds)
        if not dym:
            errs.append(f"Data setakat bukan YYYY-MM atau 'tidak diketahui': '{ds}'")
        rec["data_year_month"] = ds if dym else None
    st = cap.get("Jenis sumber")
    if st is None:
        errs.append("Jenis sumber wajib")
        rec["source_type"] = None
    elif st.lower() not in C.SOURCE_TYPES:
        errs.append(f"Jenis sumber tidak sah: '{st}'")
        rec["source_type"] = None
    else:
        rec["source_type"] = C.SOURCE_TYPES[st.lower()]

    # --- sumber
    src = cap.get("Sumber") or cap.get("Sumber data")
    if rec["source_type"] and rec["source_type"] != "app_estimate" and not cap.get("Sumber"):
        errs.append("Sumber wajib apabila Jenis sumber bukan anggaran Marketing Tools")
    rec["source"] = src or "KB Marketing Tools"
    rec["source_url"] = cap.get("Pautan sumber")

    # --- tarikh pilihan
    rec["source_published_on"] = cap.get("Sumber diterbitkan")
    rec["retrieved_on"] = cap.get("Diambil pada")
    rec["effective_from"] = cap.get("Berkuat kuasa dari")
    rec["effective_until"] = cap.get("Berkuat kuasa hingga")
    for nm in ("source_published_on", "retrieved_on", "effective_from", "effective_until"):
        if rec[nm] and not parse_ym(rec[nm]):
            errs.append(f"{nm} bukan format YYYY-MM: '{rec[nm]}'")
    ef, eu = parse_ym(rec["effective_from"] or ""), parse_ym(rec["effective_until"] or "")
    if ef and eu and months_between(ef, eu) < 0:
        errs.append("effective_until lebih awal daripada effective_from")

    # --- risiko, khalayak
    rl = cap.get("Tahap risiko")
    if rl is None:
        rec["risk_level"] = "normal"
    elif rl.lower() in C.RISK_LEVELS:
        rec["risk_level"] = C.RISK_LEVELS[rl.lower()]
    else:
        errs.append(f"Tahap risiko tidak sah: '{rl}'"); rec["risk_level"] = "normal"
    au = cap.get("Khalayak")
    if au is None:
        rec["audience"] = "both"
    elif au.lower() in C.AUDIENCES:
        rec["audience"] = C.AUDIENCES[au.lower()]
    else:
        errs.append(f"Khalayak tidak sah: '{au}'"); rec["audience"] = "both"
    rec["conflict_note"] = cap.get("Nota percanggahan")

    # --- semakan
    rb = cap.get("Disemak oleh")
    rec["reviewed_by"] = None if (rb is None or rb.lower() == "belum disemak") else rb
    ro = cap.get("Tarikh semakan")
    rec["reviewed_on"] = ro
    rot = parse_ym(ro) if ro else None
    if ro and not rot:
        errs.append(f"Tarikh semakan bukan YYYY-MM: '{ro}'")
    cycle = C.REVIEW_CYCLE_MONTHS_REGULATORY if rec["risk_level"] == "regulatory" else C.REVIEW_CYCLE_MONTHS
    nr_cap = cap.get("Semak seterusnya")
    nrt = parse_ym(nr_cap) if nr_cap else None
    if nr_cap and not nrt:
        errs.append(f"Semak seterusnya bukan YYYY-MM: '{nr_cap}'")
    if rot:
        computed = add_months(rot, cycle)
        if nrt and nrt != computed:
            warns.append(f"Semak seterusnya ({nr_cap}) diganti dengan nilai dikira {fmt_ym(computed)}")
        nrt = computed
    elif not nr_cap:
        errs.append("Semak seterusnya wajib apabila Tarikh semakan tiada")
    rec["next_review"] = fmt_ym(nrt) if nrt else None

    fq = cap.get("Kekerapan berubah")
    if fq is None:
        rec["change_frequency"] = None
    else:
        m = re.match(r"[a-z_]+", fq.lower())
        w = m.group(0) if m else ""
        if w in C.FREQUENCIES:
            rec["change_frequency"] = C.FREQUENCIES[w]
        else:
            errs.append(f"Kekerapan berubah tidak sah: '{fq}'"); rec["change_frequency"] = None

    # --- pihak berkuasa
    ab = cap.get("Pihak berkuasa")
    rec["authority"] = None
    placeholder_auth = False
    if ab is not None:
        if ab.lower().startswith("nyatakan"):
            placeholder_auth = True
        else:
            items = [x.strip() for x in ab.split(",") if x.strip()]
            bad = [x for x in items if x not in C.AUTHORITIES]
            if bad:
                errs.append(f"Pihak berkuasa tidak sah: {bad}")
            rec["authority"] = items
        if raw.section_no != 12:
            warns.append("Pihak berkuasa digunakan di luar bahagian 12")

    # --- nilai berstruktur
    def num(label):
        v = cap.get(label)
        if v is None:
            return None
        try:
            return float(v.replace(",", ""))
        except ValueError:
            errs.append(f"{label} bukan nombor: '{v}'")
            return None
    vmin, vmax = num("Nilai minimum"), num("Nilai maksimum")
    rec["value_min"], rec["value_max"], rec["unit"] = vmin, vmax, cap.get("Unit")
    if (vmin is not None or vmax is not None) and not rec["unit"]:
        errs.append("Unit wajib apabila ada nilai minimum atau maksimum")
    if vmin is not None and vmax is not None and vmin > vmax:
        errs.append("value_min lebih besar daripada value_max")

    # --- status (lihat dokumen 6 bahagian 4.2)
    stale = False
    if dym and months_between(dym, asof_ym) > C.STALE_THRESHOLD_MONTHS:
        stale = True
    if nrt and months_between(nrt, asof_ym) > 0:
        stale = True
    if eu and months_between(eu, asof_ym) > 0:
        stale = True
    if stale:
        rec["status"] = "stale"
    elif unknown_date or rec["source_type"] in (None, "app_estimate"):
        rec["status"] = "estimate"
    else:
        rec["status"] = "sourced"
    rec["needs_verification"] = rec["reviewed_by"] is None or placeholder_auth
    rec["updated_on"] = fmt_ym(asof_ym)
    rec["superseded_by"] = None

    # --- Maksud dan Implikasi: angka mesti ada dalam bahagian; jangan salin ayat
    if raw.maksud and raw.implikasi:
        hay = body_text + "\n" + (raw.cap_line or "")
        for lab, t in (("Maksud", raw.maksud), ("Implikasi", raw.implikasi)):
            for n in NUM.findall(t):
                if n not in hay:
                    errs.append(f"angka '{n}' dalam {lab} tiada dalam bahagian")
            run = longest_common_run(t, body_text)
            if run >= 12:
                (errs if strict_copy else warns).append(f"{lab} menyalin {run} perkataan berturut-turut daripada bahagian")
    return rec, [f"{rid}: {e}" for e in errs], [f"{rid}: {w}" for w in warns]


def split_chunks(rec):
    """Pecahkan teks rekod kepada chunk <= MAX_CHUNK_TOKENS; pecah pada sub-tajuk ###, jika tiada pada sempadan baris."""
    lines = rec["text"].split("\n")
    # kumpulan bermula pada setiap sub-tajuk
    groups, cur = [], []
    for l in lines:
        if l.startswith("### ") and cur:
            groups.append(cur); cur = []
        cur.append(l)
    if cur:
        groups.append(cur)
    chunks, cur_lines = [], []
    def flush():
        nonlocal cur_lines
        if cur_lines:
            chunks.append("\n".join(cur_lines)); cur_lines = []
    for g in groups:
        gtxt = "\n".join(g)
        if estimate_tokens("\n".join(cur_lines + g)) <= C.MAX_CHUNK_TOKENS:
            cur_lines += g
            continue
        flush()
        if estimate_tokens(gtxt) <= C.MAX_CHUNK_TOKENS:
            cur_lines = list(g)
        else:  # kumpulan sendiri terlalu besar: pecah pada sempadan baris (tidak memotong tengah baris)
            head = g[0] if g[0].startswith("### ") else None
            for l in g:
                if cur_lines and estimate_tokens("\n".join(cur_lines + [l])) > C.MAX_CHUNK_TOKENS:
                    flush()
                    if head and l is not head:
                        cur_lines = [head]
                cur_lines.append(l)
    flush()
    return chunks or [rec["text"]]


def embed_text(rec, chunk):
    parts = [rec["section_title"]]
    if rec.get("meaning"):
        parts.append(rec["meaning"])
    parts.append(chunk)
    return "\n".join(parts)


def content_hash(row):
    keys = ["text", "facts", "meaning", "sme_implication", "source", "source_url", "source_type", "data_year_month",
            "effective_from", "effective_until", "risk_level", "audience", "conflict_note", "authority",
            "value_min", "value_max", "unit"]
    s = repr([row.get(k) for k in keys])
    return hashlib.sha256(s.encode()).hexdigest()[:16]
