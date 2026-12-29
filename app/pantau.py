"""Kiraan untuk papan bilik kerja (Faz setuju 2026-12-24): soalan mengikut industri dan topik, soalan tak terjawab, dan isyarat keselamatan.
Bilangan sahaja. Industri dan topik datang daripada senarai tetap dalam kod, jadi teks soalan, IP, emel dan ID pengguna tidak pernah masuk ke sini.
Corak soalan (Faz setuju 2026-12-27): bilangan mengikut jenis dalam `kunci.JENIS`, berapa yang perlu dibetulkan oleh titik semak dan berapa yang ditanda tidak membantu.
Kata dalam soalan disimpan sebagai cincangan berkunci sehingga `KATA_MIN` pengguna berbeza memakainya; barulah kata itu sendiri boleh dibaca. Cincangan pengguna berbeza bagi setiap kata, jadi ia tidak boleh dikumpul mengikut orang.
Skill (Faz setuju 2026-12-27): nama skill yang hidup bagi setiap jawapan, siapa menghidupkannya dan keputusan agent selepas alert, dengan masa sahaja.
Hari mengikut waktu Malaysia; baris lebih lama daripada `SIMPAN_HARI` dibuang."""
import datetime as dt, hmac, json, re
from . import cost, kemahiran, kunci, limits as L, safety, search, sulit
from .kb import INDUSTRY_NAMES, KUMPULAN_NAMES, kumpulan
from .quota import MY_OFFSET

SIMPAN_HARI = 90  # ANDAIAN, sama dengan kiraan lama dalam metrics.py
TOPIK = (("Modal", r"modal|bajet|pelaburan"), ("Harga jual", r"harga|caj"), ("Lesen dan peraturan", r"lesen|permit|halal|ssm|sst|peraturan|cukai|daftar"),
         ("Pesaing", r"pesaing|saingan|persaingan"), ("Sewa dan tempat", r"sewa|tapak|lokasi|premis"), ("Gaji dan pekerja", r"gaji|upah|pekerja|staf"),
         ("Untung dan unjuran", r"untung|margin|unjuran|pulang modal|pendapatan"), ("Pembekal dan bahan", r"pembekal|supplier|bahan|stok"),
         ("Risiko", r"risiko|rugi"), ("Marketing dan kandungan", r"caption|poster|iklan|kempen|slogan|logo|jenama|promosi|marketing|pemasaran|video|warna|nama"),
         ("Pelanggan", r"pelanggan|pembeli|customer"), ("Pasaran", r"pasaran|trend|permintaan"))
LAIN = "Lain-lain"
TAK_TERJAWAB = ("no_data", "web_quota", "out_of_scope", "compare_thin", "unclear")

MASUK_GAGAL, KOD_SALAH, ADMIN_GAGAL, HAD_CUBAAN = "masuk_gagal", "kod_salah", "admin_gagal", "had_cubaan"
# (jenis, nama, tanda amaran bila bilangan sehari sampai). Ambang ialah ANDAIAN permulaan, belum diukur.
KESELAMATAN = ((MASUK_GAGAL, "Log masuk pengguna gagal", 20), (KOD_SALAH, "Kod jemputan salah", 20), (ADMIN_GAGAL, "Token bilik kerja salah", 3), (HAD_CUBAAN, "Sampai had cubaan", 10))
KOS_LUAR_BIASA = 3  # ANDAIAN: kos sehari melebihi 3 kali purata bajet sehari

SCHEMA = """
CREATE TABLE IF NOT EXISTS question_topics (date TEXT, industry TEXT, topic TEXT, answered INTEGER, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, industry, topic, answered));
CREATE TABLE IF NOT EXISTS security_events (date TEXT, kind TEXT, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, kind));
CREATE TABLE IF NOT EXISTS question_patterns (date TEXT, kind TEXT, asked INTEGER NOT NULL DEFAULT 0, fixed INTEGER NOT NULL DEFAULT 0, unhelpful INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, kind));
CREATE TABLE IF NOT EXISTS signal_counts (date TEXT, kind TEXT, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, kind));
CREATE TABLE IF NOT EXISTS skill_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, skills TEXT NOT NULL, alert TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS word_tags (word_tag TEXT, user_tag TEXT, date TEXT NOT NULL, PRIMARY KEY (word_tag, user_tag));
CREATE TABLE IF NOT EXISTS common_words (date TEXT, word TEXT, count INTEGER NOT NULL DEFAULT 0, unknown INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, word));
"""
ALERT, SKILL_TERKINI = ("hidup", "abai", "tanya"), 15  # keputusan agent selepas alert; jawapan terkini yang dipaparkan
KATA_MIN, KATA_SOALAN = 3, 40  # pengguna berbeza sebelum satu kata boleh dibaca; kata paling banyak daripada satu soalan
_KATA = re.compile(r"(?<![\w@.])[a-z]{3,18}(?![\w@])")
_UMUM = frozenset("yang dan atau untuk dengan dalam pada tidak tak akan telah adalah ialah dari daripada ini itu saya awak anda kami dia nak mahu boleh juga lagi sudah dah ada kalau jika bila apa macam mana kena perlu lah kan the and for with you are can this that what how".split())


