"""Indeks ringkas setiap jabatan (cache untuk agent kerja; Faz setuju 2026-10-22). Dijana oleh kod daripada dokumen 12, tanpa model dan tanpa kos token.
Agent membaca indeks dahulu dan membuka dokumen penuh hanya bila perlu. Indeks ialah ingatan kerja, bukan bukti: dokumen sumber dan peraturan tetap kekal autoriti.
Had saiz: paling banyak MAKS aksara bagi satu jabatan (arahan salin terletak di hujung permintaan, bahagian yang tidak di-cache antara sesi).
Jalankan dari akar repo: python3 -m app.ringkas   (tulis out/indeks/<id>.md)"""
import datetime, glob, hashlib, os, re, sys
from .build_command_room import parse_depts, DOC12
from .build_page import HERE
from .portal import parse_flows

MAKS = 1500
OUT_DIR = os.path.join(os.path.dirname(HERE), "out", "indeks")


def _source_parts(path=DOC12):
    text = open(path, encoding="utf-8").read()
    blocks = re.split(r"^## \d+\.\s*", text, flags=re.M)[1:]
    blocks = [b.split("\n## Lampiran")[0] for b in blocks]
    flows = text.split("## Lampiran B", 1)[1] if "## Lampiran B" in text else ""
    return blocks, flows


def stamp(block, flows):
    """Cap sumber: hash bahagian jabatan dan Lampiran B. Berubah bila salah satu berubah."""
    return hashlib.sha256((block + "\n" + flows).encode("utf-8")).hexdigest()[:8]


def _pendek(teks, n):
    t = re.sub(r"\(Aras \d\)\s*", "", teks)
    t = re.split(r"[:;(]", t)[0].strip().replace("`", "")
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "..."


def build_index(dept, nth, block, flows_text, flows):
    """Satu indeks: jabatan, peranan, bilangan tugas mengikut aras, tugas Aras 3, titik rantai yang dipegang, dan rujukan fail."""
    aras = {1: 0, 2: 0, 3: 0, 0: 0}
    a3 = []
    for t in dept["fasa1"]:
        m = re.match(r"\(Aras (\d)\)", t)
        k = int(m.group(1)) if m else 0
        aras[k] += 1
        if k == 3:
            a3.append(_pendek(t, 55))
    peranan = re.sub(r"\s*\([^)]*\)", "", re.split(r"[;.]", dept["peranan"])[0]).strip()
    peranan = peranan if len(peranan) <= 150 else peranan[:150].rsplit(" ", 1)[0] + "..."
    lines = ["Indeks %s | docs/12 bahagian %d | cap %s" % (dept["name"], nth, stamp(block, flows_text)), "Peranan: " + peranan]
    tugas = "Tugas Fasa 1: Aras 1 x%d, Aras 2 x%d, Aras 3 x%d" % (aras[1], aras[2], aras[3])
    if aras[0]:
        tugas += ", belum berlabel x%d (tanya Faz dahulu)" % aras[0]
    lines.append(tugas + ".")
    if a3:
        shown = a3[:4]
        lines.append("Aras 3 (Faz sahaja): " + "; ".join(shown) + (" dan %d lagi" % (len(a3) - 4) if len(a3) > 4 else "") + ".")
    held = []
    for f in flows:
        for i, t in enumerate(f["titik"]):
            if t["pemilik_id"] == dept["id"]:
                pr = f["titik"][i - 1]["pemilik"] if i else "mula"
                nx = f["titik"][i + 1]["pemilik"] if i + 1 < len(f["titik"]) else "akhir"
                held.append("%s/%d %s (sebelum: %s, selepas: %s)" % (f["id"], t["no"], _pendek(t["titik"], 45), pr, nx))
    lines.append("Titik rantai dipegang: " + ("; ".join(held) if held else "tiada") + ".")
    lines.append("Baca penuh: docs/12 bahagian %d, A.1, A.8, A.9, Lampiran B." % nth)
    text = "\n".join(lines)
    if len(text) > MAKS:
        raise ValueError("Indeks %s melebihi %d aksara (%d); ringkaskan dokumen 12 atau kurangkan titik dipegang" % (dept["name"], MAKS, len(text)))
    return text


def build_all(path=DOC12):
    depts = parse_depts(path)
    names = {d["name"]: d["id"] for d in depts}
    blocks, flows_text = _source_parts(path)
    flows = parse_flows(path, names)
    return {d["id"]: build_index(d, n + 1, blocks[n], flows_text, flows) for n, d in enumerate(depts)}


def stale_files(out_dir=OUT_DIR, path=DOC12):
    """Fail indeks dalam out_dir yang capnya tidak sepadan dengan dokumen 12 sekarang (kosong jika folder belum dijana)."""
    if not os.path.isdir(out_dir):
        return []
    current = build_all(path)
    bad = []
    for f in sorted(glob.glob(os.path.join(out_dir, "*.md"))):
        did = os.path.splitext(os.path.basename(f))[0]
        cap = re.search(r"cap (\w{8})", open(f, encoding="utf-8").read())
        now = re.search(r"cap (\w{8})", current.get(did, ""))
        if not cap or not now or cap.group(1) != now.group(1):
            bad.append(did)
    return bad


def main():
    idx = build_all()
    os.makedirs(OUT_DIR, exist_ok=True)
    for did, text in idx.items():
        open(os.path.join(OUT_DIR, did + ".md"), "w", encoding="utf-8").write("Dijana %s\n%s\n" % (datetime.date.today().isoformat(), text))
    print("Indeks dijana: %d jabatan, terpanjang %d aksara (had %d)" % (len(idx), max(len(t) for t in idx.values()), MAKS))


if __name__ == "__main__":
    main()
