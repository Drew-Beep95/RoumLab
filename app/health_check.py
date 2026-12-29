"""Pengesan isu automatik untuk bilik kerja (Faz setuju 2026-10-22). Tanpa model: menjalankan ujian dan semakan data, lalu menukar setiap kegagalan kepada isu dalam format portal.
Jalankan dari akar repo: python3 -m app.health_check   (tulis out/health.json dan jana semula out/command-room.html)
Tidak membaca kunci atau data pengguna. Tidak menghantar apa-apa ke luar."""
import json, os, re, subprocess, sys
from .build_command_room import parse_depts, kb_stats, main as build_room, DOC12, HEALTH
from .build_page import HERE
from .kb import load
from .portal import parse_issues
from .ringkas import stale_files
from .dept_agents import stale_files as stale_defs

ROOT = os.path.dirname(HERE)
OUT = HEALTH
SUITES = [("app", ["-s", "app/tests", "-t", "."]), ("kb-loader", ["-s", "kb-loader/tests"])]
# Modul ujian ke jenis isu A.1 (padanan awalan teks jenis) dan tahap. Selain ini: ralat kod, Sederhana.
PETA = {"test_rules": ("Undang-undang", "Kritikal"), "test_docs": ("Data KB salah", "Sederhana"),
        "test_kbdata": ("Data KB salah", "Sederhana"), "test_kbdata_engine": ("Data KB salah", "Sederhana")}


def _jenis(issues, awalan):
    for i in issues:
        if i["jenis"].startswith(awalan):
            return i
    raise ValueError("A.1 tiada jenis isu berawalan: " + awalan)


def _isu(issues, awalan, tahap, ringkas, butir):
    j = _jenis(issues, awalan)
    return {"id": "auto-" + re.sub(r"[^a-z0-9]+", "-", (awalan + ringkas).lower()).strip("-")[:60], "jenis": j["jenis"], "tahap": tahap,
            "ringkas": ringkas, "butir": butir}


def parse_failures(output):
    """Ambil nama ujian gagal daripada output unittest: 'FAIL: test_x (modul.Kelas.test_x)'."""
    return re.findall(r"^(?:FAIL|ERROR): (\S+) \(([\w.]+)\)", output, flags=re.M)


def collect(run_tests=True, run=subprocess.run):
    depts = {d["name"]: d["id"] for d in parse_depts()}
    issues = parse_issues(DOC12, depts)
    found = []
    if run_tests:
        for nama, args in SUITES:
            p = run([sys.executable, "-m", "unittest", "discover"] + args, cwd=ROOT, capture_output=True, text=True)
            gagal = parse_failures(p.stderr + p.stdout)
            if p.returncode != 0 and not gagal:
                found.append(_isu(issues, "Ralat kod", "Sederhana", "Suite ujian %s tidak dapat dijalankan" % nama, (p.stderr or p.stdout)[-300:]))
            for tname, full in gagal:
                modul = next((m for m in full.split(".") if m.startswith("test_")), "")
                awalan, tahap = PETA.get(modul, ("Ralat kod", "Sederhana"))
                found.append(_isu(issues, awalan, tahap, "Ujian gagal: %s" % tname, "%s (%s)" % (full, nama)))
    for did in stale_files():
        found.append(_isu(issues, "Ralat kod", "Sederhana", "Indeks jabatan %s lapuk" % did,
                          "Cap indeks tidak sepadan dengan dokumen 12; jalankan python3 -m app.ringkas."))
    for did in stale_defs():
        found.append(_isu(issues, "Ralat kod", "Sederhana", "Definisi agent %s lapuk" % did,
                          "Cap definisi tidak sepadan dengan dokumen 12; jalankan python3 -m app.dept_agents."))
    stats = kb_stats(load())
    lapuk = sum(r.get("Lapuk", 0) for r in stats.values())
    if lapuk:
        found.append(_isu(issues, "Data KB salah", "Sederhana", "%d bahagian KB berstatus Lapuk" % lapuk,
                          "Semak tarikh sumber; jangan ubah atau buang data rasmi (peraturan Cara kerja)."))
    return found


def main():
    found = collect()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(found, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    build_room(os.path.join(ROOT, "out", "command-room.html"))
    print("Isu dikesan: %d" % len(found))
    for i in found:
        print("-", i["tahap"], "|", i["jenis"], "|", i["ringkas"])
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
