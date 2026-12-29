"""Saluran soalan, laluan A dan B (langkah 4 dan 5; dokumen 7 "Aliran kerja"). Menyambung modul sedia ada mengikut susunan dokumen:
Cost Monitor (kuota dan kos) ke Safety ke Orchestrator ke Data Agent (atau Perbandingan Dua Industri, Unjuran Pendapatan atau Soalan Pengiraan) ke jawapan
model ke semakan output ke Validation ke disclaimer ke Bukti Jawapan. Semua kegagalan menjadi jawapan manusiawi melalui Error Handler;
tiada ralat mentah sampai kepada pengguna.
Penolakan (Safety, rejected, out_of_scope, tiada data, "data belum cukup untuk membandingkan", soalan tanya balik) dibuat oleh kod tanpa
model, jadi tiada kos dan tiada mesej ruangan dikira. Semua panggilan model bagi SATU soalan (pengelas Haiku, ekstraksi input unjuran,
jawapan Sonnet atau Haiku, semakan dakwaan laporan penuh) dikumpul dan dicatat sekali melalui `gate.settle`: satu soalan ialah satu
mesej kuota walaupun banyak panggilan, termasuk bila outputnya rosak atau tamat masa (token dibawa melalui `exc.usage`).
Soalan pengguna dan teks yang dipaparkan (jawapan, soalan tanya balik atau penolakan selepas panggilan model) disimpan disulitkan dalam `messages` oleh `gate.settle`
dalam transaksi yang sama dengan kos dan kuota (dokumen 8 bahagian 3.1); penolakan oleh kod tanpa panggilan model tidak disimpan. Jika penyimpanan gagal
(contoh `MESSAGES_KEY` tiada), pengguna mendapat mesej ralat manusiawi dan kos serta kuota tetap dicatat tanpa mesej.
Satu lokasi bagi setiap soalan (`pilih_lokasi`, dokumen 2 bahagian 4.4, disambung 2026-12-22): tempat dalam soalan, lokasi ruangan, kemudian profil bisnes.
Tiada lokasi bermakna jawapan umum Malaysia, dan agent bertanya negeri sekali dalam sembang pada mesej pertama ruangan (Faz 2026-12-22; `pilih_lokasi.perlu_tanya`). Hanya aliran (F&B dan Fesyen) ada baris negeri dalam KB; Fesyen menggabungkan beberapa negeri dalam satu baris, jadi jawapan
menyatakan apa yang data benar-benar pakai (`pilih_lokasi.teks_jawapan`): data daerah dan negeri tanpa baris dinyatakan tiada data, tiada tekaan senyap.
Lokasi yang dipakai disimpan pada mesej jawapan, dan tempat yang pengguna sebut menjadi lokasi ruangan untuk soalan susulan (dalam transaksi `gate.settle`).
Soalan Pengiraan (`kira.py`, isyarat `calc_topic`): satu panggilan Haiku mengekstrak nombor, KOD mengesahkan dan mengira. Laluan A disusun sepenuhnya
oleh kod (`render_chat`): tiada panggilan jawapan model dan tiada pengambilan data KB. Laluan B memberi hasil kira kepada prompt B sebagai bahan.
Soalan penjelasan soalan pengiraan dihadkan `limits.MAX_CLARIFY_PER_ROOM` setiap ruangan (`_kira_ask`); selepas itu jawapan hanya menerangkan apa
yang perlu dimasukkan. Semua kegagalan dan soalan penjelasan menyelesaikan kuota sekali sahaja.
Pilihan model laluan B: `gate.precheck(model="sonnet", report=...)` menggunakan `cost.decide`. Jika keputusan ialah Haiku (kos menurunkannya)
atau fungsi `sonnet` tidak diberi, jawapan dijana oleh Haiku dengan prompt B dan `model_used` ialah "haiku"; jika kos menolak, BudgetBlocked
(503). Turun ke Haiku dipilih (bukan menolak) kerana ia lebih murah, sama dengan peraturan had Sonnet harian (dokumen 8 bahagian 1), dan semua
pintu bukti serta Validation sama; menolak hanya bila kill switch kos menolak. Unjuran dan Perbandingan Dua Industri ialah isyarat pada
Route, bukan laluan baharu. Angka pengiraan bukan rekod KB, jadi tidak dikira dalam `record_usage`.
Memory Agent disambung 2026-12-22 (`app/ingatan.py`): ringkasan ruangan lain dipakai hanya bila pengguna sendiri menyebut perkara lama; tawaran pada mesej pertama dibuang (memori setiap ruangan, Faz 2026-12-27).
Catatan agent, soalan pendek dan Titik mula saya disambung 2026-12-24 (`app/catatan.py`, `app/profil.py`): model menerima ringkasan butiran sebagai data tanpa nama bisnes dan nombor SSM.
Cara Kerja disambung 2026-12-24 (`app/cipta.py`, laluan C): permintaan yang mahu sesuatu dibuat dijawab Claude dengan bebas, tanpa "tiada data". Nasihat keputusan (laluan B) tanpa data KB kekal ditolak.
Perbualan terakhir ruangan dihantar kepada model dalam semua laluan (`messages.terakhir`).
Carian internet disambung 2026-12-26 (`app/carian.py`, suis `web_search` lalai mati): soalan cuaca, berita dan trend, dan soalan bisnes yang tiada dalam data kita.
Belum ada: log soalan tak terjawab dan jawapan simpanan (menggunakan `style.normalize_question`), butang "Terangkan lebih lanjut" dan pengiraan unjuran daripada julat KB; panggilan Claude sebenar (model ialah fungsi yang diberi)."""
from . import ingatan, amaran, carian, catatan, cipta, kerja, analysis_b, answer_a, data_agent, disclaimer, error_handler, evidence, gate, industry_compare, kira, kuasa, latih, messages, niat, orchestrator, pilih_lokasi
from . import gambar as fail_gambar, jualan, projek
from . import limits as L
from . import modal_pengguna, profil, projection, quota, safety, search, style, tetapan, validation

