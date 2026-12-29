"""Data Agent (Kemahiran 1, Cari Data; kod, tiada model; dokumen 7 piagam).
Mengambil rekod dokumen 10 dan baris kb-data melalui `search.search`, menyisihkan rekod yang sudah digantikan (`superseded_by`),
dan membina `figures` (setiap angka ada record_id dan version daripada `app/evidence.py`) serta teks DATA untuk model.
Tiada angka direka: medan kosong ialah "tiada data" dan baris berstatus Tiada data disenaraikan sebagai jurang (`gaps`), bukan angka.
Padanan jauh (alias terdekat) dilabel "padanan terdekat, sila sahkan" oleh kod. "Data setakat <bulan tahun>" dibina daripada
`data_year_month` oleh kod. Soalan aliran tiga dimensi (F&B, "nak buka") yang belum menyebut cara jual dipulangkan sebagai soalan
tanya balik dengan pilihan daripada KB (satu soalan satu masa)."""
import re
from urllib.parse import urlparse
from . import evidence, kamus, search
from .kb import INDUSTRY_NAMES
from .record import NO_DATA

NEAR_LABEL = "padanan terdekat, sila sahkan"
MAX_FIGURES = 40  # had angka daripada teks rekod; baris kb-data tidak dipotong (prinsip Faz: data KB tidak dipotong demi jimat)
MONTHS = kamus.nama_bulan("melayu")  # nama bulan tinggal dalam kamus produk, satu tempat sahaja
YM_RE = re.compile(r"^(\d{4})-(\d{2})$")
YEAR_RE = re.compile(r"^\d{4}$")


def data_as_of(value):
    """Label "data setakat ..." daripada data_year_month atau tempoh_data. Tidak diketahui jadi "tarikh data tiada"."""
    v = str(value or "").strip()
    m = YM_RE.match(v)
    if m and 1 <= int(m.group(2)) <= 12:
        return "data setakat %s %s" % (MONTHS[int(m.group(2)) - 1], m.group(1))
    if YEAR_RE.match(v):
        return "data setakat tahun %s" % v
    return "data setakat: tarikh data tiada"


def _row_value(r):
    a, b, unit = r["nilai_min"], r["nilai_max"], r["unit"]
    if unit.startswith("RM"):
        rest = unit[2:].strip()
        text = "RM%s" % a if a == b else "RM%s hingga RM%s" % (a, b)
        return (text + " " + rest).strip()
    return ("%s %s" % (a if a == b else a + " hingga " + b, unit)).strip()


def _domain(url):
    return urlparse(url).netloc or NO_DATA if url else NO_DATA


def _record_figures(c, raw):
    """Angka RM dan peratus dalam teks, maksud dan implikasi rekod; setiap satu dengan baris konteksnya (untuk model sahaja)."""
    rid, ver = evidence.record_ref(raw)
    out, seen = [], set()
    for line in "\n".join(str(c[k] or "") for k in ("text", "meaning", "sme_implication")).splitlines():
        for val in evidence.find_numbers(line):
            if val in seen:
                continue
            seen.add(val)
            fig = evidence.make_figure(val, raw.get("source"), raw.get("data_year_month") if raw.get("data_year_month") != "unknown" else None,
                                       raw["status"], rid, ver, raw.get("source_url"))
            fig["context"] = line.strip()[:160]
            out.append(fig)
    return out


def _row_figure(r):
    rid, ver = evidence.row_ref(r)
    fig = evidence.make_figure(_row_value(r), r["jenis_sumber"] + ", " + _domain(r["sumber_url"]), r["tempoh_data"],
                               evidence.LABEL_TO_CODE[r["status"]], rid, ver, r["sumber_url"])
    fig["context"] = fig["item"] = r["item"][:160]
    return fig


def empty_result():
    """Keputusan tanpa rekod atau baris (contoh soalan unjuran tanpa industri); pemanggil menambah angka sendiri."""
    return {"mode": "answer", "ask": None, "location": None, "ask_options": [], "records": [], "data_rows": [], "figures": [], "gaps": [], "near": False,
            "near_label": None, "industries": [], "unanswered": False, "total_rows": 0, "model": None, "julat": None, "status_julat": None, "lesen": False}


