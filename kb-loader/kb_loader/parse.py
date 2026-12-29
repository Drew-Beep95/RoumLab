"""Parse dokumen 10 (markdown) kepada rekod mentah. Tiada logik peraturan di sini (peraturan dalam build.py dan pipeline.py)."""
import re
from dataclasses import dataclass, field
from .config import INDUSTRY_IDS, COUNTRIES

H_INDUSTRY = re.compile(r"^## INDUSTRY (\d+):")
H_COUNTRY = re.compile(r"^## NEGARA \d+: (.+?)\s*$")
H_FRAMEWORK = re.compile(r"^## Framework & Methodology Library")
H_SECTION = re.compile(r"^### (\d+)\. (.+?)\s*$")


@dataclass
class RawRecord:
    kind: str                     # industry_kb | regional | framework
    key: str                      # industry id, kod negara atau slug kumpulan
    section_no: int | None
    title: str
    line_no: int
    cap_line: str | None = None
    maksud: str | None = None
    implikasi: str | None = None
    body: list = field(default_factory=list)


def slug(s):
    s = s.lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def parse_document(text):
    """Pulangkan (senarai RawRecord, senarai ralat struktur)."""
    records, errors = [], []
    group = None            # ("industry", id) | ("country", nama) | ("framework", None) | None
    cur = None
    for i, line in enumerate(text.split("\n"), 1):
        m = H_INDUSTRY.match(line)
        if m:
            n = int(m.group(1))
            if n not in INDUSTRY_IDS:
                errors.append(f"baris {i}: industri {n} tiada dalam INDUSTRY_IDS")
            group, cur = ("industry", INDUSTRY_IDS.get(n)), None
            continue
        m = H_COUNTRY.match(line)
        if m:
            name = m.group(1)
            group = ("country", name)
            if name not in COUNTRIES:
                errors.append(f"baris {i}: negara '{name}' tiada dalam COUNTRIES")
                cur = None
                continue
            code, geo = COUNTRIES[name]
            cur = RawRecord("regional", code, None, geo, i)
            records.append(cur)
            continue
        if H_FRAMEWORK.match(line):
            group, cur = ("framework", None), None
            continue
        if line.startswith("## "):
            group, cur = None, None
            continue
        if group and group[0] == "industry":
            m = H_SECTION.match(line)
            if m:
                cur = RawRecord("industry_kb", group[1], int(m.group(1)), m.group(2), i)
                records.append(cur)
                continue
        if group and group[0] == "framework" and line.startswith("### "):
            title = line[4:].strip()
            cur = RawRecord("framework", slug(title), None, title, i)
            records.append(cur)
            continue
        if cur is None:
            continue
        s = line.strip()
        if not s or s == "---" or s.startswith("> **Nota") or (s.startswith("*") and s.endswith("*") and not s.startswith("**") and not s.startswith("* ")):
            continue
        if s.startswith("> Data setakat"):
            if cur.cap_line is not None:
                errors.append(f"baris {i}: dua baris cap dalam satu rekod ({cur.kind} {cur.key})")
            cur.cap_line = s
        elif s.startswith("> Maksud:"):
            cur.maksud = s[len("> Maksud:"):].strip()
        elif s.startswith("> Implikasi untuk SME:"):
            cur.implikasi = s[len("> Implikasi untuk SME:"):].strip()
        elif cur.kind == "regional" and line.startswith("### "):
            cur.body.append(s)
        elif line.startswith("### "):
            # sub-tajuk dalam bahagian industri tidak dijangka; kekalkan dalam teks
            cur.body.append(s)
        elif s.startswith("> "):
            errors.append(f"baris {i}: baris blockquote tidak dikenali: {s[:50]}")
        else:
            cur.body.append(s)
    return records, errors
