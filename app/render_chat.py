"""Pemapar sembang (dokumen 7 "Spesifikasi format dan pustaka pengiraan"): menukar struktur neutral `format_spec.resolve` kepada teks markdown
(tajuk, jadual dan senarai). Setiap angka datang daripada `calc` melalui `resolve`; pemapar ini hanya menyusun, tidak mengira dan tidak
membundar. Carta tidak dilukis dalam sembang (data carta sudah ada dalam jadual); pemapar penjanaan (slaid, dashboard) akan membacanya daripada
struktur yang sama. Pemapar ini dipanggil oleh saluran soalan melalui `kira.py` bagi semua topik pengiraan angka (sembilan topik mudah, tiga penyata berpaut dan ramalan; lihat
dokumen 7); hanya senarai semak (`checklist`) tidak disambung kerana ia bukan pengiraan angka. Baris senarai memakai titik bulat (\u2022), bukan sengkang, supaya
`style.strip_dashes` tidak membuangnya."""
from . import format_spec


def _cell(text):
    return str(text).replace("|", "/").replace("\n", " ")


def _table(headers, rows):
    lines = ["| " + " | ".join(_cell(h) for h in headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(_cell(c) for c in r) + " |" for r in rows]
    return lines


def render_failure(result):
    """Teks bagi topik yang tidak dapat dikira: sebab daripada kod, tiada angka diganti."""
    return "Tidak dapat mengira %s: %s." % (format_spec.TOPICS[result["topic"]]["title"].lower(), result["message"])


def render_resolved(resolved):
    """Teks markdown bagi struktur yang sudah diselesaikan."""
    if not resolved["ok"]:
        return render_failure(resolved)
    lines = ["## " + resolved["title"]]
    terms = []
    for sec in resolved["sections"]:
        lines += ["", "### " + sec["heading"]]
        simple = [r for r in sec["rows"] if r["kind"] in ("input", "calc")]
        if simple:
            lines += _table(("Perkara", "Nilai"), [(r["label"], r["display"] + (" (%s)" % r["note"] if r["note"] else "")) for r in simple])
        for r in sec["rows"]:
            if r["kind"] == "parts":
                lines += _table(r["headers"], [(p["name"], p["amount_display"], p["share_display"]) for p in r["value"]])
                if r["note"]:
                    lines += ["", "%s: %s." % ("Amaran" if r["note_kind"] == "amaran" else "Catatan", r["note"])]
            elif r["kind"] == "periods":
                lines += _table(r["headers"], [[p["label"]] + p["displays"] + ([p["change"] or ""] if len(r["headers"]) > len(p["displays"]) + 1 else []) for p in r["value"]])
                if r["note"]:
                    lines += ["", "Catatan: %s." % r["note"]]
            elif r["kind"] == "check":
                lines.append("\u2022 %s %s" % (r["display"], r["label"]) if r["status"] == "ok" else "\u2022 (%s) %s" % (r["display"], r["label"]))
            if r["calc"] and r["term"] not in [t for t, _ in terms]:
                terms.append((r["term"], r["definition"]))
    if terms:
        lines += ["", "### Istilah"] + ["\u2022 %s: %s" % t for t in terms]
    lines += ["", resolved["disclaimer"]]
    return "\n".join(lines)


def render(topic_key, values):
    """Selesaikan topik daripada `values` dan paparkan sebagai teks sembang."""
    return render_resolved(format_spec.resolve(topic_key, values))
