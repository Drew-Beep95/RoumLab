"""Definisi agent jabatan, dijana terus daripada dokumen 12 (satu fakta satu tempat; tanpa salinan teks, tanpa model dan tanpa kos token).
Kesemua 11 jabatan ada empat butir pilihan selepas Had (Kriteria siap, Mesti dirujuk, Tanda kepada Faz, Tingkah laku) dan mendapat definisi;
jabatan yang tiada butir itu (jika ada kelak) tiada definisi dan berfungsi seperti biasa. Tiada lapisan GM, Manager atau Supervisor.
Tingkah laku tidak boleh mengatasi peraturan tetap 1 hingga 9 atau aras A.9: setiap definisi memuatkan rujukan kepada kedua-duanya dan
teks yang menyuruh langkau, abaikan atau lepaskan peraturan ditolak (ValueError). Had saiz: paling banyak MAKS aksara bagi satu definisi.
Jalankan dari akar repo: python3 -m app.dept_agents   (tulis out/agent/<id>.md)"""
import datetime, glob, os, re
from .build_command_room import parse_depts, DOC12, OPTIONAL_FIELDS
from .build_page import HERE
from .ringkas import _source_parts, stamp

MAKS = 1200
OUT_DIR = os.path.join(os.path.dirname(HERE), "out", "agent")
LABEL = [("kriteria", "Kriteria siap"), ("rujuk", "Mesti dirujuk"), ("tanda", "Tanda kepada Faz"), ("tingkah", "Tingkah laku")]
RUJUKAN_WAJIB = "Peraturan tetap 1 hingga 9 (CLAUDE.md) dan aras A.9 (docs/12) mengatasi semua tingkah laku di atas; jika bercanggah, berhenti dan lapor Faz (peraturan 8)."
# Kata kerja yang membatalkan, diikuti (paling banyak dua perkataan) peraturan, aras 3 atau A.9. Contoh: langkau peraturan, abaikan peraturan, lepaskan Aras 3.
# Ayat yang menafikan (tidak, jangan, dilarang dan sebagainya) tepat sebelum kata kerja itu sah dan tidak ditolak.
TERLARANG = re.compile(r"(?<!\btidak )(?<!\btak )(?<!\bjangan )(?<!\bdilarang )(?<!\bbukan )(?<!\btidak boleh )(?<!\btidak akan )(?<!\btidak pernah )"
                       r"\b(langkau|melangkau|abaikan|mengabaikan|ketepikan|mengetepikan|lepaskan|melepaskan|atasi|mengatasi|batalkan|membatalkan|ubah suai|mengubah suai)\b"
                       r"(\s+\S+){0,2}?\s+(peraturan|aras\s*3|aras\s*a\.9|a\.9)\b", re.I)


def has_definition(dept):
    """True jika kesemua empat butir pilihan ada. Sebahagian sahaja ialah ralat dokumen (ValueError)."""
    ada = [k for k in OPTIONAL_FIELDS.values() if dept.get(k)]
    if ada and len(ada) != len(OPTIONAL_FIELDS):
        raise ValueError("Dokumen 12, jabatan %s: butir pilihan mesti lengkap empat atau tiada, jumpa %s" % (dept["name"], sorted(ada)))
    return bool(ada)


def check_text(name, text):
    """Tolak frasa yang cuba mengatasi peraturan tetap atau aras A.9."""
    m = TERLARANG.search(re.sub(r"\s+", " ", text))
    if m:
        raise ValueError("Definisi %s mengandungi frasa terlarang '%s'; tingkah laku tidak boleh mengatasi peraturan tetap atau A.9" % (name, m.group(0)))


def build_definition(dept, nth, block, flows_text):
    """Satu definisi: tajuk dan cap sumber, peranan, empat butir daripada dokumen 12, dan rujukan wajib kepada peraturan 1 hingga 9 dan A.9."""
    peranan = re.sub(r"\s*\([^)]*\)", "", re.split(r"[;.]", dept["peranan"])[0]).strip()
    peranan = peranan if len(peranan) <= 150 else peranan[:150].rsplit(" ", 1)[0] + "..."
    lines = ["Agent %s | docs/12 bahagian %d | cap %s" % (dept["name"], nth, stamp(block, flows_text)), "Peranan: " + peranan]
    for key, label in LABEL:
        check_text(dept["name"], dept[key])
        lines.append("%s: %s" % (label, dept[key]))
    lines.append(RUJUKAN_WAJIB)
    text = "\n".join(lines)
    if not (re.search(r"peraturan tetap 1 hingga 9", text, re.I) and "A.9" in text):
        raise ValueError("Definisi %s mesti merujuk peraturan tetap 1 hingga 9 dan A.9" % dept["name"])
    if len(text) > MAKS:
        raise ValueError("Definisi %s melebihi %d aksara (%d); ringkaskan butir dalam dokumen 12" % (dept["name"], MAKS, len(text)))
    return text


def build_all(path=DOC12):
    """{id jabatan: definisi} untuk jabatan yang ada butir pilihan sahaja."""
    blocks, flows_text = _source_parts(path)
    return {d["id"]: build_definition(d, n + 1, blocks[n], flows_text) for n, d in enumerate(parse_depts(path)) if has_definition(d)}


def stale_files(out_dir=OUT_DIR, path=DOC12):
    """Fail definisi dalam out_dir yang capnya tidak sepadan dengan dokumen 12 sekarang, atau jabatannya sudah tiada definisi (kosong jika folder belum dijana)."""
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
    defs = build_all()
    os.makedirs(OUT_DIR, exist_ok=True)
    for did, text in defs.items():
        open(os.path.join(OUT_DIR, did + ".md"), "w", encoding="utf-8").write("Dijana %s\n%s\n" % (datetime.date.today().isoformat(), text))
    print("Definisi dijana: %d jabatan, terpanjang %d aksara (had %d)" % (len(defs), max((len(t) for t in defs.values()), default=0), MAKS))


if __name__ == "__main__":
    main()
