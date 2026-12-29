"""Belajar daripada data pengguna tanpa identiti (Faz setuju 2026-12-27; dokumen 2 bahagian 7, peraturan 5).
Kod, bukan model: hanya harga jual, kos bahan, sewa, yuran lesen, cara menjual, peringkat bisnes dan jenis barang diambil. Ayat, nama, emel, nama kedai, ID akaun dan ruangan tidak disimpan di sini.
Barang, unit, cara dan tempat datang daripada senarai tetap; yang lain ditulis "belum dikelaskan", supaya nama orang atau kedai tidak boleh terselit.
Setiap butir disimpan sebagai kiraan berasingan mengikut suku tahun, tanpa masa atau turutan, jadi harga dan sewa daripada satu mesej tidak boleh dipadankan semula.
Seorang pengguna dikira sekali bagi setiap kumpulan dalam satu suku tahun (tanda HMAC yang berbeza bagi setiap kumpulan). Kumpulan hanya boleh dibaca selepas `MIN_PENGGUNA` pengguna berbeza.
Dua kunci: suis `learning` dalam bilik kerja (lalai mati sehingga peguam setuju) dan persetujuan `belajar` pengguna sendiri. Hasilnya untuk kajian dalaman sahaja: agent tidak memakainya dan pengguna lain tidak melihatnya.
Ia "laporan pengguna, belum disahkan" dan tidak masuk `kb-data/` tanpa sumber dan penyemak bebas (peraturan 2 dan 6)."""
import hmac, re
from decimal import Decimal
from . import catatan, persetujuan, pilih_lokasi, sulit, tetapan
from .quota import MY_OFFSET

