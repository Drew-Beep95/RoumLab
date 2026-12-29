"""Jawapan Haiku laluan A (dokumen 7 bahagian 3.3): soalan ringkas, tiga jenis kandungan (Data, Pendapat, Cadangan tindakan).
Model ialah fungsi `model(system, user, max_tokens, timeout) -> (teks, token_input, token_output)`; dalam ujian ia model palsu.
Model memulangkan JSON dengan penanda {f1}, {f2}; KOD menggantikan penanda dengan nilai angka sebenar, menambah label Status, sumber
dan "data setakat" (peraturan 9: label dan angka datang daripada kod), menulis label kotak Pendapat dan Cadangan tindakan, dan
menapis dash. Butir yang menaip angka RM, USD atau peratus sendiri, atau menyebut penanda yang tidak wujud, dibuang (pintu bukti). Pintu kedua semak teks akhir
selepas penanda diganti (`evidence.numbers_match`): angka yang dikesan mesti sama dengan nilai figure yang dipetik, jadi "{f1} juta" atau "{f1}%" dibuang.
Teks Pendapat dan Cadangan tindakan juga melalui `safety.check_advice` (jaminan, nasihat pelaburan, cukai, undang-undang) dan dibuang jika gagal.
Jika tiada butir yang boleh dipaparkan, BadModelOutput (Error Handler) dan tiada jawapan dipaparkan."""
import json, re
from . import data_agent, evidence, kerja, safety, style
from . import limits as L
from .error_handler import BadModelOutput, ModelTimeout, call_with_retry, estimate_input_tokens

PLACEHOLDER = re.compile(r"\{(f\d+)\}")
# Penanda yang bercantum dengan digit, atau dengan titik atau koma perpuluhan, atau dengan awalan wang ("{f1}0", "{f1},000", "RM{f1}"):
# segmentasi `find_numbers` boleh menyembunyikan digit tambahan itu, jadi ia disemak terus pada templat.
_GLUED = re.compile(r"[\d.,]\{f\d+\}|\{f\d+\}[\d]|\{f\d+\}[.,]\d|(?:RM|USD|MYR)\s?\{f\d+\}", re.I)
MAX_GAPS_SHOWN = 5
MAX_SUGGESTIONS = 3


def parse_output(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(text or "").strip())
    try:
        d = json.loads(t)
    except ValueError:
        raise BadModelOutput("bukan JSON")
    if not isinstance(d, dict) or not isinstance(d.get("data"), list) or not d["data"]:
        raise BadModelOutput("medan data tiada")
    items = []
    for it in d["data"]:
        if not isinstance(it, dict) or not isinstance(it.get("text"), str) or not it["text"].strip():
            raise BadModelOutput("butir data tidak sah")
        items.append({"text": it["text"].strip(), "figures": it.get("figures") if isinstance(it.get("figures"), list) else []})
    for k in ("opinion", "action"):
        if d.get(k) is not None and not isinstance(d.get(k), str):
            raise BadModelOutput("medan %s tidak sah" % k)
    sq = d.get("suggested_questions")
    sq = [s.strip() for s in sq if isinstance(s, str) and s.strip()] if isinstance(sq, list) else []
    return {"data": items, "opinion": (d.get("opinion") or "").strip() or None, "action": (d.get("action") or "").strip() or None,
            "suggested_questions": sq}


def _citation(figs):
    """Petikan sumber dalam kurungan. Angka daripada pengiraan kod (unjuran) membawa `citation` sendiri (andaian anda atau unjuran
    berdasarkan andaian); selainnya status, sumber dan data setakat."""
    seen, parts = set(), []
    for f in figs:
        part = f["citation"] if f.get("citation") else "%s, sumber %s, %s" % (f["status_label"], f["source"], data_agent.data_as_of(f["data_year_month"]))
        if part not in seen:
            seen.add(part)
            parts.append(part)
    return "(" + "; ".join(parts) + ")"


def _free_text_ok(text):
    """Pendapat dan cadangan tindakan tidak boleh mengandungi angka nilai (RM, USD, peratus) dan tidak boleh ada penanda."""
    return not evidence.find_numbers(text) and not PLACEHOLDER.search(text)


def render_items(items, by_id):
    """Ganti penanda dalam butir data. Pulang (senarai (butir, baris, angka_dipetik), senarai butir dibuang). Pintu bukti:
    penanda tidak wujud, angka ditaip sendiri atau angka teks akhir tidak sama dengan nilai figure membuang butir. Dikongsi oleh laluan A dan B."""
    rendered, dropped = [], []
    for it in items:
        text = it["text"]
        ids = PLACEHOLDER.findall(text)
        if any(i not in by_id for i in ids):
            dropped.append("unknown_figure")
            continue
        if evidence.find_numbers(PLACEHOLDER.sub("", text)):
            dropped.append("unsupported_number")
            continue
        body = PLACEHOLDER.sub(lambda m: by_id[m.group(1)]["value"], text)
        if _GLUED.search(text) or not evidence.numbers_match(body, [by_id[i]["value"] for i in ids]):
            dropped.append("unsupported_number")  # skala, unit atau digit tambahan di sekeliling penanda
            continue
        figs = [by_id[i] for i in dict.fromkeys(ids)]
        rendered.append((it, "\u2022 " + body + (" " + _citation(figs) if figs else ""), figs))
    return rendered, dropped


