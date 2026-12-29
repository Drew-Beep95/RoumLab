"""Jana halaman cuba (satu fail HTML, data KB tertanam). Logik carian ialah salinan JS bagi app/search.py;
sumber kebenaran ialah versi Python yang diuji. Jalankan: python3 -m app.build_page out/page.html"""
import datetime
import json, sys, os
from .kb import load, industry_sections, INDUSTRY_NAMES, KUMPULAN
from .record import build_record
from . import kamus, kbdata
from .flow import flow_data, STATE_ALIASES
from . import pilih_tempat
from .search import COMPARE_SECTIONS, COMPARE_WORDS, INDUSTRY_ALIASES, SECTION_KEYWORDS, DEFAULT_SECTIONS, NEAR_ALIASES, COUNTRY_ALIASES, UNANSWERED_MSG, START_INTENT, START_SECTIONS

HERE = os.path.dirname(__file__)
_rd = lambda n: open(os.path.join(HERE, n), encoding="utf-8").read()
TEMPLATE = _rd("page_template.html")
ENGINE_CSS, ENGINE_JS = _rd("engine.css"), _rd("engine.js")


def build(as_of=None):
    as_of = as_of or datetime.date.today().isoformat()
    recs = load(as_of=as_of)
    idx = industry_sections(recs)
    by_ind = {ind: {str(no): build_record(r) for no, r in secs.items()} for ind, secs in idx.items()}
    data = {"as_of": as_of, "names": INDUSTRY_NAMES, "kumpulan": [[k["kunci"], k["nama_bm"], k["ahli"]] for k in KUMPULAN], "aliases": INDUSTRY_ALIASES,
            "sections": {str(k): v for k, v in SECTION_KEYWORDS.items()},
            "default": DEFAULT_SECTIONS, "compare_words": COMPARE_WORDS, "compare_sections": COMPARE_SECTIONS,
            "near": NEAR_ALIASES, "start_intent": START_INTENT, "start_sections": START_SECTIONS, "countries": COUNTRY_ALIASES,
            "flow": flow_data(idx), "state_aliases": STATE_ALIASES, "lokasi": pilih_tempat.pilihan(), "unanswered_msg": UNANSWERED_MSG, "records": by_ind,
            "kbrows": [kbdata.clean_row(r) for r in kbdata.terkini(kbdata.load_rows())], "cost_keywords": kbdata.COST_KEYWORDS, "category_aliases": kamus.CATEGORY_ALIASES, "category_aliases_cost": kamus.CATEGORY_ALIASES_COST, "max_rows": kbdata.MAX_ROWS,
            "regional": {c: build_record(r) for c, r in ((r["country"].lower(), r) for r in recs if r["type"] == "regional")}}
    return data


def render(template, data, **extra):
    """Satukan enjin (CSS dan JS dikongsi) ke dalam templat; data KB tertanam sebagai D."""
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    js = ENGINE_JS.replace("__DATA__", blob)
    out = template.replace("__ENGINE_CSS__", ENGINE_CSS).replace("__ENGINE_JS__", js)
    for k, v in extra.items():
        out = out.replace("__" + k + "__", v)
    return out


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out/page.html"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    html = render(TEMPLATE, build())
    open(out, "w", encoding="utf-8").write(html)
    print(out, len(html), "bait")
