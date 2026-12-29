"""Analysis Agent dan Report Agent digabung (laluan B, dokumen 7 bahagian 3.4): SATU panggilan model (Sonnet; Haiku bila kos atau konfigurasi
menurunkannya). Model ialah fungsi `model(system, user, max_tokens, timeout) -> (teks, token_input, token_output)`; dalam ujian ia model palsu.
Mengikut corak `answer_a.py`: model menulis butir dengan penanda {f1}, {f2}; KOD menggantikan penanda dengan nilai, label Status, sumber dan
data setakat, menulis label kotak Pendapat dan Cadangan tindakan, tajuk bahagian laporan, dan menapis dash. Butir yang menaip angka sendiri
atau menyebut penanda yang tidak wujud dibuang (pintu bukti, fungsi sepunya `answer_a.render_items`). Jika tiada butir lulus, BadModelOutput
dengan `exc.usage` supaya kos tetap dicatat.
Carta: model TIDAK menaip nilai. Setiap item ialah {"label", "figure"} dan KOD mengambil nilai nombor daripada `figure` itu; item yang nilainya
tidak boleh dihuraikan jadi satu nombor dibuang, carta dengan kurang daripada dua item dibuang, dan paling banyak `MAX_CHARTS` carta
dipulangkan (dokumen 9 bahagian 1). Hasilnya struktur sedia untuk Chart.js (tiada UI di sini).
Laporan penuh: setiap butir membawa nombor bahagian (1 hingga 9); tajuk datang daripada `style.REPORT_SECTIONS`, bahagian tanpa butir
dipaparkan "Tiada data". Blok unjuran yang dibina kod diletak dalam bahagian 6 (laporan) atau selepas butir (bukan laporan)."""
import json, re
from . import answer_a, data_agent, evidence, style
from .kamus import nombor
from . import limits as L
from .error_handler import BadModelOutput, ModelTimeout, call_with_retry, estimate_input_tokens

MAX_CHARTS = 4
MIN_CHART_ITEMS = 2
CHART_TYPES = ("bar", "pie", "line")
NO_SECTION_DATA = "Tiada data untuk bahagian ini."


def parse_output(text):
    """Sahkan bentuk JSON. Medan carta yang rosak dibuang senyap (carta ialah tambahan), tetapi `data` mesti sah."""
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
        sec = it.get("section")
        items.append({"text": it["text"].strip(), "figures": it.get("figures") if isinstance(it.get("figures"), list) else [],
                      "section": sec if isinstance(sec, int) and not isinstance(sec, bool) and 1 <= sec <= len(style.REPORT_SECTIONS) else None})
    for k in ("opinion", "action"):
        if d.get(k) is not None and not isinstance(d.get(k), str):
            raise BadModelOutput("medan %s tidak sah" % k)
    sq = d.get("suggested_questions")
    sq = [s.strip() for s in sq if isinstance(s, str) and s.strip()] if isinstance(sq, list) else []
    charts = d.get("charts") if isinstance(d.get("charts"), list) else []
    return {"data": items, "opinion": (d.get("opinion") or "").strip() or None, "action": (d.get("action") or "").strip() or None,
            "charts": charts, "suggested_questions": sq}


def parse_figure_value(value):
    """Nilai angka bagi carta daripada teks `figure["value"]` (contoh "RM8,210", "60.0%", "1.5 juta"). Pulang (nombor float, unit "RM",
    "%" atau "") atau None bila tidak boleh dihuraikan jadi SATU nombor (contoh julat "RM2,000 hingga RM5,000"). Dihuraikan oleh pengecam
    nombor am (`app/kamus/nombor.py`), jadi skala dan nombor dieja diterima melalui kamus."""
    return nombor.nilai_tunggal(value)


