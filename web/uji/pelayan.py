"""Pelayan untuk ujian skrin sahaja (dipanggil oleh skrin.py): pangkalan sementara, kunci rawak dan jawapan contoh. Jangan guna untuk pengguna sebenar.
Guna: python3 web/uji/pelayan.py <folder sementara> <port> <mod>. Mod: `contoh` (jawapan tetap), `saluran` (saluran soalan sebenar dengan model palsu) atau `tiada` (tanpa model)."""
import os, sys, time
from http.server import ThreadingHTTPServer

AKAR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, AKAR)
os.chdir(AKAR)
from app import api, auth, carian, channel, cipta, claude, cost, ingatan, kerja, kuasa, latih, messages, server, sulit, totp, uji_dalaman
from app.db import DB
from app.kb import load
from app.metrics import Store
from app.tests.fakes import FakeHaiku, good_reply

HARGA = cost.Pricing({"haiku": ("1", "1"), "sonnet": ("1", "1")})


ANGKA = [{"value": "RM13.50 hingga RM18.20", "source": "Contoh sumber ujian", "source_url": "https://contoh.my/data", "data_year_month": "2026-12", "status": "sourced", "status_label": "Bersumber"}]
LAMA = {"value": "RM500 sebulan", "source": "Contoh sumber lama", "source_url": None, "data_year_month": "2019", "status": "stale", "status_label": "Lapuk"}
KERJA = [kerja.langkah(kerja.FAHAM, "F&B (Makanan & Minuman)"), kerja.langkah(kerja.KAWASAN, "Selangor"), kerja.langkah(kerja.CARI, 12), kerja.langkah(kerja.TULIS), kerja.langkah(kerja.SEMAK),
         {"k": "tiada", "t": "{0}", "a": ["Gaji pembantu dapur"]}, {"k": "tiada", "t": "{0}", "a": ["Kos gas memasak"]},
         {"k": "kawasan", "t": kerja.TIADA_KAWASAN, "a": ["Selangor"]}, {"k": "lama", "item": "Sewa tapak contoh", "f": LAMA}]


def _petik(ayat, url, tajuk, petikan):
    return {"type": "text", "text": ayat, "citations": [{"type": "web_search_result_location", "url": url, "title": tajuk, "cited_text": petikan}]}


CUACA = {"content": [{"type": "web_search_tool_result", "content": [{"url": "https://contoh.gov.my/ramalan", "page_age": time.strftime("%Y-%m-%d")}]},
                     _petik("Contoh ujian: petang dijangka hujan, 24 hingga 32 darjah.", "https://contoh.gov.my/ramalan", "Contoh ramalan cuaca Kajang", "Kajang 24 C 32 C hujan petang"),
                     _petik(" Contoh ujian: gerai luar kurang pelanggan ketika hujan.", "https://contoh.my/berita/" + "panjang-" * 8, "Contoh berita peniaga gerai dan cuaca dengan tajuk yang panjang", "gerai hujan")]}