# Disclaimer tetap oleh sistem (sama dengan halaman awam; app/tests/test_rules.py menjaga teks halaman).
DISCLAIMER = disclaimer.DISCLAIMER


def _ask_text(data):
    if data["ask"] == "model":
        return "Anda mahu jual dengan cara yang mana? Pilihan: " + ", ".join(data["ask_options"]) + "."
    return None


def _message(db, user_id, room_id, now, text, figures=(), suggested=(), model_used="haiku", charts=(), disclaimer_text=DISCLAIMER, work=()):
    base = {"ok": True, "text": text, "model_used": model_used, "figures": list(figures), "charts": list(charts), "disclaimer": disclaimer_text,
            "suggested_questions": list(suggested), "can_explain_more": bool(figures), "work": list(work)}
    base.update(gate.remaining(db, user_id, room_id, now))
    return base


def _refuse(code):
    r = error_handler.reply(code)
    r["disclaimer"] = DISCLAIMER
    return r


def _saved(q, text, model="haiku", figures=None, suggested=None, lokasi=None, work=None):
    """Mesej yang disimpan bersama kuota: soalan pengguna dan teks yang benar-benar dipaparkan (jawapan, soalan tanya balik atau penolakan).
    `lokasi` ialah keluaran `_lokasi_simpan` (hanya jawapan utama yang membawa lokasi)."""
    return dict({"question": q, "text": text, "model": model, "figures": figures or None, "suggested_questions": suggested or None, "work": work or None}, **(lokasi or {}))


def _lokasi_soalan(db, user_id, room_id, q):
    """Satu lokasi bagi soalan (dokumen 2 bahagian 4.4): tempat dalam soalan, lokasi ruangan, kemudian profil bisnes.
    Kawasan daripada ruangan lain tidak dibawa (memori setiap ruangan, Faz 2026-12-27). Nilai tersilap dalam ruangan atau profil diabaikan (`tapis_sah`) dan tidak menjatuhkan soalan. Pulang (hasil, lokasi ruangan sebelum soalan ini)."""
    bilik = pilih_lokasi.tapis_sah(messages.get_room_context(db, user_id, room_id)["location"])
    p = profil.get_profile(db, user_id)
    dari_profil = pilih_lokasi.tapis_sah((p["state"], p["district"])) if p else None
    return pilih_lokasi.pilih_lokasi(q, bilik, dari_profil, None), bilik


def _teks_amaran(db, user_id, room_id, q, data, aliran):
    """Tahap amaran (app/amaran.py) selepas jawapan, hanya bagi aliran (F&B dan Fesyen) dengan model dipilih dan modal yang pengguna sebut (Faz 2026-12-22).
    Modal dikenal kod (`modal_pengguna`), disimpan disulitkan dalam ruangan sahaja dan dipakai semula oleh soalan susulan. Tiada modal: tiada amaran.
    Pulang teks (bermula dengan baris kosong) atau rentetan kosong."""
    baru = modal_pengguna.cari(q)
    if baru is not None:
        messages.set_room_capital(db, user_id, room_id, baru)
    if not aliran or not data.get("julat"):
        return ""
    modal = baru if baru is not None else messages.get_room_capital(db, user_id, room_id)
    if modal is None:
        return ""
    statuses = [f["status"] for f in data.get("figures", []) if f.get("status")] + ["tiada data"] * len(data.get("gaps", []))
    hasil = amaran.nilai(statuses, modal, data["julat"], evidence.LABEL_TO_CODE.get(data.get("status_julat")), None, data.get("lesen"))
    t = amaran.teks(hasil)
    return "\n\n" + t if safety.check_output(t).ok else ""


