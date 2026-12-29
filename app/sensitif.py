"""Corak data peribadi yang disekat dalam setiap kotak taip (Faz 2026-12-27; peraturan 5). Satu sumber bagi pelayan dan telefon:
`web/src/sensitif.json` dijana daripada senarai ini dengan `python3 -m app.sensitif --tulis` dan disemak oleh `test_sensitif.py`.
Corak ditulis dengan sintaks yang sama dalam Python dan JavaScript. Kumpulan 1 ialah teks yang kekal; selebihnya diganti `ruang`.
Harga, modal, bandar, nama jalan dan nama kedai tidak disentuh supaya jawapan tidak terjejas."""
import json, os, re, sys

_P = r"[\s.\-()]{0,2}"  # pemisah yang orang guna dalam nombor
_AKAUN = r"(?=(?:[ \-]?\d){9})(?:\d{9,17}|\d{2,5}(?:[ \-]\d{2,7}){2,4})(?!\d)"
_BANK = r"(?:maybank|cimb|bsn|rhb|public bank|hong leong|ambank|bank islam|bank rakyat|bank muamalat|affin|alliance|agrobank)"
_JALAN = r"(?:jalan|jln|lorong|lrg|persiaran|lebuh|taman|tmn)"
# (jenis, corak, ruang). Turutan penting: yang lebih khusus dahulu.
JENIS = (
    ("emel", r"()[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", "[emel]"),
    ("kad", r"()(?<![\d.,])(?:[2-6]\d{3}([ \-]?)\d{4}\2\d{4}\2\d{4}|3[47]\d{2}[ \-]?\d{6}[ \-]?\d{5})(?!\d)", "[nombor kad]"),
    ("akaun", r"(\b(?:akaun|account|acct|acc|%s)\b(?:(?!\brm)[^\d\n]){0,30})%s" % (_BANK, _AKAUN), "[nombor akaun]"),
    ("ic", r"()\b\d{6}[\s\-]?\d{2}[\s\-]?\d{4}\b", "[nombor IC]"),
    # Bimbit (012-345 6789, +60 12.345.6789) dan talian tetap (03-8911 2233). Perpuluhan seperti 0.30 dan 12,000 tidak kena.
    ("telefon", r"()(?<!\d)(?<!\d[.,])\(?(?:(?:\+\s?60%s|60|0)1\d(?:%s\d){7,8}|(?:\+\s?60%s|0)[3-9](?:%s\d){7,8})(?!\d)" % (_P, _P, _P, _P), "[nombor telefon]"),
    ("akaun", r"()(?<![\d.,])%s(?=\s*[,(]?\s*%s\b)" % (_AKAUN, _BANK), "[nombor akaun]"),
    # Nombor rumah sahaja; nama jalan, taman dan bandar kekal kerana agent memerlukan kawasannya.
    ("alamat", r"()\b(?:no|nombor|lot|unit|blok|block)\b\.?\s*:?\s*[a-z]{0,2}\-?\d{1,4}[a-z]?(?:[\-/]\d{1,4}[a-z]?){0,3}\s*,?\s*(?=%s\b)" % _JALAN, "[nombor rumah], "),
    ("alamat", r"(^|\b(?:di|ke|alamat|rumah)\s*:?\s+)\d{1,4}[a-z]?(?:[\-/]\d{1,4}[a-z]?){0,3}\s*,\s*(?=%s\b)" % _JALAN, "[nombor rumah], "),
)
CORAK = tuple((j, re.compile(c, re.I), r) for j, c, r in JENIS)
FAIL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "src", "sensitif.json")


def kesan(teks):
    """Jenis data peribadi dalam teks, tanpa ulangan. Nilainya tidak dipulangkan."""
    return _semak(teks)[0]


def sorok(teks):
    return _semak(teks)[1]


def _semak(teks):
    """(jenis, teks tersorok). Satu demi satu, supaya nombor akaun yang sudah disorok tidak dikira sekali lagi sebagai IC."""
    jenis, t = [], str(teks or "")
    for j, c, ruang in CORAK:
        t, n = c.subn(lambda m: m.group(1) + ruang, t)
        if n and j not in jenis:
            jenis.append(j)
    return jenis, t


def fail_web():
    return json.dumps([{"jenis": j, "corak": c, "ruang": r} for j, c, r in JENIS], ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__" and "--tulis" in sys.argv:
    with open(FAIL, "w", encoding="utf-8") as f:
        f.write(fail_web())
