"""Perbandingan Dua Industri (kemahiran 11, dokumen 7). KOD menarik medan sepunya yang sama bagi kedua-dua industri daripada rekod KB
(dokumen 10) dan baris kb-data bagi kategori yang berkenaan; model hanya menulis ringkasan perbandingan dengan penanda {f#}.
Hanya medan yang KEDUA-DUA industri ada data (teks rekod bukan kosong dan bukan "tiada data", atau baris kb-data berangka yang bukan
"Tiada data") dibanding. Medan lain disenaraikan sebagai "tiada data" dan model dilarang menyimpulkan industri mana lebih baik tanpa data
(`style.COMPARE_RULES`). Jika medan sepunya yang ada data kurang daripada `COMPARE_MIN_COMMON_FIELDS` (ANDAIAN belum disahkan Faz, dokumen 8
bahagian 6), kod menjawab "data belum cukup untuk membandingkan" tanpa model dan tiada mesej kuota dikira. Tiada angka direka."""
from . import data_agent, error_handler, kbdata, search
from . import limits as L
from .kb import INDUSTRY_NAMES, industry_sections
from .record import NO_DATA, build_record

# (kunci, nama medan yang dipaparkan, nombor bahagian dokumen 10). Nama medan datang daripada kod (peraturan 9).
FIELDS = [("modal", "Modal permulaan", 13), ("margin", "Margin dan potensi pendapatan", 14), ("persaingan", "Persaingan", 10),
          ("risiko", "Risiko", 5), ("pelanggan", "Pelanggan", 2), ("saluran", "Saluran jualan", 7), ("peraturan", "Peraturan dan lesen", 12)]
# Medan yang juga boleh disokong baris kb-data (jenis_kos dalam CSV).
ROW_COST_TYPES = {"modal": "modal permulaan", "peraturan": "lesen"}


def _has_text(rec):
    if not rec:
        return False
    t = (rec.get("text") or "").strip().lower()
    return bool(t) and not t.startswith(NO_DATA)


def _usable_row(r):
    return r["status"] != "Tiada data" and bool(r["nilai_min"])


def _rows_for(ind, field, question, rows):
    """Baris kb-data yang boleh dipakai bagi satu medan dan industri. Jika soalan menyebut kategori industri itu, baris kategori itu;
    jika tidak, baris peringkat industri sahaja (tanpa kategori)."""
    cost = ROW_COST_TYPES.get(field)
    if not cost:
        return []
    norm = kbdata._norm(question)
    cats = {r["kategori"] for r in rows if r["industri"] == ind and r["kategori"] and kbdata.cat_hit(norm, r["kategori"], True)}
    return [r for r in rows if r["industri"] == ind and r["jenis_kos"] == cost and _usable_row(r)
            and ((r["kategori"] in cats) if cats else not r["kategori"])]


def build(question, industries, records, rows=None):
    """Tarik medan sepunya bagi dua industri. Pulang dict: `enough` (cukup untuk dibanding), `common` (medan ada data pada kedua-dua),
    `missing` (medan lain, dengan industri yang tiada data), `data` (bentuk keluaran `data_agent.fetch`, siap untuk prompt) dan `names`."""
    if len(industries) != 2 or industries[0] == industries[1] or any(i not in INDUSTRY_NAMES for i in industries):
        raise ValueError("Perbandingan memerlukan dua industri berbeza yang dikenali")
    rows = search.kb_rows() if rows is None else rows
    current = [r for r in records if not r.get("superseded_by")]
    raw_by_id = {r["id"]: r for r in current}
    idx = industry_sections(current)
    common, missing, recs, used_rows = [], [], [], []
    for key, name, no in FIELDS:
        have = {}
        for ind in industries:
            rec = idx.get(ind, {}).get(no)
            field_rows = _rows_for(ind, key, question, rows)
            have[ind] = (rec if _has_text(rec) else None, field_rows)
        lacking = [ind for ind in industries if not have[ind][0] and not have[ind][1]]
        if lacking:
            missing.append({"field": key, "name": name, "industries": lacking})
            continue
        common.append({"field": key, "name": name})
        for ind in industries:  # rekod hanya bila ada teks; baris kb-data ditambah bila ada
            rec, field_rows = have[ind]
            if rec:
                recs.append(build_record(rec))
            used_rows += field_rows
    names = [INDUSTRY_NAMES[i] for i in industries]
    data = data_agent.empty_result()
    data.update({"records": recs, "data_rows": used_rows, "industries": list(industries), "total_rows": len(used_rows)})
    data["gaps"] = ["%s: tiada data bagi %s" % (m["name"], " dan ".join(INDUSTRY_NAMES[i] for i in m["industries"])) for m in missing]
    data["max_gaps"] = len(FIELDS)  # semua medan yang tiada data disenaraikan
    data_agent.attach_figures(data, raw_by_id)
    return {"enough": len(common) >= L.COMPARE_MIN_COMMON_FIELDS, "common": common, "missing": missing, "data": data, "names": names}


def thin_reply(result):
    """Jawapan piawai Error Handler "data belum cukup untuk membandingkan" (status 200) beserta medan yang tiada data."""
    base = error_handler.MESSAGES["compare_thin"][1]
    lines = ["%s (%s)" % (m["name"], " dan ".join(INDUSTRY_NAMES[i] for i in m["industries"])) for m in result["missing"]]
    detail = " Medan sepunya yang ada data pada kedua-dua industri: %d daripada %d (minimum %d). Tiada data: %s." % (
        len(result["common"]), len(FIELDS), L.COMPARE_MIN_COMMON_FIELDS, "; ".join(lines) if lines else "tiada")
    return error_handler.reply("compare_thin", message=base + detail)