def _lokasi_simpan(hasil, bilik, dipakai):
    """Lokasi yang disimpan bersama jawapan: hanya yang benar-benar dipakai data (kosong dan `none` bagi jawapan umum Malaysia). Tempat yang pengguna sebut
    menjadi lokasi ruangan untuk soalan susulan walaupun data negeri itu tiada, kerana itu niat pengguna."""
    baru = pilih_lokasi.bilik_seterusnya(hasil, bilik)
    return {"location": (hasil.negeri, hasil.daerah) if dipakai else None, "location_source": hasil.sumber if dipakai else "none",
            "room_location": baru if baru != bilik else None}


def _settle(db, user_id, room_id, now, calls, pricing, saved=None):
    """Catat kos panggilan model yang sudah berlaku (jika ada), sekali sahaja, bersama soalan dan jawapan dalam `messages` jika `saved` diberi.
    Penolakan oleh kod tanpa panggilan model tidak dikira dan tidak disimpan (dokumen 8 bahagian 1: hanya jawapan model dikira satu mesej)."""
    if calls:
        try:
            gate.settle(db, user_id, room_id, now, list(calls), pricing, message=saved)
        except gate.Forbidden as exc:
            if getattr(exc, "dicatat", False):  # ruangan dipadam semasa menjawab: kos sudah dicatat, jangan dicatat lagi
                calls.clear()
            raise
        calls.clear()  # dikosongkan hanya selepas berjaya dicatat, supaya kos tidak hilang senyap


def _sentence(message):
    return message[0].upper() + message[1:] + "."


def _kira_ask(db, user_id, room_id, now, calls, pricing, q, topic, ask, perlu):
    """Soalan penjelasan soalan pengiraan, dengan had `limits.MAX_CLARIFY_PER_ROOM` setiap ruangan. Bila had dicapai, jawapan hanya menerangkan apa yang
    perlu dimasukkan (tiada pengiraan, tiada nilai diganti). Kiraan dan kuota mesej dicatat dalam satu transaksi: SATU mesej kuota."""
    with db.transaction():
        boleh_tanya = quota.clarify_count(db, user_id, room_id) < L.MAX_CLARIFY_PER_ROOM
        if boleh_tanya:
            quota.record_clarify(db, user_id, room_id)
        text = ask if boleh_tanya else kira.explain_text(topic, perlu)
        _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text))
    return _message(db, user_id, room_id, now, text)


def _kira_answer(db, user_id, room_id, now, calls, pricing, q, kres, baru):
    """Jawapan laluan A bagi soalan pengiraan: teks dan angka disusun kod; pagar Safety, strip_dashes, disclaimer dan kuota sama dengan jawapan lain."""
    text = kira.render_text(kres)
    out = safety.check_output(text)
    if not out.ok:
        r = _refuse(out.code)
        _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"]))
        return r
    text = style.strip_dashes(out.text)
    langkah = [kerja.langkah(kerja.KIRA)] + kerja.catatan(baru, catatan.LABEL)
    shown = [evidence.public_figure(f) for f in kira.figures(kres) if f["value"] in text]  # bukan rekod KB: tiada evidence.count_usage
    _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text, figures=shown, work=langkah))  # SATU mesej kuota walaupun ada panggilan Haiku untuk ekstraksi
    _catat(db, user_id, room_id, now, baru)
    return _message(db, user_id, room_id, now, text, shown, work=langkah)


def _ingatan_balas(db, user_id, room_id, q, now):
    """Balasan kepada tawaran ringkasan ruangan lalu (Memory Agent, Faz setuju 2026-12-22). Bersetuju: kod menjawab dengan ringkasan, tanpa panggilan model,
    dan ringkasan dipakai oleh soalan seterusnya dalam ruangan. Balasan lain menggugurkan tawaran dan soalan dijawab seperti biasa. Pulang balasan atau None."""
    jenis, rid = ingatan.baca_keadaan(db, user_id, room_id)
    if jenis != "tawar":
        return None
    r = ingatan.ringkasan_id(db, user_id, rid)
    if r is not None and ingatan.setuju(q):
        ingatan.tetapkan_keadaan(db, user_id, room_id, "guna", rid)
        return _message(db, user_id, room_id, now, style.strip_dashes(ingatan.balasan_sambung(r)))
    ingatan.tetapkan_keadaan(db, user_id, room_id, "tolak")
    return None


def _ingatan_konteks(db, user_id, room_id, q):
    """Teks RINGKASAN RUANGAN LALU bagi prompt: hanya bila pengguna sudah bersetuju (keadaan guna) atau menyebut perkara lama sendiri; selain itu "tiada"."""
    jenis, rid = ingatan.baca_keadaan(db, user_id, room_id)
    r = None
    if jenis == "guna":
        r = ingatan.ringkasan_id(db, user_id, rid)
    elif ingatan.diminta(q):
        padan = ingatan.ambil(db, user_id, q)["ringkasan"]
        r = padan[0] if padan else ingatan.terbaru(db, user_id)
    return ingatan.blok_ringkasan(r) if r else "tiada"


def _catat(db, user_id, room_id, now, baru):
    """Simpan catatan yang sudah diberitahu dalam jawapan."""
    for jenis, teks in baru.items():
        catatan.simpan(db, user_id, jenis, teks, room_id, now)


