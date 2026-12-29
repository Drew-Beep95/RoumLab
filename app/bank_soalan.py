"""Bank soalan ujian automatik (Faz 2026-12-27). Soalan dijana kod daripada gabungan barang, tempat dan cara orang bertanya; ia bukan soalan sebenar pengguna.
Susunannya tetap, jadi pusingan yang sama nombornya sentiasa bertanya soalan yang sama dan markahnya boleh dibanding."""
import hashlib

BARANG = ("nasi lemak", "kek batik", "air balang", "burger", "kuih raya", "sambal botol", "kopi", "roti canai", "tudung bawal", "baju kurung", "jersi", "minyak wangi", "sabun buatan tangan", "lilin wangi", "beg kain", "gelang manik",
          "khidmat dobi", "khidmat cuci kereta", "kelas tuisyen", "kelas masakan", "ubah suai dapur", "kerja cat rumah", "perabot kayu", "kerepek", "biskut", "gunting rambut", "khidmat jahitan", "makanan kucing")
TEMPAT = ("Petaling Jaya", "Shah Alam", "Klang", "Johor Bahru", "Ipoh", "Kota Bharu", "Kuantan", "Seremban", "Melaka", "Kuching", "Kota Kinabalu", "Alor Setar", "kampung saya", "dekat universiti", "pasar malam", "rumah saya")
# {b} barang, {t} tempat. Ayat biasa, ayat pendek, ayat resah, cerita, dan dua bahasa.
AYAT = ("Apa nasihat awak tentang buka bisnes {b} di {t}?", "Berapa modal nak mula {b} secara kecil?", "Kenapa jualan {b} saya makin jatuh?", "Ramai tanya {b} saya tapi tak beli, kenapa ya?", "Siapa pelanggan {b} di {t}?",
        "Harga {b} saya patut naik ke?", "Pesaing {b} dekat {t} ramai, macam mana nak lawan?", "Buat kajian pasaran {b} di {t}", "Nak jual {b} dari rumah atau sewa kedai?", "Modal RM500 cukup tak untuk {b}?",
        "Tulis caption untuk {b}", "Saya pernah cuba {b} masa sekolah dulu, seronok sangat.", "Stok {b} saya lambat habis", "Pelanggan komplen {b} saya, macam mana nak jawab?", "Nak ambil pekerja untuk {b} ke tak perlu?",
        "Is there demand for {b} in {t}?", "How do I price my {b}?", "{b} masih laku ke sekarang?", "Boleh buat promosi {b} hujung bulan tak?", "Saya takut rugi kalau mula {b}", "Lokasi mana sesuai untuk {b}?",
        "Berapa untung sebulan {b} kalau jual 20 sehari?", "Macam mana nak buat orang ingat {b} saya?", "Patut ke saya berhenti kerja untuk {b}?")


def semua():
    """Semua soalan tanpa ulangan, diacak dengan susunan tetap."""
    out = dict.fromkeys(a.format(b=b, t=t)[0].upper() + a.format(b=b, t=t)[1:] for a in AYAT for b in BARANG for t in (TEMPAT if "{t}" in a else TEMPAT[:1]))
    return sorted(out, key=lambda q: hashlib.sha256(q.encode()).digest())


def pilih(n, mula=0):
    """`n` soalan bermula pada kedudukan `mula`; berpusing semula di hujung bank."""
    s = semua()
    return [s[(mula + i) % len(s)] for i in range(n)]