def sedia(db):
    with db.lock:
        db.conn.executescript(SCHEMA)


def hari(now, tolak=0):
    return ((now + MY_OFFSET).date() - dt.timedelta(days=tolak)).isoformat()


def topik(q):
    s = str(q or "").lower()
    return next((nama for nama, corak in TOPIK if re.search(r"\b(?:%s)\w*" % corak, s)), LAIN)


def industri(q):
    ada = [i for i in search.match_industries(q) if i in INDUSTRY_NAMES]
    return ada[0] if len(ada) == 1 else ""


def catat_soalan(db, q, hasil, now):
    """Satu soalan yang sampai kepada agent. Ralat sistem (kod 5xx, kuota) dan input kosong tidak dikira."""
    if not hasil.get("ok") and hasil.get("code") not in TAK_TERJAWAB + ("rejected",):
        return
    dijawab = 0 if hasil.get("code") in TAK_TERJAWAB else 1
    with db.transaction():
        db.execute("INSERT INTO question_topics VALUES (?,?,?,?,1) ON CONFLICT(date, industry, topic, answered) DO UPDATE SET count=count+1", (hari(now), industri(q), topik(q), dijawab))
        db.execute("DELETE FROM question_topics WHERE date<?", (hari(now, SIMPAN_HARI),))


def _jenis(q):
    return kunci.kenal(str(q or "")) or [kunci.BELUM]


def _tambah_corak(db, jenis, now, asked=0, fixed=0, unhelpful=0):
    for j in jenis:
        db.execute("INSERT INTO question_patterns VALUES (?,?,?,?,?) ON CONFLICT(date, kind) DO UPDATE SET asked=asked+excluded.asked, fixed=fixed+excluded.fixed, unhelpful=unhelpful+excluded.unhelpful",
                   (hari(now), j, asked, fixed, unhelpful))


def catat_corak(db, user_id, q, hasil, now):
    """Jenis soalan dan kata yang dipakai, selepas satu soalan dijawab. Teks soalan dan ID pengguna tidak disimpan."""
    if not hasil.get("ok") and hasil.get("code") not in TAK_TERJAWAB:
        return
    jenis = _jenis(q)
    kunci_kata = sulit.subkey("corak-kata")
    cincang = lambda *x: hmac.new(kunci_kata, "|".join(x).encode(), "sha256").hexdigest()
    bersih = safety.tutup_hubungan(safety.clean_text(str(q)), ic=True) or ""
    kata = [k for k in dict.fromkeys(_KATA.findall(bersih.lower())) if k not in _UMUM][:KATA_SOALAN]
    with db.transaction():
        _tambah_corak(db, jenis, now, asked=1, fixed=int(bool(hasil.get("disemak"))))
        for k in kata:
            tanda = cincang("kata", k)
            db.execute("INSERT INTO word_tags VALUES (?,?,?) ON CONFLICT(word_tag, user_tag) DO UPDATE SET date=excluded.date", (tanda, cincang("orang", k, str(user_id)), hari(now)))
            if db.one("SELECT COUNT(*) AS n FROM word_tags WHERE word_tag=?", (tanda,))["n"] >= KATA_MIN:
                db.execute("INSERT INTO common_words VALUES (?,?,1,?) ON CONFLICT(date, word) DO UPDATE SET count=count+1, unknown=unknown+excluded.unknown", (hari(now), k, int(jenis == [kunci.BELUM])))
        for jadual in ("question_patterns", "word_tags", "common_words"):
            db.execute("DELETE FROM %s WHERE date<?" % jadual, (hari(now, SIMPAN_HARI),))