def _kenal(db, user_id, room_id, now, calls, pricing, q, baru):
    """Pengguna hanya memperkenalkan diri ("saya jual kuih"): dicatat dan dibalas kod, bukan ditolak."""
    text = style.strip_dashes(catatan.balasan_catat(baru))
    _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text))
    _catat(db, user_id, room_id, now, baru)
    return _message(db, user_id, room_id, now, text)


def _soalan_pendek_balas(db, user_id, room_id, q, now):
    """Balasan kepada soalan pendek agent (dokumen 2 bahagian 4.9): dicatat dan dijawab kod tanpa model. None jika ia soalan baharu, yang dijawab seperti biasa."""
    k = catatan.keadaan(db, user_id, room_id)
    if not k or not k.startswith(catatan.TANYA):
        return None
    jenis = k[len(catatan.TANYA):]
    catatan.tetapkan(db, user_id, room_id, catatan.SIAP)
    if not catatan.dibenarkan(db, user_id):
        return None
    teks = catatan.tafsir(jenis, q)
    if teks is None:
        return None
    if not teks:
        catatan.tetapkan(db, user_id, room_id, catatan.LANGKAU + jenis)
    baru = {jenis: teks} if teks else {}
    _catat(db, user_id, room_id, now, baru)
    return _message(db, user_id, room_id, now, style.strip_dashes(catatan.balasan_catat(baru)))


def answer(db, user_id, room_id, question, now, *args, **kw):
    """Pintu saluran soalan (lihat `_answer`). Permintaan "ingat, ..." dilaksanakan dahulu; jika jawapan yang dipaparkan tidak membawa pemberitahuannya
    (contoh soalan tanya balik atau penolakan), ia dihantar berasingan dalam medan `notice` supaya tiada catatan yang senyap."""
    ekor = []
    r = _answer(db, user_id, room_id, question, now, *args, ekor=ekor, **kw)
    if ekor and ekor[0] not in (r.get("text") or r.get("message") or ""):
        r["notice"] = ekor[0]
    return r


def _laksana_ingat(db, user_id, room_id, item, now):
    """Simpan permintaan "ingat, ..." dan pulang ayat untuk pengguna (apa yang dicatat, atau sebab tidak dicatat)."""
    jadi, sebab = [], []
    for jenis, teks in item:
        try:
            jadi.append((jenis, catatan.tambah(db, user_id, jenis, teks, room_id, now)))
        except profil.ButiranError as exc:
            if str(exc) not in sebab:
                sebab.append(str(exc))
    return style.strip_dashes(" ".join(x for x in [catatan.ayat_catat(jadi)] + (["Saya tidak dapat catat sebahagiannya."] if jadi and sebab else []) + sebab if x))


def _cipta(db, user_id, room_id, now, calls, pricing, pending, q, haiku, sonnet, records, rows, route, dahulu, lalu, baru, nota_ingat, active_room):
    """Satu jawapan cara Kerja (`cipta`). Ralat model naik kepada `_answer`, yang mencatat kos dan memberi mesej manusiawi."""
    model_name, model_fn = "haiku", haiku
    if cipta.MODEL == "sonnet" and sonnet is not None and gate.precheck(db, user_id, room_id, now, active_room, model="sonnet").model == "sonnet":
        model_name, model_fn = "sonnet", sonnet
    data = None
    if cipta.perlu_data(q):
        data = data_agent.fetch(modal_pengguna.tanpa_modal(niat.jernih(q)), records, rows, industry=route.industry, location="langkau")
        if data["unanswered"] or data["ask"]:
            data = None  # tiada data atau terlalu umum: kerja diteruskan tanpa angka pasaran
    pending["model"] = model_name
    tentang = catatan.teks_prompt(db, user_id, q, room_id)
    perbualan, n = messages.teks_terakhir(cipta.bertanda(dahulu), *L.PERBUALAN_KERJA[1:])
    made = cipta.generate(model_fn, q, data, profile=tentang, past_summary=lalu, perbualan=dahulu, perbualan_teks=perbualan)
    calls.append((model_name,) + tuple(made["usage"]))
    pending["model"] = "haiku"
    out = safety.check_output(made["text"])
    if not out.ok:
        r = _refuse(out.code)
        _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"], model_name))
        return r
    text = out.text
    lokasi, _ = _lokasi_soalan(db, user_id, room_id, q)
    if made["cited"] and lokasi.sumber in ("question", "room") and lokasi.negeri and not lokasi.banyak:  # pengguna sebut tempat, data yang dipakai seluruh Malaysia
        text += "\n\n" + kerja.TIADA_KAWASAN.replace("{0}", pilih_lokasi.nama_tempat(lokasi))
    text += "\n\n" + nota_ingat if nota_ingat else ""
    langkah = (kerja.bina_cipta(data, n, made["dropped"], made["replaced"], ringkasan=lalu != "tiada", butiran=tentang != "tiada")
               + made["notes"] + kerja.catatan(baru, catatan.LABEL))
    _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text, model_name, made["figures"], work=langkah))
    kb = {f["id"] for f in (data or {}).get("figures", [])}
    evidence.count_usage(db, [f for f in made["cited"] if f.get("id") in kb], now)  # angka yang dibawa daripada jawapan lama tidak dikira lagi
    _catat(db, user_id, room_id, now, baru)
    return _message(db, user_id, room_id, now, text, made["figures"], (), model_name, work=langkah)


