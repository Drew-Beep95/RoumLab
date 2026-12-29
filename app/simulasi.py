"""Enjin simulasi bisnes (Faz setuju 2026-12-25, dokumen 2 bahagian 4.13b): 90 hari trak makanan sewa, dikira kod, tanpa model dan rangkaian.
Tiga lapisan: peniaga (modal dan tingkah laku), pelanggan (rawak, permintaan sebenar tersembunyi) dan dunia (hujan, kerosakan, kos bahan naik).
Hasil ialah julat daripada andaian yang dinyatakan, bukan ramalan, bukan peluang berjaya dan bukan nasihat (peraturan 4).
Kos dibaca daripada kb-data; angka kajian daripada nota/nota-ciri-makmal-2026-12-25.md; selebihnya bertanda Andaian dalam SUIS dan TETAP.
Perkara yang tidak dikira disenaraikan dalam TIDAK_DIKIRA dan peraturan kiraan tanpa sumber dalam ANDAIAN_KIRAAN.
Penjana nombor rawak ditulis sendiri dan hanya memakai tambah, darab dan punca kuasa dua supaya benih yang sama memberi hasil yang sama di mana-mana."""
from math import floor, sqrt
from . import kbdata

HARI = 90
UJIAN = 10000
JARAK_ULANG = 7     # hari sebelum pelanggan yang suka datang semula
HARGA_ASAS = 12.0   # harga yang permintaan asas merujuk

# Tingkah laku setiap peniaga ialah watak rekaan. Semua nilainya Andaian.
# harap: berapa kali ganda jangkaan awal berbanding sebenar; belajar: cepatnya melaras stok; lebih: stok lebih yang disediakan;
# belanja: duit bisnes diambil untuk rumah sehari; berhenti: bahagian modal yang mencetuskan garis berhenti (0 = tiada).
# panik: peratus harga dipotong selepas beberapa hari teruk; lekat: berapa kali dia menambah duit simpanan bila sampai garis atau duit habis.
PENIAGA = {
    "ani": {"nama": "Kak Ani", "sikap": "Berhati-hati", "cerita": "Catat setiap hari dan berhenti ikut rancangan.",
            "modal": 15000, "hari_minggu": 6, "harap": 1.0, "belajar": 0.3, "lebih": 1.05, "belanja": 40, "berhenti": 0.3, "panik": 0, "lekat": 0},
    "man": {"nama": "Man", "sikap": "Berani", "cerita": "Yakin laku, masak banyak, jarang tengok akaun, potong harga bila panik.",
            "modal": 25000, "hari_minggu": 6, "harap": 1.6, "belajar": 0.05, "lebih": 1.25, "belanja": 80, "berhenti": 0.0, "panik": 20, "lekat": 0},
    "siti": {"nama": "Siti", "sikap": "Sambilan", "cerita": "Masih bekerja, jadi tiga hari sahaja seminggu.",
             "modal": 12000, "hari_minggu": 3, "harap": 1.2, "belajar": 0.3, "lebih": 1.1, "belanja": 0, "berhenti": 0.3, "panik": 0, "lekat": 0},
    "din": {"nama": "Pak Din", "sikap": "Sayang bisnes", "cerita": "Susah lepaskan, tambah duit simpanan bila kering.",
            "modal": 20000, "hari_minggu": 6, "harap": 1.2, "belajar": 0.1, "lebih": 1.1, "belanja": 60, "berhenti": 0.0, "panik": 0, "lekat": 2},
}