def catat_penilaian(db, q, lama, baru, now):
    """Tambah atau tolak satu "tidak membantu" bagi jenis soalan itu apabila penilaian berubah."""
    beza = int(baru is False) - int(lama is False)
    if beza and q:
        with db.transaction():
            _tambah_corak(db, _jenis(q), now, unhelpful=beza)


def corak(db, now, bil=7):
    mula = hari(now, bil - 1)
    jenis = [{"nama": kunci.NAMA.get(r["kind"], r["kind"]), "ditanya": r["a"], "dibaiki": r["f"], "tidak_membantu": max(r["u"], 0)} for r in
             db.all("SELECT kind, SUM(asked) AS a, SUM(fixed) AS f, SUM(unhelpful) AS u FROM question_patterns WHERE date>=? GROUP BY kind ORDER BY a DESC, kind", (mula,))]
    kata = [[r["word"], r["n"], r["u"]] for r in db.all("SELECT word, SUM(count) AS n, SUM(unknown) AS u FROM common_words WHERE date>=? GROUP BY word ORDER BY u DESC, n DESC, word LIMIT 20", (mula,))]
    return {"jenis": jenis, "kata": kata, "kata_min": KATA_MIN}


ISYARAT = ("edit", "ulang", "gagal")  # soalan diedit, soalan sama dihantar semula, jawapan yang tidak sampai


def catat_isyarat(db, jenis, now):
    """Satu isyarat daripada skrin pengguna. Bilangan sehari sahaja."""
    if jenis in ISYARAT:
        with db.transaction():
            db.execute("INSERT INTO signal_counts VALUES (?,?,1) ON CONFLICT(date, kind) DO UPDATE SET count=count+1", (hari(now), jenis))
            db.execute("DELETE FROM signal_counts WHERE date<?", (hari(now, SIMPAN_HARI),))


def isyarat(db, now, bil=7):
    ada = {r["kind"]: r["n"] for r in db.all("SELECT kind, SUM(count) AS n FROM signal_counts WHERE date>=? GROUP BY kind", (hari(now, bil - 1),))}
    return {j: ada.get(j, 0) for j in ISYARAT}


def catat_skill(db, s, now):
    """Skill yang hidup bagi satu jawapan. Nama skill dan masa sahaja: tiada soalan, ruangan atau pengguna."""
    if not isinstance(s, dict):
        return
    skills = {k: v for k, v in s["skill"].items() if k in kemahiran.KAD and v in ("kod", "agent")}
    with db.transaction():
        db.execute("INSERT INTO skill_log (at, skills, alert) VALUES (?,?,?)", ((now + MY_OFFSET).strftime("%Y-%m-%dT%H:%M"), json.dumps(skills), s["alert"] if s["alert"] in ALERT else ""))
        db.execute("DELETE FROM skill_log WHERE at<?", (hari(now, SIMPAN_HARI),))


def skill(db, now, bil=7):
    baris = [(r["at"], json.loads(r["skills"]), r["alert"]) for r in db.all("SELECT at, skills, alert FROM skill_log WHERE at>=? ORDER BY id DESC", (hari(now, bil - 1),))]
    guna = {k: [sum(b[1].get(k) == s for b in baris) for s in ("kod", "agent")] for k in kemahiran.KAD}
    return {"jawapan": len(baris), "tiada": sum(not b[1] for b in baris), "alert": {a: sum(b[2] == a for b in baris) for a in ALERT},
            "guna": sorted(([k, kemahiran.BILA[k], *n] for k, n in guna.items()), key=lambda x: (-x[2] - x[3], x[0])),
            "terkini": [[a[8:10] + "/" + a[5:7] + " " + a[11:], list(s.items()), al] for a, s, al in baris[:SKILL_TERKINI]]}


def catat_keselamatan(db, jenis, now):
    with db.transaction():
        db.execute("INSERT INTO security_events VALUES (?,?,1) ON CONFLICT(date, kind) DO UPDATE SET count=count+1", (hari(now), jenis))
        db.execute("DELETE FROM security_events WHERE date<?", (hari(now, SIMPAN_HARI),))


def _senarai(db, sql, p):
    return [[r[0], r[1]] for r in db.all(sql, p)]


