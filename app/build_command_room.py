"""Jana bilik kerja dalaman (satu fail HTML). Sumber tunggal ialah internal/command-room.html; skrip ini menyuntik baris kos, daftar industri, jabatan (dokumen 12) dan arahan jabatan.
Jalankan: python3 -m app.build_command_room out/command-room.html"""
import datetime, re, sys, os, json
from .build_page import KUMPULAN, HERE
from .kb import load, industry_sections, INDUSTRY_NAMES
from .record import build_record
from . import kbdata, portal


SOURCE = os.path.join(os.path.dirname(HERE), "internal", "command-room.html")  # fail bilik kerja (sumber tunggal)


DEPT_IDS = ["ceo", "cto", "compliance", "finance", "legal", "research", "security", "product", "support", "hr", "accounting"]
DEPT_ICONS = ["👑", "⚙️", "📋", "💰", "⚖️", "📈", "🛡️", "🧩", "🎧", "🧑‍💼", "🧾"]
FIELDS = {"Peranan": "peranan", "Tugas Fasa 1": "fasa1", "Bila model ada": "model", "Data masuk": "data", "Hasil": "hasil", "Had": "had"}
# Butir pilihan selepas Had (lapisan definisi agent, app/dept_agents.py). Sengaja bukan dalam FIELDS supaya jabatan tanpa butir ini tidak ralat.
OPTIONAL_FIELDS = {"Kriteria siap": "kriteria", "Mesti dirujuk": "rujuk", "Tanda kepada Faz": "tanda", "Tingkah laku": "tingkah"}
DOC12 = os.path.join(os.path.dirname(HERE), "docs", "12-tugas-jabatan-dalaman.md")
HEALTH = os.path.join(os.path.dirname(HERE), "out", "health.json")  # hasil app/health_check.py (tidak dalam git)


def parse_depts(path=DOC12):
    """Baca dokumen 12 (sumber tunggal tugas jabatan). Pulang senarai jabatan; ralat jika format tidak lengkap."""
    text = open(path, encoding="utf-8").read()
    blocks = re.split(r"^## \d+\.\s*", text, flags=re.M)[1:]
    out = []
    for n, blk in enumerate(blocks):
        name, _, rest = blk.partition("\n")
        d = {"id": DEPT_IDS[n], "icon": DEPT_ICONS[n], "name": name.strip(), "live": DEPT_IDS[n] == "research"}
        cur = None
        for line in rest.splitlines():
            m = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", line)
            if m:
                cur = FIELDS[m.group(1)] if m.group(1) in FIELDS else OPTIONAL_FIELDS[m.group(1)]
                d[cur] = [m.group(2)] if m.group(2) else []
            elif line.startswith("  - ") and cur:
                d[cur].append(line[4:].strip())
        missing = [v for v in FIELDS.values() if not d.get(v)]
        if missing:
            raise ValueError("Dokumen 12, jabatan %s tiada medan: %s" % (name, missing))
        for k in ("peranan", "model", "data", "hasil", "had"):
            d[k] = " ".join(d[k])
        for k in OPTIONAL_FIELDS.values():
            if k in d:
                d[k] = " ".join(d[k])
        d["peranan"] = d["peranan"][0].upper() + d["peranan"][1:]
        first = re.split(r"[;.:]", d["peranan"])[0]
        d["ringkas"] = first if len(first) <= 44 else first[:44].rsplit(" ", 1)[0] + "..."
        out.append(d)
    if len(out) != len(DEPT_IDS):
        raise ValueError("Dokumen 12 mesti ada %d jabatan, jumpa %d" % (len(DEPT_IDS), len(out)))
    return out


def kb_stats(recs):
    idx = industry_sections(recs)
    stats = {}
    for ind, secs in idx.items():
        row = {"nama": INDUSTRY_NAMES[ind], "bahagian": len(secs)}
        for r in secs.values():
            st = build_record(r)["status"]
            row[st] = row.get(st, 0) + 1
        stats[ind] = row
    return stats


def kos_stats(rows):
    """Bilangan baris kos kb-data (bulan terkini sahaja) mengikut industri dan status. Industri kosong ialah baris umum yang dikongsi."""
    stats, bulan = {}, [r["tempoh_data"] for r in rows if re.fullmatch(r"20\d\d-\d\d", r["tempoh_data"])]
    for r in rows:
        row = stats.setdefault(r["industri"], {})
        row[r["status"]] = row.get(r["status"], 0) + 1
    return {"industri": stats, "jumlah": len(rows), "terkini": max(bulan, default=None)}


def portal_data(depts):
    """Data portal isu: jadual A.1, kata kunci, teks arahan salin dan isu automatik (jika health_check sudah dijalankan)."""
    health, semakan = [], None  # semakan: tarikh health_check terakhir; None bermaksud belum pernah dijalankan
    if os.path.exists(HEALTH):
        semakan = datetime.date.fromtimestamp(os.path.getmtime(HEALTH)).isoformat()
        health = json.load(open(HEALTH, encoding="utf-8"))
    from . import ringkas, dept_agents  # import lewat kerana kedua-duanya bergantung pada modul ini
    names = {d["name"]: d["id"] for d in depts}
    return {"issues": portal.parse_issues(DOC12, names), "flows": portal.parse_flows(DOC12, names), "indeks": ringkas.build_all(DOC12), "kata": portal.KATA_KUNCI,
            "arahanIsu": portal.ARAHAN_ISU, "tindakanAras3": portal.TINDAKAN_ARAS3, "tindakanBiasa": portal.TINDAKAN_BIASA,
            "arahanJabatan": portal.ARAHAN_JABATAN, "health": health, "semakan": semakan,
            "agent": dept_agents.build_all(DOC12), "arahanDefinisi": portal.ARAHAN_DEFINISI}


def _js(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def html_string():
    data = {"as_of": datetime.date.today().isoformat(), "kumpulan": [[k["kunci"], k["nama_bm"], k["ahli"]] for k in KUMPULAN],
            "kbrows": [{x: r[x] for x in ("item", "industri", "status")} for r in kbdata.terkini(kbdata.load_rows())]}
    with open(SOURCE, encoding="utf-8") as f:
        html = f.read()
    depts = parse_depts()
    for tanda, isi in (("__DATA__", data), ("__DEPTS__", depts), ("__PORTAL__", {k: v for k, v in portal_data(depts).items() if k in ("arahanJabatan", "indeks", "agent", "arahanDefinisi")})):
        html = html.replace(tanda, _js(isi))
    return html


def main(out):
    html = html_string()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(html)
    print(out, len(html), "bait")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out/command-room.html")
