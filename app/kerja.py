"""Langkah kerja agent dan maklumat sampingan yang disorok di belakang satu baris dalam ruangan (Faz setuju 2026-12-24).
Hanya langkah yang kod benar-benar jalankan direkod. Setiap butir ialah kamus kecil yang disusun skrin dalam dua bahasa:
`k` (langkah, tiada, kawasan, lama atau catatan), `t` (ayat tetap dengan {0}) dan `a` (nilai). Tiada panggilan model dan tiada kos.
Yang TIDAK disorok (peraturan 2 dan 4): jawapan, sumber, tarikh, status, penafian, amaran, data yang pengguna tanya tetapi tiada (`tiada_ditanya`),
dan ayat lokasi bila pengguna sendiri menyebut tempat dalam ruangan itu atau bila angka negeri dipakai (`lokasi_nampak`)."""
import re
from . import data_agent, evidence, pilih_lokasi, style
from .kb import INDUSTRY_NAMES

MAKS_TIADA = 10
MAKS_LAMA = 5
_PERKATAAN = re.compile(r"[a-z]{3,}")
# Perkataan yang tidak menunjukkan perkara khusus yang ditanya. AM dikira hanya bila tiada angka dalam jawapan menyentuhnya (contoh: modal ditanya tetapi modal tiada data).
ABAI = frozenset("""berapa dan atau yang untuk dalam pada dari daripada dengan nak mahu hendak saya anda kita kami ini itu ada tak tidak apa mana macam boleh buka mula perlu biasa biasanya
 purata tipikal kecil besar baru baharu sebulan bulanan sehari harian setahun tahun bulan minggu malaysia how much what the for and cost does need open start small""".split())
AM = frozenset("""kos harga modal permulaan untung jual jualan kedai gerai kiosk truck trak food makan makanan minum minuman pasar malam mall bisnes perniagaan peniaga penjaja pengusaha premis dapur
 rumah tapak bahan rasmi status price capital shop stall business""".split())
SAMA = {"upah": "gaji", "salary": "gaji", "wage": "gaji", "wages": "gaji", "pekerja": "gaji", "staf": "gaji", "staff": "gaji", "rent": "sewa", "rental": "sewa", "sewaan": "sewa", "electricity": "elektrik",
        "water": "air", "licence": "lesen", "license": "lesen", "permit": "lesen", "equipment": "peralatan", "packaging": "pembungkusan", "delivery": "penghantaran", "commission": "komisen", "chicken": "ayam"}

# Ayat tetap; setiap satu ada terjemahan dalam web/src/en.json (disemak test_bahasa.py).
FAHAM, BANDING, KAWASAN = "Faham soalan: {0}", "Bandingkan {0} dengan {1}", "Semak kawasan: {0}"
RINGKASAN, BUTIRAN = "Guna ringkasan ruangan lalu", "Guna butiran dan memori yang anda simpan"
CARI, KIRA, TULIS = "Cari data: {0} angka ditemui", "Kira dengan angka yang anda beri", "Tulis jawapan daripada data itu"
SEMAK, BUANG = "Semak setiap angka ada sumber dan status", "Buang {0} bahagian yang tidak lulus semakan"
FAHAM_KERJA, SAMBUNG, SIAPKAN = "Faham permintaan", "Baca {0} mesej terakhir dalam ruangan ini", "Siapkan cadangan"
KIRA_ALAT, TULIS_JAWAPAN = "Kira modal, kos atau untung", "Tulis jawapan"
SEMAK_ASAL, GANTI = "Semak asal setiap angka wang dan peratus", "Kosongkan {0} angka yang tiada asal"
LAGI = "dan {0} lagi"
UMUM = "Jawapan ini umum untuk seluruh Malaysia. Sebut daerah atau negeri dalam soalan untuk jawapan mengikut kawasan."
TIADA_KAWASAN = "Data dalam jawapan ini untuk seluruh Malaysia; data khusus {0}: tiada data."
AYAT = (KIRA_ALAT, TULIS_JAWAPAN, FAHAM_KERJA, SAMBUNG, SIAPKAN, SEMAK_ASAL, GANTI, FAHAM, BANDING, KAWASAN, RINGKASAN, BUTIRAN, CARI, KIRA, TULIS, SEMAK, BUANG, LAGI, UMUM, TIADA_KAWASAN)


def langkah(t, *a):
    return {"k": "langkah", "t": t, "a": list(a)}


def _kata(teks):
    return {SAMA.get(w, w) for w in _PERKATAAN.findall(str(teks).lower())} - ABAI