def attach_figures(out, raw_by_id):
    """Bina `figures` (id f1, f2 dan seterusnya) daripada `out["records"]` dan `out["data_rows"]`; baris Tiada data masuk `out["gaps"]`.
    Dikongsi oleh `fetch` dan Perbandingan Dua Industri (`industry_compare`)."""
    rec_figs, row_figs = [], []
    for c in out["records"]:
        raw = raw_by_id.get(c["id"])
        if raw:
            rec_figs += _record_figures(c, raw)
    for r in out["data_rows"]:
        if r["status"] == "Tiada data" or not r["nilai_min"]:
            out["gaps"].append(r["item"])
        else:
            row_figs.append(_row_figure(r))
    # Baris kb-data diutamakan dan tidak pernah dipotong; had hanya memotong angka yang diekstrak daripada teks rekod.
    figs = rec_figs[:max(0, MAX_FIGURES - len(row_figs))] + row_figs
    for i, f in enumerate(figs, 1):
        f["id"] = "f%d" % i
    out["figures"] = figs


def fetch(question, records, rows=None, model=None, location=None, industry=None):
    """Ambil data untuk satu soalan. `records` ialah rekod mentah KB (keluaran `kb.load`).
    `industry` (daripada `route.industry` Orchestrator) dipakai hanya bila soalan sendiri tidak memadan sebarang industri."""
    current = [r for r in records if not r.get("superseded_by")]
    raw_by_id = {r["id"]: r for r in current}
    res = search.search(question, current, model=model, location=location, rows=rows, industry=industry)
    out = {"mode": res.get("mode", "answer"), "ask": res.get("ask"), "location": res.get("location"), "ask_options": [], "records": [], "data_rows": [],
           "figures": [], "gaps": [], "near": False, "near_label": None, "industries": res.get("industries", []),
           "unanswered": bool(res.get("unanswered")), "total_rows": res.get("data_rows_total", 0),
           "model": res.get("model"), "julat": res.get("julat"), "status_julat": res.get("status_julat"), "lesen": bool(res.get("lesen"))}
    if out["ask"] == "model":
        out["ask_options"] = list(res.get("models", []))
    if out["unanswered"] or out["ask"] == "model":
        return out
    if out["ask"] == "location":
        out["ask_options"] = list(res.get("states", []))
    out["records"] = res.get("records", [])
    out["data_rows"] = res.get("data_rows", [])
    out["near"] = bool(res.get("near")) or any(c.get("near") for c in out["records"])
    out["near_label"] = NEAR_LABEL if out["near"] else None
    attach_figures(out, raw_by_id)
    if not out["records"] and not out["data_rows"]:
        out["unanswered"] = True
    return out


def _block(c):
    asof = data_as_of(c["data_year_month"] if c["data_year_month"] != NO_DATA else None)
    return "## %s (%s)\n%s\nMaksud: %s\nImplikasi: %s\n[%s] sumber: %s, %s" % (
        c["title"], c["industry_name"], c["text"], c["meaning"], c["sme_implication"], c["status"], c["source"], asof)


def prompt_data(result):
    """Teks DATA untuk model: rekod (maksud dan implikasi untuk diterangkan dengan kata sendiri) dan senarai angka beridentiti."""
    parts = [_block(c) for c in result["records"]]
    if result["data_rows"]:
        parts.append("## Baris data kos (kb-data)\n" + "\n".join(
            "- %s%s" % (r["item"], "" if r["status"] != "Tiada data" else " (tiada data)") for r in result["data_rows"]))
    if result["figures"]:
        lines = ["## Angka yang boleh disebut (guna penanda, jangan taip nilai)"]
        for f in result["figures"]:
            label = f["citation"] if f.get("citation") else "%s; %s" % (f["status_label"], data_as_of(f["data_year_month"]))  # unjuran: label daripada kod
            lines.append("{%s} = %s [%s] konteks: %s" % (f["id"], f["value"], label, f["context"]))
        parts.append("\n".join(lines))
    if result["gaps"]:
        parts.append("## Jurang data (tiada data)\n" + "\n".join("- " + g for g in result["gaps"]))
    return "\n\n".join(parts) if parts else NO_DATA


def industry_names(result):
    return [INDUSTRY_NAMES[i] for i in result["industries"] if i in INDUSTRY_NAMES]