_KOS = {  # kunci: (item dalam kb-data/fnb/fnb-food-truck.csv, label)
    "sewa_trak": ("Sewa trak makanan siap (model penyewaan), bulanan", "Sewa trak sebulan"),
    "bahan_api": ("Bahan api trak dan penyelenggaraan (angka gabungan)", "Bahan api dan baiki sebulan"),
    "penjana": ("Sewa penjana elektrik trak makanan (harga mula)", "Sewa penjana sebulan"),
    "lesen": ("Lesen dan permit PBT, deposit serta pemeriksaan trak makanan", "Lesen, permit, deposit PBT dan pemeriksaan"),
    "yuran_acara": ("Yuran sertaan pasar pop-up atau festival untuk food truck", "Yuran satu acara"),
}
TIDAK_DIKIRA = "gaji pekerja, peralatan, gas dan minyak penjana, deposit sewa trak dan tapak, cukai dan pinjaman"
ANDAIAN_KIRAAN = (  # peraturan dalam `satu` yang tiada angka sumber, dinyatakan kepada pengguna
    "Hidangan yang tidak terjual pada hari itu dibuang.",
    "Selepas setiap belian, pelanggan yang suka kembali 7 hari kemudian. Jika hari itu tutup, dia datang pada hari buka berikutnya.",
    "Peniaga melaras jumlah masakan daripada berapa ramai yang mahu membeli, cepat atau lambat ikut wataknya.",
    "Harga tidak dinaikkan bila kos bahan naik.",
    "Kos sebulan dibayar pada hari 1, 31 dan 61.",
    "Satu acara dianggap satu hari.",
    "Orang yang datang selepas makanan habis tidak kembali.",
    "Pelanggan ulang yang tidak datang kerana hujan tidak menggantikannya pada hari lain.",
    "Di acara, pelanggan ulang dianggap mengikut trak ke acara seterusnya pada kadar yang sama.",
    "Jangkaan masakan pertama tidak berubah bila harga diubah.",
)

# Suis yang pengguna boleh ubah: lalai, julat, dan julat ujian (rendah, tinggi) untuk mencari perkara paling menentukan.
SUIS = {
    "pelanggan": {"label": "Pelanggan baharu sehari", "tetap": 30, "acara": 90, "min": 5, "max": 200, "langkah": 5, "uji": (0.5, 1.5), "nisbah": True,
                  "status": "Andaian", "kosong": True, "sebab": "Tiada data Malaysia. Kita andaikan 30 di tapak tetap dan 90 di acara.",
                  "ujian": "Berdiri di tapak itu tiga malam. Kira berapa orang lalu dan berapa yang membeli di trak lain."},
    "ulang": {"label": "Datang semula", "tetap": 15, "acara": 15, "min": 0, "max": 60, "langkah": 1, "uji": (7, 36), "unit": "%",
              "status": "Andaian", "kosong": True, "sebab": "Tiada data Malaysia. Penjual perisian restoran memberi 7% hingga 36% dengan takrif dan tempoh berbeza.",
              "ujian": "Beri setiap pembeli kad bercop. Selepas dua minggu, kira berapa kad yang kembali."},
    "harga": {"label": "Harga satu hidangan", "tetap": 12, "acara": 12, "min": 6, "max": 20, "langkah": 0.5, "unit": "RM", "uji": None,
              "status": "Bersumber", "sebab": "RM12 hingga RM13 di satu trak nasi lemak, Petaling Jaya. Satu peniaga, bukan purata. Kesan harga bergantung pada andaian peka harga 1.5; dengan 0.81 daripada kajian AS, harga lebih tinggi biasanya nampak lebih baik.",
              "sumber": "Focus Malaysia, 13 Disember 2024"},
    "bahan": {"label": "Kos bahan satu hidangan", "tetap": 4.2, "acara": 4.2, "min": 1, "max": 10, "langkah": 0.1, "unit": "RM", "uji": (3, 5.4),
              "status": "Andaian", "sebab": "Belum ada resipi, jadi dianggap 35% daripada RM12. Ujian: 25% hingga 45%.",
              "ujian": "Masak 20 hidangan. Timbang dan catat resit setiap bahan, kemudian bahagi 20."},
    "hujan": {"label": "Jualan hilang bila hujan", "tetap": 40, "acara": 40, "min": 0, "max": 90, "langkah": 5, "unit": "%", "uji": (30, 60),
              "status": "Anggaran", "sebab": "Kata persatuan peniaga: 30% dan 40% hingga 60%. Bukan ukuran.",
              "sumber": "The Star, 29 Disember 2022 dan 28 November 2024",
              "ujian": "Catat jualan pada tiga malam hujan dan tiga malam kering di tapak yang sama."},
    "sehari": {"label": "Sewa tapak sehari", "label_acara": "Yuran satu acara", "tetap": 50, "acara": None, "min": 0, "max": 1000, "langkah": 10, "unit": "RM",
               "uji": (20, 150), "uji_acara": (100, 1000), "status": "Andaian", "kosong": True, "status_acara": "Anggaran",
               "sebab": "Tiada data: tiada kadar sewa tapak trak diterbitkan. Ujian: RM20 hingga RM150.",
               "sebab_acara": "Titik tengah RM100 hingga RM1,000 satu acara.", "sumber_acara": "Blog foodtruck.my, 2026-02-12",
               "ujian": "Tanya pemilik tapak kadar sebenar dan minta ia ditulis.", "ujian_acara": "Tanya tiga penganjur acara yuran sebenar dan berapa pengunjung tahun lepas."},
    "bulanan": {"label": "Kos tetap sebulan", "tetap": None, "acara": None, "min": 1000, "max": 8000, "langkah": 50, "unit": "RM", "uji": (2850, 4950),
                "status": "Anggaran", "sebab": "Sewa trak, bahan api, penjana dan pemasaran. Ujian: hujung rendah dan tinggi julat sumber.", "sumber": "Blog foodtruck.my, 2026-02-12",
                "ujian": "Minta sebut harga bertulis daripada dua penyewa trak."},
    # Suis perasaan: lalainya daripada watak dan ia tidak masuk senarai perkara untuk diuji; kosnya dikira oleh `kos_perasaan`.
    "harap": {"label": "Terlalu yakin", "tetap": None, "acara": None, "min": 0.5, "max": 3, "langkah": 0.1, "unit": " kali", "uji": None, "tenang": 1.0,
              "status": "Andaian", "sebab": "Jangkaan awal berbanding andaian pelanggan kita; 1 kali bermakna sama. Cermin ramalan boleh mengisinya, sebagai anggaran."},
    "panik": {"label": "Panik potong harga", "tetap": None, "acara": None, "min": 0, "max": 50, "langkah": 5, "unit": "%", "uji": None, "tenang": 0,
              "status": "Andaian", "sebab": "Selepas tiga hari buka yang teruk berturut-turut pada harga asal, harga dipotong sebanyak ini selama 14 hari."},
    "lekat": {"label": "Sukar berhenti", "tetap": None, "acara": None, "min": 0, "max": 5, "langkah": 1, "unit": " kali", "uji": None, "tenang": 0,
              "status": "Andaian", "sebab": "Berapa kali dia menambah RM2,500 simpanan dan bukan berhenti. Kajian menunjukkan ramai orang begini (nota psikologi), tetapi saiznya andaian kita."},
}