def jawab_contoh(db, uid, rid, q, now):
    """Jawapan tetap. Kata dalam soalan memilih keadaan: `sibuk`, `timbang` (tanya balik) dan `tolak`."""
    time.sleep(1)  # supaya status "Sedang mencari data" sempat kelihatan
    if "sibuk" in q:
        return {"ok": False, "status": 503, "code": "busy", "message": "RoumLab sedang sibuk, cuba lagi nanti."}
    if "timbang" in q:
        return {"ok": True, "text": "Anda mahu jual dengan cara yang mana?"}
    if "tolak" in q:
        return {"ok": False, "status": 200, "message": "Saya tidak boleh bantu soalan itu."}
    if "caption" in q:  # cara Kerja: teks mentah melalui pagar sebenar, tanpa model
        r = cipta.siapkan("Kek lembut untuk minum petang.\nBeli dua, jimat {c: RM2}. Harga asal RM20.\nBayaran iklan bagi seorang pelanggan {k: RM100 / 20}, dan 80% orang suka.", q)
        langkah = kerja.bina_cipta(None, 2, r["dropped"], r["replaced"]) + r["notes"]
        messages.save_message(db, uid, rid, "user", q, now)
        messages.save_message(db, uid, rid, "assistant", r["text"], now, model="haiku", work=langkah, input_tokens=2000, output_tokens=600)
        return {"ok": True, "text": r["text"]}
    if "cuaca" in q:  # carian internet: respons contoh melalui pagar sebenar, tanpa rangkaian
        r = carian.siapkan(CUACA, q, now)
        messages.save_message(db, uid, rid, "user", q, now)
        messages.save_message(db, uid, rid, "assistant", r["text"], now, model="haiku", work=[kerja.langkah(carian.CARI, 1), kerja.langkah(carian.SEMAK)] + r["sources"], input_tokens=2000, output_tokens=600)
        return {"ok": True, "text": r["text"]}
    teks = "Contoh jawapan ujian, bukan jawapan agent sebenar."
    messages.save_message(db, uid, rid, "user", q, now)
    messages.save_message(db, uid, rid, "assistant", teks, now, model="haiku", figures=ANGKA, work=KERJA, suggested_questions=["Kira modal nasi lemak"],
                          input_tokens=20000, output_tokens=6000)  # tiga jawapan memenuhkan satu ruangan
    return {"ok": True, "text": teks}


def jawab_kuasa(db, uid, rid, q, now, gambar=None, ganti=None, lengah=3):
    """Kuasa Penuh: gelung sebenar (`app/kuasa.py`) dengan respons model palsu, tanpa rangkaian."""
    guna = {"input_tokens": 9000, "output_tokens": 1500}
    sembang = [{"stop_reason": "end_turn", "usage": guna, "content": [{"type": "text", "text": "Boleh. Ramai orang beli nasi lemak hampir setiap hari, jadi permintaannya memang ada. Yang menentukan untung ialah berapa bungkus habis sehari.\n\nAwak sudah mula jual, atau baru nak cuba?\nGUNA: tiada"}]}]
    foto = [{"stop_reason": "tool_use", "usage": guna, "content": [{"type": "tool_use", "id": "g", "name": "catat_gambar", "input": {"huraian": "Lakaran poster burger dengan pensel. Tajuk di atas, harga kecil di bawah.", "butir": [{"perkara": "Burger daging", "tulisan": "RM8.50"}]}}]},
            {"stop_reason": "end_turn", "usage": guna, "content": [{"type": "text", "text": "Susunan awak sudah betul: burger di tengah dan mata terus ke situ. Kekalkan.\n\nYang perlu dibaiki dahulu:\n- Harga RM8.50 terlalu kecil. Besarkan supaya boleh dibaca dari jauh.\n- Tajuk terlalu dekat dengan tepi atas. Beri ruang.\n\nNak saya tulis semula ayat posternya?\nGUNA: tiada"}]}]
    ubah = [{"stop_reason": "end_turn", "usage": guna, "content": [{"type": "text", "text": "Baik, kita tukar kepada mi goreng. Permintaannya paling kuat waktu malam.\n\nAwak nak jual di gerai atau dari rumah?\nGUNA: tiada"}]}]
    jual = [{"stop_reason": "tool_use", "usage": guna, "content": [{"type": "tool_use", "id": "j", "name": "catat_jualan", "input": {"barang": "nasi lemak", "terjual": 12, "belanja_rm": 30, "rancangan_sehari": 20}}]},
            {"stop_reason": "end_turn", "usage": guna, "content": [{"type": "text", "text": "Baru 60% daripada rancangan awak. Cuba dua hari lagi sebelum ubah harga.\nGUNA: tiada"}]}]
    balas = jual if "Catat" in q else foto if gambar else ubah if "mi goreng" in q else sembang if "Boleh untung" in q else [{"stop_reason": "tool_use", "usage": guna, "content": [{"type": "tool_use", "id": "a", "name": "cari_data", "input": {"kata": "nasi lemak", "jenis": "harga jual"}},
              {"type": "tool_use", "id": "b", "name": "kira", "input": {"andaian": [{"nama": "kos_sebungkus", "label": "Kos sebungkus", "nilai": 2, "unit": "RM"}], "langkah": [{"nama": "untung", "kira": "(3.68 - kos_sebungkus) * 1000", "unit": "RM"}]}}]},
             {"stop_reason": "end_turn", "usage": guna, "content": [{"type": "web_search_tool_result", "content": [{"url": "https://contoh.gov.my/harga", "page_age": time.strftime("%Y-%m-%d")}]},
              _petik("Saya anggap kos sebungkus RM2. Untung awak nipis jika harga santan naik.", "https://contoh.gov.my/harga", "Contoh laman harga", "harga santan"),
              {"type": "text", "text": "\n\nPurata harga jual sekitar RM3.68 sepinggan, jadi awak masih ada ruang sedikit. Kalau semua 1,000 bungkus habis, untung kasar RM1680.\n\nBerapa bungkus biasanya tidak habis?\nGUNA: d1, d2"}]}]

    def minta(nama, badan, timeout):
        time.sleep(lengah)
        return balas.pop(0) if len(balas) > 1 else balas[0]  # titik semak (`app/kunci.py`) boleh meminta sekali lagi
    return channel.answer(db, uid, rid, q, now, load(as_of="2026-12-01"), None, claude.HARGA, minta_kuasa=minta, gambar=gambar, ganti=ganti)


