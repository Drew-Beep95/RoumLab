"""Jadual status industri dijana daripada daftar industri (kb-loader/kb_loader/industri.json) dan baris kb-data.
Angka datang daripada kod, bukan ditaip tangan. Jadual dalam "Papan status" dokumen 1 mesti sama dengan keluaran ini
(ujian app/tests/test_status_industri.py).

Guna (dari akar repo):
  python3 -m app.status_industri           cetak jadual
  python3 -m app.status_industri --tulis   ganti blok dalam dokumen 1 antara dua penanda"""
import os, re, sys
from . import kb as _kb  # noqa: F401  (menyediakan laluan kb_loader)
from kb_loader.industri import INDUSTRI, KUMPULAN
from kb_loader.tables import read_rows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC1 = os.path.join(ROOT, "docs", "01-ringkasan-dan-keputusan.md")
MULA, TAMAT = "<!-- status-industri:mula -->", "<!-- status-industri:tamat -->"
STATUS = ["Bersumber", "Anggaran", "Lapuk", "Tiada data"]


def jadual(kbdata_dir=None):
    kbdata_dir = kbdata_dir or os.path.join(ROOT, "kb-data")
    rows, errors = read_rows(kbdata_dir)
    if errors:
        raise ValueError("kb-data ada ralat: " + "; ".join(errors[:3]))
    baris = ["| No | Bahagian KB | Folder data | Fail CSV | Baris | Bersumber | Anggaran | Lapuk | Tiada data |", "|---|---|---|---|---|---|---|---|---|"]
    jumlah = {s: 0 for s in STATUS}
    jumlah_baris = jumlah_fail = 0
    for i in INDUSTRI:
        mine = [r for r in rows if r["industri"] == i["kunci"]]
        fail = sorted({r["fail"] for r in mine})
        ada_folder = os.path.isdir(os.path.join(kbdata_dir, i["folder_data"]))
        kira = {s: sum(1 for r in mine if r["status"] == s) for s in STATUS}
        for s in STATUS:
            jumlah[s] += kira[s]
        jumlah_baris += len(mine)
        jumlah_fail += len(fail)
        baris.append("| %d | %s | %s | %d | %d | %d | %d | %d | %d |" % (
            i["no"], i["nama_bm"], ("`kb-data/%s/`" % i["folder_data"]) if ada_folder else "belum ada", len(fail), len(mine),
            kira["Bersumber"], kira["Anggaran"], kira["Lapuk"], kira["Tiada data"]))
    baris.append("| | Jumlah | | %d | %d | %d | %d | %d | %d |" % (jumlah_fail, jumlah_baris, *[jumlah[s] for s in STATUS]))
    umum = [r for r in rows if not r["industri"]]
    baris.append("")
    baris.append("Baris peringkat umum (tanpa industri, terpakai kepada semua industri) tidak dikira dalam jadual: %d baris." % len(umum))
    tiada = [k["nama_bm"] for k in KUMPULAN if not k["ahli"]]
    baris.append("")
    baris.append("%d bahagian KB di atas dipaparkan sebagai %d industri: %s. Jualan online ialah cara jual, bukan industri. Belum ada KB atau data: %s." % (len(INDUSTRI), len(KUMPULAN), ", ".join(k["nama_bm"] for k in KUMPULAN), ", ".join(tiada)))
    return "\n".join(baris)


def blok():
    return "%s\n%s\n%s" % (MULA, jadual(), TAMAT)


def tulis():
    with open(DOC1, encoding="utf-8") as f:
        teks = f.read()
    if MULA not in teks or TAMAT not in teks:
        raise ValueError("penanda status-industri tiada dalam dokumen 1")
    baru = re.sub(re.escape(MULA) + r".*?" + re.escape(TAMAT), lambda m: blok(), teks, count=1, flags=re.S)
    with open(DOC1, "w", encoding="utf-8", newline="\n") as f:
        f.write(baru)


if __name__ == "__main__":
    if "--tulis" in sys.argv:
        tulis()
        print("dokumen 1 dikemas kini")
    else:
        print(jadual())