TETAP = {  # nilai yang tidak diubah pengguna dalam contoh ini
    "basah_basah": (0.642, "Hujan lagi selepas hari hujan", "Anggaran", "Subang, 1960 hingga 2014 (iopscience.iop.org 1529/5/052014)"),
    "kering_kering": (0.577, "Kering lagi selepas hari kering", "Anggaran", "Subang, 1960 hingga 2014 (iopscience.iop.org 1529/5/052014)"),
    "waktu_niaga": (0.5, "Hari hujan yang kena waktu berniaga", "Andaian", ""),
    "peka": (1.5, "Peka harga (belian turun bila harga naik)", "Andaian", "Kajian AS 0.81 untuk semua makan luar; satu trak dianggap lebih peka"),
    "peluang_bahan_naik": (0.125, "Peluang kos bahan melonjak dalam 90 hari", "Andaian", "Kira-kira separuh penjaja KL melihatnya naik 10% hingga 39% dalam setahun (KRI Working Paper 2/26), dibahagi empat suku"),
    "bahan_naik_min": (0.10, "Lonjakan kos bahan, paling rendah", "Anggaran", "KRI Working Paper 2/26, 894 penjaja KL"),
    "bahan_naik_max": (0.39, "Lonjakan kos bahan, paling tinggi", "Anggaran", "KRI Working Paper 2/26, 894 penjaja KL"),
    "rosak": (0.005, "Peluang trak rosak pada satu hari", "Andaian", ""),
    "hari_rosak": (3, "Hari tutup bila rosak", "Andaian", ""),
    "kos_rosak": (400, "Kos sekali rosak", "Andaian", ""),
    "sebaran": (0.5, "Permintaan sebenar mungkin tersasar sebanyak ini", "Andaian", "Peniaga belum kenal pelanggannya"),
    "pemasaran": (650, "Pemasaran sebulan", "Anggaran", "Titik tengah RM300 hingga RM1,000, blog foodtruck.my, 2026-02-12"),
    "tambah": (2500, "Simpanan yang dimasukkan setiap kali", "Andaian", ""),
    "hari_teruk": (3, "Hari teruk berturut-turut sebelum panik", "Andaian", ""),
    "ukur_teruk": (0.7, "Hari teruk: pelanggan kurang daripada bahagian jangkaan ini", "Andaian", ""),
    "tempoh_murah": (14, "Hari harga kekal dipotong", "Andaian", ""),
    "acara_minggu": (3, "Hari acara seminggu", "Andaian", ""),
}


