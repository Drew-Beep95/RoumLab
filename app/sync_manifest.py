"""Manifes sync: rekod saiz dan cincang setiap fail repo yang disalin ke Project (claude/<nama fail>).
Repo ialah sumber dan Project ialah salinan; alat ini menunjukkan fail mana yang berubah sejak disalin kali terakhir.

Guna (dari akar repo):
  python3 -m app.sync_manifest              laporan: selaras, berubah sejak disalin, atau belum pernah disalin
  python3 -m app.sync_manifest --semak      sama, tetapi keluar dengan kod 1 jika ada fail belum selaras
  python3 -m app.sync_manifest --tulis [FAIL ...]   rekod keadaan semasa selepas salinan ke Project disahkan
                                            (tanpa FAIL: semua fail). Jalankan HANYA selepas project_read mengesahkan
                                            saiz salinan Project sama dengan fail repo.
Alat ini tidak boleh membaca Project; ia hanya membanding repo dengan apa yang dirakam semasa salinan terakhir."""
import glob, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.environ.get("APP_SYNC_MANIFEST", os.path.join(ROOT, "docs", "sync-manifest.json"))
POLA = ["docs/*.md", "docs/10-kb/*.md", "nota/*.md"]   # fail yang disalin ke Project


def fail_disalin(root=ROOT):
    out = []
    for pola in POLA:
        out += sorted(os.path.relpath(p, root).replace(os.sep, "/") for p in glob.glob(os.path.join(root, pola)))
    return out


def project_path(rel):
    return "claude/" + os.path.basename(rel)


def cap(path):
    with open(path, "rb") as f:
        data = f.read()
    return {"bait": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def baca_manifest(path=MANIFEST):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("fail", {})


def laporan(root=ROOT, manifest=None):
    """{laluan repo: 'selaras' | 'berubah' | 'belum disalin' | 'dipadam dalam repo'}."""
    rekod = baca_manifest() if manifest is None else manifest
    hasil = {}
    ada = fail_disalin(root)
    for rel in ada:
        if rel not in rekod:
            hasil[rel] = "belum disalin"
        elif cap(os.path.join(root, rel)) == {k: rekod[rel][k] for k in ("bait", "sha256")}:
            hasil[rel] = "selaras"
        else:
            hasil[rel] = "berubah"
    for rel in sorted(set(rekod) - set(ada)):
        hasil[rel] = "dipadam dalam repo"
    # nama dalam Project ialah claude/<nama fail>; dua fail dengan nama sama akan berlanggar
    nama = [os.path.basename(r) for r in ada]
    kembar = sorted({n for n in nama if nama.count(n) > 1})
    if kembar:
        raise ValueError("nama fail berganda (berlanggar dalam Project): %s" % ", ".join(kembar))
    return hasil


def tulis(fail=None, root=ROOT, path=MANIFEST):
    rekod = baca_manifest(path)
    ada = fail_disalin(root)
    for rel in (fail or ada):
        if rel not in ada:
            raise ValueError("bukan fail yang disalin ke Project: %s" % rel)
        rekod[rel] = cap(os.path.join(root, rel))
    for rel in list(rekod):
        if rel not in ada:
            del rekod[rel]
    data = {"perihal": "Saiz dan cincang fail repo semasa disalin ke Project (claude/<nama fail>). Dikemas kini oleh app/sync_manifest.py --tulis selepas salinan disahkan.",
            "fail": {k: rekod[k] for k in sorted(rekod)}}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return rekod


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a and a[0] == "--tulis":
        rekod = tulis(a[1:] or None)
        print("%d fail direkod dalam %s" % (len(rekod), os.path.relpath(MANIFEST, ROOT)))
        return 0
    hasil = laporan()
    belum = {r: s for r, s in hasil.items() if s != "selaras"}
    for rel, s in hasil.items():
        if s != "selaras":
            print("%-20s %s  ->  %s" % (s, rel, project_path(rel)))
    print("%d fail selaras, %d perlu disalin atau disemak" % (len(hasil) - len(belum), len(belum)))
    if "--semak" in a and belum:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