def near_and_gap_lines(data, cited=()):
    """Baris label padanan terdekat (sebelum butir) dan baris jurang data (selepas butir); kedua-duanya dibina oleh kod.
    Jika `data["question"]` diberi, hanya jurang yang pengguna tanya dipaparkan; yang lain masuk langkah kerja (`kerja.bina`)."""
    before, after = [], []
    if data["near_label"]:
        names = ", ".join(data_agent.industry_names(data))
        before.append("%s%s: soalan anda dipadankan dengan %s." % (data["near_label"][0].upper(), data["near_label"][1:], names or "industri terdekat"))
    gaps = kerja.tiada_ditanya(data, cited) if data.get("question") else data["gaps"]
    if gaps:
        limit = data.get("max_gaps", MAX_GAPS_SHOWN)
        shown = gaps[:limit]
        extra = len(gaps) - len(shown)
        after.append("%s untuk: %s%s." % (style.NO_DATA_LABEL, "; ".join(shown), (" dan %d lagi" % extra) if extra else ""))
    return before, after


def extra_lines(parsed, dropped):
    """Kotak Pendapat dan Cadangan tindakan dengan label daripada kod; teks yang gagal semakan dibuang (dicatat dalam `dropped`)."""
    out = []
    for key, label in (("opinion", style.OPINION_LABEL), ("action", style.ACTION_LABEL)):
        val = parsed[key]
        if val is None:
            continue
        if not _free_text_ok(val):
            dropped.append("unsupported_" + key)
            continue
        verdict = safety.check_advice(val)  # jaminan, nasihat pelaburan, cukai atau undang-undang: dibuang
        if not verdict.ok or not verdict.text:
            dropped.append("unsafe_" + key)
            continue
        out.append("\n%s:\n%s" % (label, verdict.text))
    return out


def render(parsed, data, projection_text=None):
    """Bina teks akhir, `figures` yang dipetik dan senarai butir yang dibuang. `projection_text` (dibina kod) diletak selepas butir."""
    by_id = {f["id"]: f for f in data["figures"]}
    rendered, dropped = render_items(parsed["data"], by_id)
    if not rendered:
        raise BadModelOutput("tiada butir data yang lulus pintu bukti")
    cited = []
    for _, _, figs in rendered:
        for f in figs:
            if f not in cited:
                cited.append(f)
    before, after = near_and_gap_lines(data, cited)
    out = before + [line for _, line, _ in rendered]
    if projection_text:
        out.append("\n" + projection_text)
    out += after
    out += extra_lines(parsed, dropped)
    return style.strip_dashes("\n".join(out)), cited, dropped


def clean_suggestions(items):
    """Normalisasi setiap soalan dan buang yang bentuknya tidak betul (`style.is_wellformed_question`) atau berganda."""
    out = []
    for s in items:
        n = style.normalize_question(s)
        if style.is_wellformed_question(n) and n not in out:
            out.append(n)
    return out[:MAX_SUGGESTIONS]


def generate(model, question, data, profile="tiada", calculation="tiada", compare=False, projection_text=None, past_summary="tiada", perbualan="tiada"):
    """Satu panggilan Haiku untuk jawapan laluan A. `data` ialah keluaran `data_agent.fetch` yang ada rekod atau baris.
    `calculation` (teks PENGIRAAN) dan `projection_text` (blok unjuran yang dibina kod) diberi bila soalan unjuran; `compare` bila
    Perbandingan Dua Industri."""
    system = style.build_system_prompt(compare=compare)
    user = style.build_user_prompt(question, data_agent.prompt_data(data), profile=profile, calculation=calculation, past_summary=past_summary, perbualan=perbualan)
    try:
        text, tin, tout = call_with_retry(lambda: model(system, user, L.MAX_TOKENS_ANSWER, L.API_CALL_TIMEOUT_SECONDS))
    except ModelTimeout as exc:
        exc.usage = (estimate_input_tokens(system, user), 0)  # ANDAIAN belum diukur; kos input tetap dicatat
        raise
    try:
        parsed = parse_output(text)
        body, cited, dropped = render(parsed, data, projection_text)
    except BadModelOutput as exc:
        exc.usage = (tin, tout)  # token sudah dibelanjakan; pemanggil mesti mencatat kosnya
        raise
    return {"text": body, "figures": [evidence.public_figure(f) for f in cited], "cited": cited,
            "suggested_questions": clean_suggestions(parsed["suggested_questions"]), "dropped": dropped, "usage": (tin, tout)}