class Rawak:
    """Mulberry32: 32 bit, benih yang sama memberi turutan yang sama dalam Python dan JavaScript."""
    __slots__ = ("a",)

    def __init__(self, benih):
        self.a = benih & 0xFFFFFFFF

    def u(self):
        self.a = a = (self.a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (a | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    def bil(self, purata, ragam):
        """Bilangan rawak di sekitar purata (hampir normal, tidak negatif)."""
        z = (self.u() + self.u() + self.u() - 1.5) * 2
        return max(0, floor(purata + z * sqrt(ragam) + 0.5))


def kos(rows=None):
    """Kos daripada kb-data: titik tengah julat bersama julat, status dan sumber asal."""
    baris = {r["item"]: r for r in kbdata.terkini(rows or kbdata.load_rows()) if r["kategori"] == "Food truck"}
    out = {}
    for k, (item, label) in _KOS.items():
        r = baris[item]
        lo, hi = float(r["nilai_min"]), float(r["nilai_max"])
        out[k] = {"nilai": (lo + hi) / 2, "min": lo, "max": hi, "label": label, "status": r["status"],
                  "sumber": r["sumber_url"], "tarikh": r["tarikh_sumber"], "jenis": r["jenis_sumber"]}
    return out


def tetapan(peniaga="ani", tempat="tetap", rows=None, **ubah):
    """Satu set angka rata untuk `satu`. `ubah` menggantikan suis atau nilai peniaga (contoh harga=10, modal=8000)."""
    if peniaga not in PENIAGA or tempat not in ("tetap", "acara"):
        raise ValueError("peniaga atau tempat tidak dikenali")
    p = {k: v for k, v in PENIAGA[peniaga].items() if not isinstance(v, str)}
    p.update({k: s[tempat] for k, s in SUIS.items() if s[tempat] is not None})
    p.update({k: v[0] for k, v in TETAP.items()})
    c = kos(rows)
    p["bulanan"] = c["sewa_trak"]["nilai"] + c["bahan_api"]["nilai"] + c["penjana"]["nilai"] + p.pop("pemasaran")
    p["mula"] = c["lesen"]["nilai"]
    acara = p.pop("acara_minggu")
    if tempat == "acara":
        p["sehari"] = c["yuran_acara"]["nilai"]
        p["hari_minggu"] = min(p["hari_minggu"], acara)
    asing = set(ubah) - set(p)
    if asing:
        raise ValueError("tetapan tidak dikenali: " + ", ".join(sorted(asing)))
    for k, v in ubah.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v < 0 or v > 1e7:
            raise ValueError("nilai tidak sah: " + k)
        p[k] = v
    if (not 1 <= p["hari_minggu"] <= 7 or p["harga"] <= 0 or p["modal"] <= 0
            or p["hari_minggu"] != floor(p["hari_minggu"]) or p["ulang"] > 100 or p["hujan"] > 100 or p["peka"] > 5
            or p["panik"] > 90 or p["lekat"] > 20 or p["lekat"] != floor(p["lekat"])
            or any(p[k] > 1 for k in ("berhenti", "belajar", "sebaran", "waktu_niaga", "rosak", "peluang_bahan_naik"))
            or not 0 < p["basah_basah"] < 1 or not 0 < p["kering_kering"] < 1):
        raise ValueError("nilai tidak sah")
    return p


def satu(p, benih, jejak=False):
    """Satu cerita 90 hari. Jejak: (tunai, 2 hujan waktu niaga atau 1 hari basah atau 0, terjual, buka, mahu membeli, dimasak, kos bahan, hasil jualan, kos baiki). Pulang dict: baki (tunai tolak duit tambahan), hari tamat, sebab ('' = cukup 90 hari), kali panik dan jejak harian jika diminta."""
    r = Rawak(benih * 2654435761 + 12345)
    u = r.u
    tunai = float(p["modal"]) - p["mula"]
    garis = p["berhenti"] * p["modal"]
    lekat, tambah = p["lekat"], 0
    murah = 1 - p["panik"] / 100
    tarikan = round((1 / murah) ** p["peka"], 6)
    teruk, murah_sehingga, panik = 0, -1, 0
    # Pelanggan tersembunyi: permintaan sebenar hanya diketahui selepas berniaga.
    asas = p["pelanggan"] * (1 - p["sebaran"] + 2 * p["sebaran"] * u())
    asas *= round((HARGA_ASAS / p["harga"]) ** p["peka"], 6)
    jangka = p["pelanggan"] * p["harap"]
    kos_unit = p["bahan"]
    naik_hari = floor(u() * HARI) if u() < p["peluang_bahan_naik"] else HARI
    naik = 1 + p["bahan_naik_min"] + (p["bahan_naik_max"] - p["bahan_naik_min"]) * u()
    ulang, rosak_sehingga = [0.0] * (HARI + JARAK_ULANG + 1), -1
    basah = u() < (1 - p["kering_kering"]) / (2 - p["kering_kering"] - p["basah_basah"])
    hari_jejak = []
    sebab, tamat = "", HARI
    for h in range(HARI):
        if h:
            x = u()
            basah = x < p["basah_basah"] if basah else x >= p["kering_kering"]
        hujan = basah and u() < p["waktu_niaga"]
        if h % 30 == 0:
            tunai -= p["bulanan"]
        if h == naik_hari:
            kos_unit *= naik
        jual, buka = 0, False
        mahu = sedia = kos_masak = hasil = baiki = 0
        if h % 7 < p["hari_minggu"]:
            if h > rosak_sehingga and u() < p["rosak"]:
                rosak_sehingga = h + p["hari_rosak"] - 1
                baiki = p["kos_rosak"]
                tunai -= baiki
            if h > rosak_sehingga:
                buka = True
                m = asas + ulang[h]
                diskaun = h <= murah_sehingga
                if diskaun:
                    m *= tarikan
                if hujan:
                    m *= 1 - p["hujan"] / 100
                mahu = r.bil(m, m)
                sedia = floor(jangka * p["lebih"] + 0.5)
                jual = min(mahu, sedia)
                hasil, kos_masak = jual * (p["harga"] * murah if diskaun else p["harga"]), sedia * kos_unit
                tunai += hasil - kos_masak - p["sehari"]
                q = p["ulang"] / 100
                ulang[h + JARAK_ULANG] += r.bil(jual * q, jual * q * (1 - q))
                teruk = teruk + 1 if not diskaun and mahu < p["ukur_teruk"] * jangka else 0
                if p["panik"] and not diskaun and teruk >= p["hari_teruk"]:
                    murah_sehingga, teruk, panik = h + p["tempoh_murah"], 0, panik + 1
                jangka += p["belajar"] * (mahu - jangka)
        if h % 7 >= p["hari_minggu"] or not buka:
            # Hari tutup: pelanggan yang mahu kembali mencuba esok.
            ulang[h + 1] += ulang[h]
        tunai -= p["belanja"]
        while lekat and (tunai < 0 or tunai < garis):
            tunai += p["tambah"]
            tambah, lekat = tambah + p["tambah"], lekat - 1
        if jejak:
            hari_jejak.append((round(tunai, 2), 2 if hujan and buka else 1 if basah else 0, jual, 1 if buka else 0,
                               mahu, sedia, round(kos_masak, 2), round(hasil, 2), baiki))
        if tunai < 0 or tunai < garis:
            sebab, tamat = ("habis" if tunai < 0 else "garis"), h + 1
            break
    return {"baki": round(tunai - tambah, 2), "tamat": tamat, "sebab": sebab, "tambah": tambah, "panik": panik, "jejak": hari_jejak}


def _pct(s, q):
    return s[min(len(s) - 1, floor(q * len(s)))]


def jalankan(p, ujian=UJIAN, benih=1):
    """Banyak cerita dengan benih berturutan. Pulang julat baki dan bilangan setiap pengakhiran; tiada satu 'peluang berjaya'."""
    if ujian < 1:
        raise ValueError("ujian mesti sekurang-kurangnya 1")
    hasil = [satu(p, benih + i) for i in range(ujian)]
    s = sorted(x["baki"] for x in hasil)
    return {"ujian": ujian, "teruk": _pct(s, .1), "tengah": _pct(s, .5), "baik": _pct(s, .9), "purata": round(sum(s) / ujian, 2),
            "habis": sum(x["sebab"] == "habis" for x in hasil), "garis": sum(x["sebab"] == "garis" for x in hasil),
            "lebih_modal": sum(x["baki"] >= p["modal"] for x in hasil)}


def paling_menentukan(p, tempat="tetap", ujian=1000, benih=1):
    """Ubah setiap perkara yang tidak pasti dari rendah ke tinggi dan bandingkan baki tengah. Benih sama, jadi beza datang daripada perkara itu sahaja.
    Dikira tanpa garis berhenti, duit tambahan dan had duit, kerana ketiga-tiganya memampatkan beza dan boleh menukar susunan."""
    bebas = dict(p, berhenti=0, lekat=0, modal=1e6)

    def ikut(s, k):
        return s.get(k + "_acara", s[k]) if tempat == "acara" else s[k]
    out = []
    for k, s in SUIS.items():
        if not s["uji"]:
            continue
        lo, hi = (tuple(floor(p[k] * u + 0.5) for u in s["uji"]) if s.get("nisbah") else ikut(s, "uji"))
        a, b = (jalankan(dict(bebas, **{k: v}), ujian, benih)["tengah"] for v in (lo, hi))
        out.append({"kunci": k, "label": ikut(s, "label"), "julat": (lo, hi), "rendah": a, "tinggi": b, "beza": round(abs(b - a), 2), "ujian": ikut(s, "ujian")})
    return sorted(out, key=lambda x: -x["beza"])


def kos_perasaan(p, ujian=2000, benih=1):
    """Berapa purata baki berubah jika satu perasaan ditenangkan dan yang lain kekal. Positif bermakna perasaan itu merugikan dalam contoh ini.
    Purata dipakai dan bukan nilai tengah kerana banyak cerita tidak pernah sampai ke saat panik."""
    asal = jalankan(p, ujian, benih)["purata"]
    out = []
    for k, s in SUIS.items():
        if "tenang" in s:
            t = asal if p[k] == s["tenang"] else jalankan(dict(p, **{k: s["tenang"]}), ujian, benih)["purata"]
            out.append({"kunci": k, "label": s["label"], "kos": round(t - asal, 2)})
    return out


def cermin(tekaan, sebenar):
    """Cermin ramalan: banding tekaan jualan mingguan pengguna dengan jualan sebenar. `nisbah` 1.3 bermakna dia biasa meneka 30% lebih tinggi,
    dan boleh dipakai sebagai anggaran `harap` (cermin mengukur tekaan mingguan, bukan jangkaan sebelum mula). Kurang daripada dua minggu tiada nisbah; kurang daripada empat minggu ialah petunjuk awal sahaja."""
    if len(tekaan) != len(sebenar):
        raise ValueError("bilangan minggu tidak sama")
    for x in list(tekaan) + list(sebenar):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or not 0 < x <= 1e7:
            raise ValueError("jualan mesti lebih daripada 0")
    n = len(tekaan)
    return {"minggu": n, "beza": [round((t / s - 1) * 100) for t, s in zip(tekaan, sebenar)],
            "nisbah": round(sum(tekaan) / sum(sebenar), 2) if n >= 2 else None, "cukup": n >= 4}


def pelanggan_perlu(p, ujian=400, benih=1, had=1000):
    """Pelanggan baharu sehari yang paling sedikit supaya baki tengah sekurang-kurangnya sama dengan modal selepas 90 hari, atau None jika melebihi `had`.
    Dikira tanpa garis berhenti, duit tambahan dan had duit, supaya ia menjawab "berapa ramai" dan bukan "bila berhenti"."""
    bebas = dict(p, berhenti=0, lekat=0, modal=1e6)

    def cukup(n):
        return jalankan(dict(bebas, pelanggan=n), ujian, benih)["tengah"] >= bebas["modal"]
    if not cukup(had):
        return None
    lo, hi = 0, had
    while hi - lo > 1:
        n = (lo + hi) // 2
        lo, hi = (lo, n) if cukup(n) else (n, hi)
    return hi