def _boleh_cari(db, web, pricing, level):
    """Carian internet hanya bila ia disambung, suis admin hidup, harganya diketahui dan bajet bulan ini di bawah 80%."""
    return web is not None and pricing.web is not None and level in ("normal", "amaran") and tetapan.get_flag(db, tetapan.WEB_SEARCH)


def _cari(db, user_id, room_id, now, calls, pricing, q, soalan, web, baru, nota_ingat):
    """Satu jawapan daripada carian internet (`carian`). Dihantar: `soalan` (tanpa permintaan "ingat, ...") dan tempat yang pengguna sebut
    dalam soalan atau ruangan ini. `q` ialah teks penuh yang disimpan."""
    hasil, bilik = _lokasi_soalan(db, user_id, room_id, q)
    tempat = pilih_lokasi.nama_tempat(hasil) if hasil.sumber in ("question", "room") and hasil.negeri and not hasil.banyak else ""
    made = carian.generate(web, soalan, now, tempat, min(carian.baki(db, user_id, now), L.WEB_SEARCHES_PER_QUESTION))
    calls.append(("haiku",) + tuple(made["usage"]))
    tiada = "" if made["text"] else carian.TIADA if made["usage"][2] else error_handler.reply("no_data")["message"]
    out = safety.check_output(made["text"] or tiada)
    if not out.ok:
        r = _refuse(out.code)
        _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"]))
        return r
    text = out.text + ("\n\n" + nota_ingat if nota_ingat else "")
    langkah = (([kerja.langkah(kerja.KAWASAN, tempat)] if tempat else []) + [kerja.langkah(carian.CARI, made["usage"][2]), kerja.langkah(carian.SEMAK)]
               + ([kerja.langkah(kerja.BUANG, made["dropped"])] if made["dropped"] else []) + made["sources"] + kerja.catatan(baru, catatan.LABEL))
    _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text, lokasi=_lokasi_simpan(hasil, bilik, False), work=langkah))
    _catat(db, user_id, room_id, now, baru)
    r = _message(db, user_id, room_id, now, text, work=langkah)
    return dict(r, code="no_data") if tiada else r  # dikira soalan tak terjawab dalam bilik kerja


def _kuasa(db, user_id, room_id, now, calls, pricing, q, minta, nama, rows, baru, nota_ingat, lalu="tiada", gambar=None, ganti=None):
    """Satu jawapan Kuasa Penuh (`app/kuasa.py`): agent memilih alatnya sendiri. Hanya bagi akaun yang menghidupkannya."""
    baris = search.kb_rows() if rows is None else rows
    pid = db.one("SELECT project_id FROM rooms WHERE id=?", (str(room_id),))["project_id"]
    lama = messages.pasangan_akhir(db, user_id, room_id) if ganti else None
    try:
        made = kuasa.jawab(minta, nama, q, messages.terakhir(db, user_id, room_id, kuasa.SEJARAH, langkau=2 if ganti else 0), catatan.teks_prompt(db, user_id, q, room_id), baris, now, pricing, calls,
                           lambda t: kuasa.maju(room_id, t), cara=kuasa.cara(db, room_id), lalu=lalu, gambar=gambar, projek=projek.rujukan(db, user_id, pid) if pid else None,
                           jualan=jualan.senarai(db, user_id, pid, tanpa=lama and lama[1], room_id=None if pid else room_id), ajar=latih.aktif(db), catat=None if jualan.penuh(db, user_id) else catatan.dibenarkan(db, user_id))
    finally:
        kuasa.SEKARANG.pop(str(room_id), None)
    if gambar:  # soalan yang disimpan menyebut bahawa ada gambar; gambar itu sendiri tidak disimpan
        q = q + "\n" + fail_gambar.TANDA
    out = safety.check_output(made["text"])
    if not out.ok:
        r = _refuse(out.code)
        _settle(db, user_id, room_id, now, calls, pricing, dict(_saved(q, r["message"], nama), ganti=ganti))
        return r
    text = out.text + ("\n\n" + nota_ingat if nota_ingat else "")
    langkah = made["work"] + kerja.catatan(baru, catatan.LABEL)
    _settle(db, user_id, room_id, now, calls, pricing, dict(_saved(q, text, nama, made["figures"], work=langkah), ganti=ganti, jualan=made["jualan"]))
    _catat(db, user_id, room_id, now, baru)
    return dict(_message(db, user_id, room_id, now, text, made["figures"], (), nama, work=langkah), disemak=made["disemak"], skill=made.get("skill"))