def resolve_charts(raw_charts, by_id):
    """Selesaikan carta: nilai diambil KOD daripada `figure`. Pulang (carta, senarai yang dibuang). Setiap carta: title, type, unit,
    items [{label, value, figure_id}], sources dan data_as_of (tajuk, sumber dan tarikh, dokumen 9 bahagian 1)."""
    charts, dropped = [], []
    for ch in raw_charts:
        if not isinstance(ch, dict) or not isinstance(ch.get("items"), list):
            dropped.append("chart")
            continue
        items, unit, cited = [], None, []
        for it in ch["items"]:
            fig = by_id.get(it.get("figure")) if isinstance(it, dict) and isinstance(it.get("figure"), str) else None
            label = it.get("label") if isinstance(it, dict) else None
            parsed = parse_figure_value(fig["value"]) if fig else None
            if parsed is None or not isinstance(label, str) or not label.strip() or evidence.find_numbers(label) or re.search(r"[{}]", label):
                dropped.append("chart_item")
                continue
            if unit is None:
                unit = parsed[1]
            if parsed[1] != unit:  # unit bercampur (RM dengan %) tidak boleh berkongsi satu paksi
                dropped.append("chart_item")
                continue
            items.append({"label": style.strip_dashes(label.strip()), "value": parsed[0], "figure_id": fig["id"]})
            cited.append(fig)
        if len(items) < MIN_CHART_ITEMS:
            dropped.append("chart")
            continue
        title = ch.get("title") if isinstance(ch.get("title"), str) and ch["title"].strip() else ""
        if evidence.find_numbers(title) or re.search(r"[{}]", title):
            title = ""
        kind = ch.get("type") if ch.get("type") in CHART_TYPES else "bar"
        charts.append({"title": style.strip_dashes(title.strip()), "type": kind, "unit": unit, "items": items,
                       "sources": list(dict.fromkeys(f["source"] for f in cited)),
                       "data_as_of": list(dict.fromkeys(data_agent.data_as_of(f["data_year_month"]) for f in cited))})
    if len(charts) > MAX_CHARTS:
        dropped += ["chart"] * (len(charts) - MAX_CHARTS)
        charts = charts[:MAX_CHARTS]
    return charts, dropped


def render(parsed, data, report=False, projection_text=None):
    """Bina teks akhir, angka yang dipetik, senarai carta dan butir yang dibuang."""
    by_id = {f["id"]: f for f in data["figures"]}
    rendered, dropped = answer_a.render_items(parsed["data"], by_id)
    if report:
        keep = []
        for entry in rendered:
            if entry[0]["section"] is None:
                dropped.append("no_section")
            else:
                keep.append(entry)
        rendered = keep
    if not rendered:
        raise BadModelOutput("tiada butir data yang lulus pintu bukti")
    cited = []
    for _, _, figs in rendered:
        for f in figs:
            if f not in cited:
                cited.append(f)
    before, after = answer_a.near_and_gap_lines(data, cited)
    out = list(before)
    if report:
        for no, title in enumerate(style.REPORT_SECTIONS, 1):
            lines = [line for it, line, _ in rendered if it["section"] == no]
            out.append("\n%d. %s" % (no, title))
            out += lines
            if no == style.PROJECTION_SECTION and projection_text:
                out.append(projection_text)
            elif not lines:
                out.append(NO_SECTION_DATA)
    else:
        out += [line for _, line, _ in rendered]
        if projection_text:
            out.append("\n" + projection_text)
    out += after
    out += answer_a.extra_lines(parsed, dropped)
    charts, chart_dropped = resolve_charts(parsed["charts"], by_id)
    return style.strip_dashes("\n".join(out)), cited, charts, dropped + chart_dropped


def generate(model, question, data, report=False, profile="tiada", calculation="tiada", compare=False,
             projection_text=None, user_data="tiada", past_summary="tiada", perbualan="tiada"):
    """Satu panggilan model untuk jawapan laluan B. `data` ialah keluaran `data_agent.fetch` (atau `industry_compare.build`) dengan
    `figures` termasuk angka unjuran jika ada."""
    system = style.build_system_prompt_b(compare=compare)
    user = style.build_user_prompt(question, data_agent.prompt_data(data), user_data=user_data, calculation=calculation, profile=profile,
                                   past_summary=past_summary, report=report, perbualan=perbualan)
    max_tokens = L.MAX_TOKENS_REPORT if report else L.MAX_TOKENS_ANSWER
    try:
        text, tin, tout = call_with_retry(lambda: model(system, user, max_tokens, L.API_CALL_TIMEOUT_SECONDS))
    except ModelTimeout as exc:
        exc.usage = (estimate_input_tokens(system, user), 0)  # ANDAIAN belum diukur; kos input tetap dicatat
        raise
    try:
        parsed = parse_output(text)
        body, cited, charts, dropped = render(parsed, data, report, projection_text)
    except BadModelOutput as exc:
        exc.usage = (tin, tout)  # token sudah dibelanjakan; pemanggil mesti mencatat kosnya
        raise
    return {"text": body, "figures": [evidence.public_figure(f) for f in cited], "cited": cited, "charts": charts,
            "suggested_questions": answer_a.clean_suggestions(parsed["suggested_questions"]), "dropped": dropped, "usage": (tin, tout)}