def ringkasan(db, now, bil=7):
    """Papan utama: bilangan sebenar daripada pangkalan akaun bagi `bil` hari terakhir."""
    tarikh = [hari(now, i) for i in range(bil - 1, -1, -1)]
    mula = tarikh[0]
    hr = "date(m.created_at, '+%d hours')" % L.MALAYSIA_UTC_OFFSET_HOURS
    aktif = {r["d"]: r["a"] for r in db.all("SELECT %s AS d, COUNT(DISTINCT r.user_id) AS a FROM messages m JOIN rooms r ON r.id=m.room_id "
                                            "WHERE m.role='user' AND %s>=? GROUP BY d" % (hr, hr), (mula,))}
    soalan = dict(_senarai(db, "SELECT date, SUM(count) FROM question_topics WHERE date>=? GROUP BY date", (mula,)))  # sumber sama dengan topik, supaya jumlahnya sepadan
    unik = db.one("SELECT COUNT(DISTINCT r.user_id) AS n FROM messages m JOIN rooms r ON r.id=m.room_id WHERE m.role='user' AND %s>=?" % hr, (mula,))["n"]
    ruangan = db.one("SELECT COUNT(*) AS n FROM rooms WHERE date(created_at, '+%d hours')>=?" % L.MALAYSIA_UTC_OFFSET_HOURS, (mula,))["n"]
    ikut = {}  # bahagian KB dijumlahkan mengikut industri yang dipaparkan
    for a, n in _senarai(db, "SELECT industry, SUM(count) AS n FROM question_topics WHERE date>=? GROUP BY industry ORDER BY n DESC, industry", (mula,)):
        nama = KUMPULAN_NAMES.get(kumpulan(a)) or INDUSTRY_NAMES.get(a, "Tiada industri disebut")
        ikut[nama] = ikut.get(nama, 0) + n
    ind = [[a, n] for a, n in sorted(ikut.items(), key=lambda x: -x[1])[:6]]
    tak = [["%s (%s)" % (r["topic"], INDUSTRY_NAMES[r["industry"]]) if r["industry"] in INDUSTRY_NAMES else r["topic"], r["n"]] for r in
           db.all("SELECT industry, topic, SUM(count) AS n FROM question_topics WHERE date>=? AND answered=0 GROUP BY industry, topic ORDER BY n DESC, topic LIMIT 10", (mula,))]
    return {"tarikh": tarikh, "aktif": [aktif.get(d, 0) for d in tarikh], "soalan": [soalan.get(d, 0) for d in tarikh], "aktif_unik": unik, "ruangan": ruangan,
            "industri": ind, "tak_terjawab": tak, "tak_terjawab_jumlah": db.one("SELECT COALESCE(SUM(count),0) AS n FROM question_topics WHERE date>=? AND answered=0", (mula,))["n"],
            "topik": _senarai(db, "SELECT topic, SUM(count) AS n FROM question_topics WHERE date>=? GROUP BY topic ORDER BY n DESC, topic LIMIT 8", (mula,)),
            "corak": corak(db, now, bil), "skill": skill(db, now, bil), "keselamatan": keselamatan(db, now, bil)}


def keselamatan(db, now, bil=7):
    ini, mula = hari(now), hari(now, bil - 1)
    kira = {(r["kind"], r["date"] == ini): r["n"] for r in db.all("SELECT kind, date, SUM(count) AS n FROM security_events WHERE date=? GROUP BY kind", (ini,))}
    minggu = {r["kind"]: r["n"] for r in db.all("SELECT kind, SUM(count) AS n FROM security_events WHERE date>=? GROUP BY kind", (mula,))}
    out = [{"nama": nama, "hari_ini": str(kira.get((k, True), 0)), "minggu": str(minggu.get(k, 0)), "amaran": kira.get((k, True), 0) >= had} for k, nama, had in KESELAMATAN]
    kos = db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date=?", (ini,))["c"]
    kos7 = db.one("SELECT COALESCE(SUM(cost_micro_usd),0) AS c FROM daily_costs WHERE date>=?", (mula,))["c"]
    purata = int(L.CLAUDE_MONTHLY_BUDGET_USD) * L.MICRO // 30
    out.append({"nama": "Kos Claude", "hari_ini": "USD %.2f" % (kos / L.MICRO), "minggu": "USD %.2f" % (kos7 / L.MICRO),
                "amaran": kos > KOS_LUAR_BIASA * purata or cost.level_for(cost.month_cost_micro(db, now)) != "normal"})
    return out
