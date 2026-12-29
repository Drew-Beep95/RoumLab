"""Bungkus hasil carian menjadi teks bersih untuk model (kelak) atau semakan dalaman.
Setiap fakta bawa status, sumber dan tarikh. Medan kosong ditulis "tiada data"; tiada angka direka dan tiada ayat sumber disalin."""
from .record import NO_DATA


def _value(r):
    if r["status"] == "Tiada data" or not r["nilai_min"]:
        return NO_DATA
    a, b = r["nilai_min"], r["nilai_max"]
    return "%s %s" % (a if a == b else a + " hingga " + b, r["unit"])


def row_line(r):
    src = r["sumber_url"] or NO_DATA
    line = "- [%s] %s: %s (data %s, sumber %s, %s, tarikh %s)" % (
        r["status"], r["item"], _value(r), r["tempoh_data"] or NO_DATA, r["jenis_sumber"] or NO_DATA, src, r["tarikh_sumber"] or NO_DATA)
    if r.get("nota"):
        line += "\n  Nota: " + r["nota"]
    return line


def record_block(rec):
    return "## %s (%s)\n%s\nMaksud: %s\nImplikasi: %s\n[%s] sumber: %s, data setakat %s" % (
        rec["title"], rec["industry_name"], rec["text"], rec["meaning"], rec["sme_implication"],
        rec["status"], rec["source"], rec["data_year_month"])


def build_context(result):
    """result ialah keluaran search(): rekod dan baris kb-data yang dijumpai."""
    parts = [record_block(r) for r in result.get("records", [])]
    rows = result.get("data_rows", [])
    if rows:
        parts.append("## Data kos (kb-data)\n" + "\n".join(row_line(r) for r in rows))
        if result.get("data_rows_total", 0) > len(rows):
            parts.append("(%d baris lagi tidak dipaparkan)" % (result["data_rows_total"] - len(rows)))
    return "\n\n".join(parts) if parts else NO_DATA