def _answer(db, user_id, room_id, question, now, records, haiku, pricing, classifier=None, rows=None, active_room=None, sonnet=None, ekor=None, web=None, minta_kuasa=None, gambar=None, ganti=None):
    """Jawab satu soalan pengguna berdaftar dalam satu ruangan. `haiku`, `sonnet`, `classifier` dan `web` (carian internet) ialah fungsi model (palsu dalam ujian).
    Soalan dan jawapan yang dikira satu mesej kuota disimpan disulitkan dalam `messages` melalui `gate.settle`."""
    q = question  # diganti dengan teks yang disahkan Safety; hanya disimpan bila ada panggilan model yang dikira
    calls = []  # (model, token_input, token_output) bagi panggilan model yang sudah berlaku
    pending = {"model": "haiku"}  # model bagi panggilan yang sedang berjalan (untuk mencatat token jika ia gagal)
    try:
        boleh_cari = _boleh_cari(db, web, pricing, gate.precheck(db, user_id, room_id, now, active_room).level)  # 429 atau 503 sebelum apa-apa kerja
        dahulu = messages.terakhir(db, user_id, room_id, L.PERBUALAN_KERJA[0], langkau=2 if ganti else 0)
        cara = cipta.cara_terakhir(dahulu)
        verdict = safety.check_input(question)
        if verdict.code == "pii":  # cara Kerja: nombor telefon atau emel untuk poster ditutup, bukan ditolak; nilainya tidak dihantar dan tidak disimpan
            ditutup = safety.tutup_hubungan(question)
            if ditutup and orchestrator.keyword_route(ditutup, rows, cara)[0] == "C":
                verdict = safety.check_input(ditutup)
        if not verdict.ok:
            return _refuse(verdict.code)
        q = verdict.text
        item, sisa = catatan.ingat(q)
        nota_ingat = _laksana_ingat(db, user_id, room_id, item, now) if item else ""
        if nota_ingat and ekor is not None:
            ekor.append(nota_ingat)
        if item and not sisa and not gambar:  # hanya permintaan mengingat: dijawab kod, tiada panggilan model dan tiada kuota
            return _message(db, user_id, room_id, now, nota_ingat + " Apa yang anda mahu tahu seterusnya?")
        balas = None if gambar or ganti else _ingatan_balas(db, user_id, room_id, sisa if item else q, now)
        if balas is not None:
            return balas
        balas = None if gambar or ganti else _soalan_pendek_balas(db, user_id, room_id, sisa if item else q, now)
        if balas is not None:
            return balas
        baru = catatan.perubahan(db, user_id, catatan.kesan(sisa), room_id)  # apa yang pengguna sebut tentang dirinya; disimpan hanya bersama jawapan yang memberitahunya
        lalu = _ingatan_konteks(db, user_id, room_id, q)
        nama_kuasa = kuasa.model(db, user_id) if minta_kuasa is not None else None
        if nama_kuasa and orchestrator.keyword_route(q, rows, cara)[0] != "rejected":
            pending["model"] = nama_kuasa
            return _kuasa(db, user_id, room_id, now, calls, pricing, q, minta_kuasa, nama_kuasa, rows, baru, nota_ingat, lalu, gambar, ganti)
        baki_cari = carian.baki(db, user_id, now) if boleh_cari else 0
        terus_cari = boleh_cari and carian.perlu(sisa, rows)
        if terus_cari and baki_cari:
            return _cari(db, user_id, room_id, now, calls, pricing, q, sisa, web, baru, nota_ingat)
        route = orchestrator.classify(q, classifier, rows, cara)
        if route.usage:
            calls.append(("haiku",) + tuple(route.usage))
        if route.route in ("rejected", "out_of_scope"):
            if route.route == "out_of_scope" and catatan.hanya_kenal(q, baru):
                return _kenal(db, user_id, room_id, now, calls, pricing, q, baru)
            r = _refuse("web_quota" if terus_cari and route.route == "out_of_scope" else route.route)  # had carian habis: data kita tetap dicuba dahulu
            _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"]))
            return r
        if route.route == "C":
            return _cipta(db, user_id, room_id, now, calls, pricing, pending, q, haiku, sonnet, records, rows, route, dahulu, lalu, baru, nota_ingat, active_room)
        soalan_data = niat.jernih(q)  # "pelaburan" bermaksud modal ditukar untuk carian sahaja
        perbualan, _ = messages.teks_terakhir(dahulu[-L.PERBUALAN_FAKTA[0]:], *L.PERBUALAN_FAKTA[1:])
        model_name, model_fn = "haiku", haiku
        report = route.route == "B" and route.needs_report
        if route.route == "B":
            decision = gate.precheck(db, user_id, room_id, now, active_room, model="sonnet", report=report)  # BudgetBlocked jika ditolak
            if decision.model == "sonnet" and sonnet is not None:
                model_name, model_fn = "sonnet", sonnet

        # Unjuran: Haiku mengekstrak input, KOD mengesahkan dan mengira. Input wajib tiada: satu soalan, tiada pengiraan.
        proj, proj_text, calc_text = None, None, "tiada"
        if route.needs_projection:
            ext = projection.extract_inputs(haiku, q)
            calls.append(("haiku",) + tuple(ext["usage"]))
            if ext["ask"]:
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, ext["ask"]))
                return _message(db, user_id, room_id, now, ext["ask"])
            proj = projection.compute(ext["inputs"])
            if not proj["ok"]:
                ask = projection.next_question(ext["inputs"]) if proj["code"] == "missing" else None
                text = ask or _sentence(proj["message"])
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, text))
                return _message(db, user_id, room_id, now, text)

        # Soalan pengiraan: Haiku mengekstrak input, KOD mengesahkan dan mengira. Input wajib tiada: satu soalan, tiada pengiraan.
        kres, kira_text = None, None
        if route.calc_topic:
            ext = kira.extract_inputs(haiku, q, route.calc_topic)
            calls.append(("haiku",) + tuple(ext["usage"]))
            if ext["ask"]:
                return _kira_ask(db, user_id, room_id, now, calls, pricing, q, route.calc_topic, ext["ask"], ext["perlu"])
            kres = kira.compute(route.calc_topic, ext["inputs"])
            if not kres["ok"]:
                if kres["ask"]:
                    return _kira_ask(db, user_id, room_id, now, calls, pricing, q, route.calc_topic, kres["ask"],
                                     kira.perlu_dimasukkan(route.calc_topic, ext["inputs"], kres["ask"], ext["tambahan"]))
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, kres["message"]))
                return _message(db, user_id, room_id, now, kres["message"])
            if route.route != "B":  # laluan A: jawapan disusun kod sepenuhnya, tiada panggilan model lagi dan tiada data KB
                return _kira_answer(db, user_id, room_id, now, calls, pricing, q, kres, baru)
            kira_text, calc_text = kira.render_text(kres), kira.calculation_text(kres)

        # Lokasi: satu bagi setiap soalan. Tiada lokasi: jawapan umum Malaysia, dan agent bertanya negeri sekali dalam sembang pada mesej pertama ruangan (Faz 2026-12-22).
        hasil_lokasi, bilik = _lokasi_soalan(db, user_id, room_id, q)
        lokasi_data = "langkau" if hasil_lokasi.negeri is None or hasil_lokasi.banyak else hasil_lokasi.negeri

        # Data: Perbandingan Dua Industri, atau Data Agent. Unjuran boleh berdiri sendiri tanpa data KB.
        if route.compare:
            cmp = industry_compare.build(q, route.compare, records, rows)
            if not cmp["enough"]:
                r = industry_compare.thin_reply(cmp)
                r["disclaimer"] = DISCLAIMER
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"]))
                return r
            data = cmp["data"]
        else:
            data = data_agent.fetch(soalan_data if (proj is not None or kres is not None) else modal_pengguna.tanpa_modal(soalan_data), records, rows, industry=route.industry, location=lokasi_data)
            if (proj is not None or kres is not None) and (data["unanswered"] or data["ask"] == "model"):
                data = data_agent.empty_result()
            ask = _ask_text(data)
            if ask:
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, ask))
                return _message(db, user_id, room_id, now, ask)
            if data["unanswered"]:
                if catatan.hanya_kenal(q, baru):
                    return _kenal(db, user_id, room_id, now, calls, pricing, q, baru)
                if baki_cari and not report:  # tiada dalam data kita: cari di internet
                    return _cari(db, user_id, room_id, now, calls, pricing, q, sisa, web, baru, nota_ingat)
                r = _refuse("web_quota" if boleh_cari and not baki_cari else "no_data")
                _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"]))
                return r
        if proj is not None:
            data = dict(data, figures=data["figures"] + projection.figures(proj, start=len(data["figures"]) + 1))
            proj_text, calc_text = projection.render_text(proj), projection.calculation_text(proj)
        if kres is not None:
            data = dict(data, figures=data["figures"] + kira.figures(kres, start=len(data["figures"]) + 1))
        if not report and not route.compare:
            data = dict(data, question=q)  # jurang yang tidak ditanya masuk langkah kerja; laporan penuh dan perbandingan menyenaraikan semuanya
        block_text = proj_text or kira_text  # blok yang dibina kod dan dilindungi daripada pembuangan

        pending["model"] = model_name
        tentang = catatan.teks_prompt(db, user_id, q, room_id)
        if route.route == "B":
            made = analysis_b.generate(model_fn, q, data, report=report, calculation=calc_text,
                                       compare=bool(route.compare), projection_text=block_text, past_summary=lalu, profile=tentang, perbualan=perbualan)
        else:
            made = answer_a.generate(model_fn, q, data, calculation=calc_text, compare=bool(route.compare), projection_text=block_text, past_summary=lalu, profile=tentang,
                                     perbualan=perbualan)
        calls.append((model_name,) + tuple(made["usage"]))
        pending["model"] = "haiku"
        out = safety.check_output(made["text"])
        if not out.ok:
            r = _refuse(out.code)
            _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"], model_name))
            return r

        # Validation Agent: kod pada setiap jawapan; Haiku tambahan hanya untuk laporan penuh.
        checked = validation.check(out.text, made["cited"], validation.reference_texts(data), proj, block_text,
                                   lindung=style.strip_dashes("\n".join(answer_a.near_and_gap_lines(data, made["cited"])[1])).splitlines())
        text = checked.text
        if report and text:
            try:
                cc = validation.claims_check(haiku, text, data_agent.prompt_data(data), calc_text)
                calls.append(("haiku",) + tuple(cc["usage"]))
                text = validation.apply_claims(text, cc["claims"], block_text).text
            except Exception as exc:  # semakan gagal: laporan kekal tetapi ditanda; token yang sudah berlaku tetap dicatat
                usage = getattr(exc, "usage", None)
                if usage:
                    calls.append(("haiku",) + tuple(usage))
                text += "\n\n" + validation.CLAIMS_UNCHECKED_NOTE
        if not text.strip():
            r = _refuse("bad_output")
            _settle(db, user_id, room_id, now, calls, pricing, _saved(q, r["message"], model_name))
            return r
        aliran = data.get("mode") == "flow"  # aliran (F&B dan Fesyen): satu-satunya data KB yang ada baris negeri
        negeri_dipakai = aliran and data.get("location") not in (None, "langkau")
        n_mesej = db.one("SELECT COUNT(*) AS n FROM messages WHERE room_id=?", (str(room_id),))["n"]
        ayat_lokasi = (pilih_lokasi.SOALAN_NEGERI if pilih_lokasi.perlu_tanya(hasil_lokasi, n_mesej)
                       else pilih_lokasi.teks_jawapan(hasil_lokasi, negeri_dipakai, aliran))
        lokasi_nampak = not ayat_lokasi or ayat_lokasi == pilih_lokasi.SOALAN_NEGERI or kerja.lokasi_nampak(hasil_lokasi, negeri_dipakai)
        if ayat_lokasi and lokasi_nampak:
            text += "\n\n" + ayat_lokasi
        if nota_ingat:
            text += "\n\n" + nota_ingat
        tanya = None  # satu soalan satu masa: tidak bersama soalan negeri
        if ayat_lokasi != pilih_lokasi.SOALAN_NEGERI:
            tanya = catatan.soalan(db, user_id, room_id, baru)
            if tanya:
                text += "\n\n" + catatan.SOALAN[tanya]
        text += _teks_amaran(db, user_id, room_id, q, data, aliran)
        text, disclaimer_text = disclaimer.inject(text, report, bool(proj_text and proj_text in text))
        text = style.strip_dashes(text)
        shown = [f for f in made["cited"] if f["value"] in text]
        suggested = [s for s in made["suggested_questions"] if orchestrator.keyword_route(s, rows)[0] == "A"]
        public = [evidence.public_figure(f) for f in shown]
        langkah = kerja.bina(route, hasil_lokasi, negeri_dipakai, data, shown, len(made["dropped"]) + len(checked.removed), kira=bool(block_text), ringkasan=lalu != "tiada",
                             butiran=tentang != "tiada", teks=text, sorok_jurang="question" in data, sorok_lokasi=not lokasi_nampak) + kerja.catatan(baru, catatan.LABEL)
        # Kos, kuota dan mesej dicatat sekali selepas teks akhir diketahui, supaya yang disimpan ialah apa yang pengguna nampak.
        _settle(db, user_id, room_id, now, calls, pricing,
                _saved(q, text, model_name, public, suggested, _lokasi_simpan(hasil_lokasi, bilik, negeri_dipakai), langkah))
        evidence.count_usage(db, [f for f in shown if not f.get("calc")], now)  # angka unjuran bukan rekod KB
        _catat(db, user_id, room_id, now, baru)
        if tanya:
            catatan.tetapkan(db, user_id, room_id, catatan.TANYA + tanya)
        return _message(db, user_id, room_id, now, text, public, suggested, model_name, made.get("charts", []), disclaimer_text, langkah)
    except Exception as exc:  # semua ralat menjadi mesej manusiawi; teks pengecualian tidak dipaparkan
        usage = getattr(exc, "usage", None)  # token model yang sudah berlaku walaupun outputnya rosak
        if usage:
            calls.append((pending["model"],) + tuple(usage))
        r = error_handler.from_exception(exc)
        r["disclaimer"] = DISCLAIMER
        # Cuba simpan soalan dan mesej ralat bersama kuota; jika penyimpanan gagal (contoh kunci mesej tiada), kos dan kuota tetap dicatat tanpa mesej.
        for saved in (_saved(q, r["message"], pending["model"]), None):
            try:
                _settle(db, user_id, room_id, now, calls, pricing, saved)
                break
            except Exception:
                continue
        return r