PERSETUJUAN = "belajar"
MIN_PENGGUNA = 5  # Faz 2026-12-27
SIMPAN_SUKU = 4  # suku tahun yang disimpan (ANDAIAN)
MAKS_BUTIR = 8  # butir daripada satu mesej (ANDAIAN)
MAKS_NILAI = Decimal(1000000)
BELUM = "belum dikelaskan"
NEGARA = "Malaysia"
NAMA = {"jual": "Harga jual", "kos": "Kos bahan", "sewa": "Sewa", "lesen": "Yuran lesen", "cara": "Cara menjual", "peringkat": "Peringkat bisnes", "minat": "Barang yang dijual atau diminati"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS user_facts (period TEXT, kind TEXT, item TEXT, unit TEXT, place TEXT, value TEXT, count INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (period, kind, item, unit, place, value)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS user_fact_tags (period TEXT, tag TEXT, user_tag TEXT, PRIMARY KEY (period, tag, user_tag)) WITHOUT ROWID;
"""

_I = re.I
# Senarai tetap: nama yang disimpan dan coraknya. Yang lebih khusus didahulukan.
BARANG = [(n, re.compile(r"\b(?:%s)\b" % (p or re.escape(n)), _I)) for n, p in (
    ("nasi lemak", None), ("nasi ayam", None), ("nasi campur", None), ("nasi goreng", None), ("nasi kerabu", None), ("nasi box", r"nasi (?:box|kotak)"), ("mi goreng", r"m(?:i|ee) goreng"),
    ("laksa", None), ("satay", r"sat(?:ay|e)"), ("burger", None), ("spaghetti", r"spa(?:g|gh)etti"), ("pizza", None), ("ayam gunting", None), ("ayam goreng", None), ("kek batik", None), ("kek", r"kek|cake"),
    ("karipap", None), ("kerepek", r"kerepek|keropok"), ("kuih", None), ("biskut", r"biskut|cookies?"), ("roti canai", None), ("roti", None), ("sambal", None), ("makanan sejuk beku", r"frozen(?: food)?|sejuk beku"),
    ("teh tarik", None), ("teh ais", None), ("kopi", r"kopi|coffee|americano|latte"), ("air balang", None), ("jus", None), ("katering", r"kater\w+|catering"),
    ("beras", None), ("ayam", None), ("telur", None), ("daging", None), ("ikan", None), ("minyak masak", None), ("tepung", None), ("gula", None), ("santan", None), ("ikan bilis", None), ("bungkusan", r"bungkusan|pembungkusan|packaging|kotak|bekas"),
    ("tudung", r"tudung|shawl|bawal"), ("baju kurung", None), ("baju t", r"t-?shirt|baju t"), ("jaket", None), ("baju", None), ("kasut", None), ("beg", None), ("kain", None),
    ("minyak wangi", r"minyak wangi|perfume|attar"), ("sabun", None), ("penjagaan kulit", r"skincare|serum|penjagaan kulit"), ("kosmetik", None), ("lilin", None), ("kraftangan", r"kraf\w*"),
    ("tuisyen", r"tuis(?:y|h)en|tuition"), ("dobi", None), ("cuci kereta", None), ("potong rambut", None), ("pembersihan rumah", r"cuci rumah|pembersihan rumah|kemas rumah"), ("baik pulih rumah", r"ubah suai|renovat\w*|baik pulih"))]
UNIT = [(n, re.compile(r"(?:\bse|\b1 |\bsatu |\bper |/ ?|\bsetiap )(?:%s)\b" % p, _I)) for n, p in (
    ("sebungkus", "bungkus|pek|pack"), ("sebiji", "biji"), ("sepotong", "potong"), ("sekilogram", "kilo(?:gram)?|kg"), ("sehelai", "helai"), ("sebotol", "botol"), ("secawan", "cawan|cup"), ("sekotak", "kotak|box"),
    ("sepinggan", "pinggan"), ("sepasang", "pasang"), ("seorang", "orang|pax|kepala"), ("satu set", "set"), ("sehari", "hari"), ("sebulan", "bulan|month"), ("setahun", "tahun|year"), ("sejam", "jam"), ("seunit", "unit"))]
PREMIS = [(n, re.compile(r"\b(?:%s)\b" % p, _I)) for n, p in (("tapak pasar malam", "pasar malam"), ("gerai", "gerai|tapak"), ("kios", r"kiosk?|kios"), ("trak makanan", r"food ?truck|trak makanan"), ("dapur", "dapur"), ("pejabat", "pejabat|ofis"), ("kedai", "kedai|premis|lot"))]
LESEN = [(n, re.compile(r"\b(?:%s)\b" % p, _I)) for n, p in (("pendaftaran SSM", "ssm"), ("sijil halal", "halal"), ("suntikan tifoid", "tifoid|typhoid"), ("kursus pengendali makanan", "kursus|pengendali makanan"), ("lesen perniagaan", "lesen|permit"))]
CARA = [(n, re.compile(r"\b(?:%s)\b" % p, _I)) for n, p in (("dari rumah", r"dari(?:pada)? rumah|di rumah"), ("pasar malam", "pasar malam"), ("gerai", "gerai"), ("trak makanan", r"food ?truck|trak makanan"),
        ("dalam talian", r"online|dalam talian|whatsapp|shopee|tiktok|instagram|facebook"), ("ejen atau dropship", r"ejen|agent|dropship\w*|stokis"), ("tempahan", r"tempahan|pre-?order"), ("kedai", "kedai|butik|kafe|restoran"))]
_RM = re.compile(r"\bRM\s?(\d[\d,]*(?:\.\d{1,2})?)(?!\d)(\s?(?:ribu|k)\b)?|\b(\d{1,3})\s?sen\b", _I)
_JENIS = (("sewa", re.compile(r"\b(?:sewa\w*|rental|rent)\b", _I)), ("lesen", re.compile(r"\b(?:lesen|permit|ssm|sijil halal|tifoid|typhoid)\b", _I)),
          ("kos", re.compile(r"\b(?:kos|bahan|pembekal|supplier|cost|beli)\b", _I)), ("jual", re.compile(r"\b(?:harga|jual|menjual|dijual|price|sell\w*)\b", _I)))
# Wang peribadi dan hasil jualan bukan harga: tidak diambil (peraturan 5).
_BUKAN = re.compile(r"\b(?:gaji|upah|hutang|pinjam\w*|ansuran|simpanan|modal|bajet|untung|rugi|jualan|terjual|pendapatan|dapat|salary|loan|debt|profit|budget|capital|sales|deposit|cagaran)\b", _I)
_BELUM_BERLAKU = re.compile(r"\b(?:kalau|jika|andai\w*|katakan|misalnya|contoh\w*|sekiranya|nak|mahu|ingin|hendak|patut|cadang\w*|rancang\w*|bercadang|boleh|sasaran|target|mungkin|berapa|agak-?agak|if|should|want|plan\w*)\b", _I)
_SAYA = re.compile(r"\b(?:saya|aku|kami|i)\b", _I)
_PECAH = re.compile(r"[!;\n]+|(?<!\d)[.,]|[.,](?!\d)|\b(?:dan|tapi|tetapi|manakala|and|but)\b", _I)


def _pilih(senarai, *teks):
    """Nama pertama dalam senarai tetap, daripada teks yang paling dekat dahulu; kosong jika tiada."""
    for t in teks:
        jumpa = next((n for n, p in senarai if p.search(t)), "")
        if jumpa:
            return jumpa
    return ""


def kesan(teks):
    """Butir pasaran dalam satu mesej: [{"kind", "item", "unit", "value"}]. Andaian, rancangan, soalan, wang peribadi dan klausa dengan lebih satu harga dilangkau, kerana maksudnya tidak pasti."""
    out = []
    for ayat in re.split(r"(?<=[.!?])\s+|\n+", str(teks or "")):
        for klausa in _PECAH.split(ayat):
            nilai = list(_RM.finditer(klausa))
            if len(nilai) != 1 or klausa.rstrip().endswith("?") or _BUKAN.search(klausa) or _BELUM_BERLAKU.search(klausa):
                continue
            jenis = next((j for j, p in _JENIS if p.search(klausa)), None)
            m = nilai[0]
            v = Decimal(m.group(3)) / 100 if m.group(3) else Decimal(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1)
            if not jenis or not 0 < v <= MAKS_NILAI:
                continue
            item = _pilih(PREMIS, klausa) if jenis == "sewa" else _pilih(LESEN, klausa) if jenis == "lesen" else _pilih(BARANG, klausa, ayat)
            b = {"kind": jenis, "item": item or BELUM, "unit": _pilih(UNIT, klausa) or "unit tidak disebut", "value": format(v.quantize(Decimal("0.01")).normalize(), "f")}
            if b not in out:
                out.append(b)
        if _SAYA.search(ayat) and re.search(r"\b(?:jual|menjual|berniaga|sell)\b", ayat, _I) and not _BELUM_BERLAKU.search(ayat):
            cara = _pilih(CARA, ayat)
            if cara:
                out.append({"kind": "cara", "item": cara, "unit": "", "value": ""})
    diri = catatan.kesan(teks)
    if diri.get("tujuan"):
        out.append({"kind": "peringkat", "item": diri["tujuan"], "unit": "", "value": ""})
    if diri.get("produk") and _pilih(BARANG, diri["produk"]):
        out.append({"kind": "minat", "item": _pilih(BARANG, diri["produk"]), "unit": "", "value": ""})
    return [b for i, b in enumerate(out) if b not in out[:i]][:MAKS_BUTIR]


def ayat(b):
    """Satu butir harga sebagai ayat untuk panel Sumber."""
    barang = "" if b["item"] == BELUM else " " + b["item"]
    return "%s%s: RM%s%s" % (NAMA[b["kind"]], barang, b["value"], "" if b["unit"].startswith("unit ") else " " + b["unit"])


def sedia(db):
    with db.lock:
        db.conn.executescript(SCHEMA)


def suku(now, tolak=0):
    t = now + MY_OFFSET
    n = t.year * 4 + (t.month - 1) // 3 - tolak
    return "%d-S%d" % (n // 4, n % 4 + 1)


def hidup(db):
    return tetapan.get_flag(db, tetapan.LEARNING)


def dibenarkan(db, user_id):
    return hidup(db) and persetujuan.ada(db, user_id, PERSETUJUAN)


def _tempat(teks, bilik):
    """Peringkat tempat: daerah, negeri dan negara. Lebih daripada satu tempat dalam mesej bermaksud tempatnya tidak pasti, jadi negara sahaja."""
    sebut = pilih_lokasi.kesan_tempat(teks)
    negeri, daerah = sebut[0] if len(sebut) == 1 else (None, None) if sebut else pilih_lokasi.tapis_sah(bilik) or (None, None)
    return [x for x in ("%s, %s" % (daerah, negeri) if daerah else None, negeri, NEGARA) if x]


def catat(db, user_id, teks, bilik, now):
    """Simpan butir pasaran daripada satu mesej. Pulang bilangan butir baharu; 0 tanpa suis atau persetujuan."""
    if not dibenarkan(db, user_id):
        return 0
    butir = kesan(teks)
    if not butir:
        return 0
    kunci = sulit.subkey("belajar")
    cincang = lambda *x: hmac.new(kunci, "|".join(x).encode(), "sha256").hexdigest()
    period, n = suku(now), 0
    with db.transaction():
        for b in butir:
            baharu = False
            for tempat in _tempat(teks, bilik):
                kumpulan = (b["kind"], b["item"], b["unit"], tempat)
                tanda = cincang("kumpulan", period, *kumpulan)
                if not db.execute("INSERT OR IGNORE INTO user_fact_tags VALUES (?,?,?)", (period, tanda, cincang("orang", tanda, str(user_id)))).rowcount:
                    continue  # pengguna ini sudah dikira dalam kumpulan ini pada suku yang sama
                db.execute("INSERT INTO user_facts VALUES (?,?,?,?,?,?,1) ON CONFLICT(period, kind, item, unit, place, value) DO UPDATE SET count=count+1", (period,) + kumpulan + (b["value"],))
                baharu = True
            n += baharu
        for jadual in ("user_facts", "user_fact_tags"):
            db.execute("DELETE FROM %s WHERE period<=?" % jadual, (suku(now, SIMPAN_SUKU),))
    return n


def _kuantil(nilai, p):
    """Nilai pada kedudukan `p` dalam senarai tersusun (kaedah kedudukan terdekat): sentiasa angka yang benar-benar dilaporkan."""
    return nilai[min(len(nilai) - 1, int(p * (len(nilai) - 1) + Decimal("0.5")))]


def ringkasan(db):
    """Untuk bilik kerja: kumpulan yang cukup pengguna sahaja. Julat ialah separuh di tengah, supaya angka pelik di hujung tidak dipaparkan."""
    kumpulan = {}
    for r in db.all("SELECT * FROM user_facts ORDER BY period DESC, kind, item, unit, place"):
        kumpulan.setdefault((r["period"], r["kind"], r["item"], r["unit"], r["place"]), []).append((r["value"], r["count"]))
    siap, menunggu = [], 0
    for (period, kind, item, unit, place), isi in kumpulan.items():
        n = sum(c for _, c in isi)
        if n < MIN_PENGGUNA:
            menunggu += 1
            continue
        nilai = sorted(Decimal(v) for v, c in isi if v for _ in range(c))
        siap.append({"suku": period, "jenis": NAMA[kind], "barang": item, "unit": unit, "tempat": place, "pengguna": n,
                     "tengah": str(_kuantil(nilai, Decimal("0.5"))) if nilai else "", "dari": str(_kuantil(nilai, Decimal("0.25"))) if nilai else "", "hingga": str(_kuantil(nilai, Decimal("0.75"))) if nilai else ""})
    siap.sort(key=lambda s: (s["suku"], s["pengguna"]), reverse=True)
    return {"hidup": hidup(db), "min": MIN_PENGGUNA, "siap": siap[:60], "menunggu": menunggu}