def main(folder, port, mod):
    os.environ["MESSAGES_KEY"], os.environ["TOTP_KEY"] = sulit.generate_key(), totp.generate_key()
    auth.REGISTRATIONS_PER_IP_PER_DAY = auth.LINK_REQUESTS_PER_EMAIL = auth.LOGIN_ATTEMPTS_PER_EMAIL = auth.TOTP_ATTEMPTS_PER_USER = 50
    jawab = ringkas = None
    if mod == "contoh":
        jawab = lambda db, uid, rid, q, now, **k: (jawab_kuasa if kuasa.model(db, uid) else jawab_contoh)(db, uid, rid, q, now, **k)
    elif mod == "saluran":
        rekod = load(as_of="2026-12-01")
        jawab = lambda db, uid, rid, q, now: jawab_kuasa(db, uid, rid, q, now, lengah=.3) if kuasa.model(db, uid) else channel.answer(db, uid, rid, q, now, rekod, FakeHaiku([good_reply()] * 3), HARGA)
        ringkas = lambda db, uid, rid, now: ingatan.tutup_ruangan(db, uid, rid, now, FakeHaiku(["Pengguna bertanya tentang modal kedai makan di Johor."]), HARGA)
    utama = DB(os.path.join(folder, "a.db"))
    uji = uji_dalaman.Bilik(DB(os.path.join(folder, "uji.db")), utama, load(as_of="2026-12-01"), jawab=jawab if mod == "saluran" else None)
    a = api.App(utama, auth.Outbox(os.path.join(folder, "emel.txt")), jawab=jawab, ringkas=ringkas, uji=uji)
    a.kuasa_emel = "kuasa@contoh.my"
    if mod == "saluran":  # penyemak palsu bagi ujian automatik: satu daripada empat jawapan gagal, dan pengajaran membaikinya
        kira = [0]

        def hakim(sistem, teks):
            if sistem == latih.CIKGU:
                return "Contoh pengajaran ujian: sebut barang dan tempat yang dia beritahu sebelum memberi nasihat.", 100, 20
            kira[0] += 1
            gagal = kira[0] <= 20 and kira[0] % 4 == 0 or kira[0] > 20 and kira[0] <= 30 and kira[0] % 2 == 1
            return ('{"lulus": false, "punca": "umum", "sebab": "Contoh ujian: nasihat terlalu umum."}' if gagal else '{"lulus": true, "punca": "", "sebab": ""}'), 100, 20
        a.latih.hakim = hakim
    ThreadingHTTPServer(("127.0.0.1", port), server.make_handler(Store(":memory:"), "token-ujian-skrin-sahaja", server.build_pages(), None, a, False, server.muat_web("web/dist"), folder=folder)).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