def tiada_ditanya(data, dipetik):
    """Jurang data yang pengguna tanya, dipadan dengan perkataan soalan. Ia kekal dalam ruangan. Jika ragu ia dikekalkan: perkataan khusus (sewa, gas, gaji) dikira walaupun angka lain menyentuhnya."""
    umum = _kata(" ".join(data_agent.industry_names(data) + list(pilih_lokasi.negeri_sah()))) - {"gaji", "sewa"}  # nama industri dan negeri ada dalam banyak baris
    dijawab = set().union(*(_kata(f.get("context", "")) for f in dipetik))
    baki = _kata(data["question"]) - umum - (AM & dijawab)
    return [g for g in data["gaps"] if _kata(g) & baki]


def lokasi_nampak(hasil, negeri_dipakai):
    return hasil.sumber in ("question", "room") or hasil.banyak or negeri_dipakai


def catatan(baru, label):
    """Catatan automatik yang disimpan bersama jawapan ini. `v` ialah kata pengguna sendiri dan tidak diterjemah."""
    return [{"k": "catatan", "label": label.get(k, "Kawasan terakhir"), "v": t} for k, t in baru.items()]


def bina(route, hasil_lokasi, negeri_dipakai, data, dipetik, dibuang, kira=False, ringkasan=False, butiran=False, teks="", sorok_jurang=True, sorok_lokasi=True):
    """Butir kerja bagi satu jawapan utama. Jurang yang tidak tertulis dalam `teks` akhir sentiasa masuk panel, supaya tiada yang hilang. `data["figures"]` tanpa angka kiraan; `dipetik` ialah angka yang benar-benar dipaparkan."""
    nama = [INDUSTRY_NAMES[i] for i in route.compare if i in INDUSTRY_NAMES]
    ind = data_agent.industry_names(data)
    out = [langkah(BANDING, *nama)] if len(nama) == 2 else [langkah(FAHAM, ind[0])] if len(ind) == 1 else []
    if hasil_lokasi.banyak or not hasil_lokasi.negeri:
        out.append(langkah(KAWASAN, "seluruh Malaysia"))
    else:
        out.append(langkah(KAWASAN, pilih_lokasi.nama_tempat(hasil_lokasi)))
    out += [langkah(RINGKASAN)] if ringkasan else []
    out += [langkah(BUTIRAN)] if butiran else []
    kb = [f for f in data["figures"] if not f.get("calc")]
    out += [langkah(CARI, len(kb))] if kb else []
    out += [langkah(KIRA)] if kira else []
    out += [langkah(TULIS), langkah(SEMAK)]
    out += [langkah(BUANG, dibuang)] if dibuang else []
    if sorok_jurang:
        jurang = [j for j in (style.strip_dashes(g) for g in data["gaps"]) if not re.search(r"(?:untuk: |; )%s(?:; | dan \d+ lagi\.|\.)" % re.escape(j), teks)]
        out += [{"k": "tiada", "t": "{0}", "a": [g]} for g in jurang[:MAKS_TIADA]]
        out += [{"k": "tiada", "t": LAGI, "a": [len(jurang) - MAKS_TIADA]}] if len(jurang) > MAKS_TIADA else []
    if sorok_lokasi:
        if hasil_lokasi.negeri:
            out.append({"k": "kawasan", "t": TIADA_KAWASAN, "a": [pilih_lokasi.nama_tempat(hasil_lokasi)]})
        else:
            out.append({"k": "kawasan", "t": UMUM, "a": []})
    lama = [f for f in kb if f["status"] == "stale" and f.get("item") and f not in dipetik]
    out += [{"k": "lama", "item": style.strip_dashes(f["item"]), "f": evidence.public_figure(f)} for f in lama[:MAKS_LAMA]]
    return out


def bina_cipta(data, mesej, dibuang, diganti, ringkasan=False, butiran=False):
    """Langkah bagi satu jawapan cara Kerja (`app/cipta.py`)."""
    kb = (data or {}).get("figures", [])
    out = [langkah(FAHAM_KERJA)]
    out += [langkah(SAMBUNG, mesej)] if mesej else []
    out += [langkah(RINGKASAN)] if ringkasan else []
    out += [langkah(BUTIRAN)] if butiran else []
    out += [langkah(CARI, len(kb))] if kb else []
    out += [langkah(SIAPKAN), langkah(SEMAK_ASAL)]
    out += [langkah(BUANG, dibuang)] if dibuang else []
    out += [langkah(GANTI, diganti)] if diganti else []
    return out


def bilangan_tiada(kerja):
    """Bilangan jurang yang disorok (butir "dan n lagi" dikira penuh)."""
    return sum(b["a"][0] if b["t"] == LAGI else 1 for b in kerja if b["k"] == "tiada")
