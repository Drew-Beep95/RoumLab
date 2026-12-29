"""Portal isu bilik kerja (Faz setuju 2026-10-22). Tanpa model: peraturan kod sahaja.
Jadual A.1 dokumen 12 ialah sumber tunggal jenis isu dan pemegang; modul ini membacanya, menyimpan kata kunci berisiko dan teks arahan salin.
Tidak menyimpan kunci atau data pengguna."""
import re

# Kata kunci yang menaikkan isu terus ke Aras 3 dan Kritikal (A.9: peraturan tetap, kunci, padam, wang, deploy, data pengguna, kerajaan).
KATA_KUNCI = ["padam", "buang fail", "scraping", "mengikis", "kunci", "api key", "kata laluan", "bayar", "pindah wang", "deploy",
              "ic", "no ic", "telefon", "data pengguna", "bocor", "serangan", "hack", "subsidi", "harga kawalan", "undang-undang"]

# Teks arahan salin: ringkas, dengan rujukan fail (keputusan Faz 2026-10-22). Pengisi: {kurungan}.
ARAHAN_ISU = (
    "Anda ialah agent jabatan {pemegang} untuk RoumLab (nama kerja Marketing Tools, Roum Sdn Bhd). "
    "Baca CLAUDE.md, kemudian docs/12-tugas-jabatan-dalaman.md: bahagian jabatan {pemegang}, serta A.1, A.3, A.8 dan A.9.\n"
    "Isu: {isu}\n"
    "Jenis: {jenis}. Tahap: {tahap}. Aras: {aras}. Naik kepada Faz bila: {naik}.\n"
    "Titik rantai: {titik}.\n"
    "Indeks jabatan (ringkas; butiran dalam fail):\n{indeks}\n"
    "Langkah: (1) Jejak dahulu dari mana isu ini bermula dan siapa punyanya; jika bukan jabatan anda, serahkan kepada pemegang yang betul (A.1) dengan tiga baris serah tugas. "
    "(2) {tindakan} "
    "(3) Jangan padam fail atau data tanpa tanya Faz (peraturan 7). Jika bercanggah dengan peraturan tetap, berhenti dan lapor Faz (peraturan 8). "
    "(4) Bila siap, tulis tiga baris: apa sudah dibuat, apa belum, apa Faz perlu putuskan (A.8)."
)
# Ditambah selepas arahan bila jabatan itu ada definisi agent (app/dept_agents.py); jabatan tanpa definisi tidak menerimanya.
ARAHAN_DEFINISI = "Definisi agent jabatan (dijana daripada dokumen 12; peraturan tetap 1 hingga 9 dan A.9 mengatasi):\n{definisi}"
TINDAKAN_ARAS3 = "Aras 3 (Faz sahaja): siapkan bahan sahaja, berhenti dan tunggu keputusan Faz."
TINDAKAN_BIASA = "Baiki dalam skop jabatan anda, jalankan ujian, dan lapor ringkas kepada CEO."

ARAHAN_JABATAN = (
    "Anda ialah agent jabatan {jabatan} untuk RoumLab (nama kerja Marketing Tools, Roum Sdn Bhd). "
    "Baca CLAUDE.md, kemudian docs/12-tugas-jabatan-dalaman.md: bahagian jabatan {jabatan}, serta A.1, A.8 dan A.9.\n"
    "Indeks jabatan (ringkas; butiran dalam fail):\n{indeks}\n"
    "Fokus pada tugas jabatan anda sahaja. Tiada tugas diberi: buat tugas Aras 1 yang ada dan catat dalam ringkasan. "
    "Aras 2 hanya bila ditetapkan CEO atau Faz. Aras 3 tunggu Faz. Tugas yang belum berlabel aras: tanya Faz dahulu.\n"
    "Isu bertindih dengan jabatan lain: jejak punca dahulu, kemudian serahkan kepada pemegang yang betul (A.1) dengan tiga baris serah tugas. "
    "Jangan padam fail atau data tanpa tanya Faz (peraturan 7); jika bercanggah dengan peraturan tetap, berhenti dan lapor Faz (peraturan 8)."
)


def parse_issues(path, dept_names):
    """Baca jadual A.1 dokumen 12. dept_names ialah {nama jabatan: id}. Pulang senarai jenis isu."""
    text = open(path, encoding="utf-8").read()
    sec = text.split("### A.1", 1)[1].split("###", 1)[0]
    out = []
    for line in sec.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 3 or cells[0] in ("Jenis isu",) or set(cells[0]) <= set("-"):
            continue
        jenis, pemegang, naik = cells
        names = sorted(dept_names, key=len, reverse=True)
        first = next((n for n in names if pemegang.startswith(n)), None)
        if first is None:
            raise ValueError("A.1: pemegang bukan jabatan dikenali: %s" % pemegang)
        out.append({"jenis": jenis, "pemegang": first, "pemegang_id": dept_names[first], "pemegang_teks": pemegang, "naik": naik,
                    "serta_merta": "serta-merta" in naik.lower()})
    if not out:
        raise ValueError("A.1 tiada baris isu")
    return out


def kata_terkena(teks):
    """Pulang kata kunci berisiko dalam teks isu (huruf kecil, padanan sebahagian)."""
    t = re.sub(r"\s+", " ", teks.lower())
    return [k for k in KATA_KUNCI if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", t)]


def parse_flows(path, dept_names):
    """Baca Lampiran B dokumen 12: aliran kerja sebagai rantai titik. dept_names ialah {nama jabatan: id}.
    Pulang [{id, nama, titik: [{no, titik, pemilik, pemilik_id, tujuan, bukti}]}]; ralat jika titik tidak berurutan atau pemilik bukan jabatan."""
    text = open(path, encoding="utf-8").read()
    if "## Lampiran B" not in text:
        return []
    sec = text.split("## Lampiran B", 1)[1]
    parts = re.split(r"^### (B\.\d+) ", sec, flags=re.M)
    out = []
    for fid, body in zip(parts[1::2], parts[2::2]):
        nama, _, rest = body.partition("\n")
        titik = []
        for line in rest.split("\n## ")[0].splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.startswith("|") or len(cells) != 5 or not cells[0].isdigit():
                continue
            no, nm, pemilik, tujuan, bukti = cells
            if pemilik not in dept_names:
                raise ValueError("%s titik %s: pemilik bukan jabatan: %s" % (fid, no, pemilik))
            titik.append({"no": int(no), "titik": nm, "pemilik": pemilik, "pemilik_id": dept_names[pemilik], "tujuan": tujuan, "bukti": bukti})
        if [t["no"] for t in titik] != list(range(1, len(titik) + 1)):
            raise ValueError("%s: titik mesti berurutan dari 1" % fid)
        if not titik:
            raise ValueError("%s: tiada titik" % fid)
        out.append({"id": fid, "nama": nama.strip(), "titik": titik})
    return out
