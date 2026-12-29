"""Sandaran bilik kerja: satu fail yang mengandungi pangkalan akaun dan pangkalan bilik kerja, disulitkan sepenuhnya dengan `MESSAGES_KEY`.
Railway Hobby tiada sandaran sendiri. Fail tidak boleh dibuka tanpa `MESSAGES_KEY`, dan kod 2FA di dalamnya tidak boleh dipakai tanpa `TOTP_KEY`."""
import contextlib, datetime as dt, io, json, os, re, sqlite3, time, zipfile
from . import sulit, tetapan
from .db import SCHEMA, iso

TANDA = b"ROUMLAB1\n"
MAKS = 40 * 1024 * 1024  # ANDAIAN: jauh melebihi keperluan ujian; menjaga ingatan pelayan
WAJIB = {"akaun.db": {"users", "rooms", "messages", "consents"}, "bilik.db": {"ujian", "misi", "rooms"}}
SEBELUM, SIMPAN, SIMPAN_HARI = re.compile(r"sebelum-pulih-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?\.roumlab"), 5, 30  # salinan keadaan sebelum setiap pemulihan (30 hari sama dengan notis privasi)


class SandaranError(ValueError):
    pass


def _bungkus(akaun, uji, now):
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("maklumat.json", json.dumps({"dibuat": iso(now)}))
        f.writestr("akaun.db", akaun.conn.serialize())
        f.writestr("bilik.db", uji.conn.serialize())
    return TANDA + sulit._fernet().encrypt(z.getvalue())


def buat(akaun, uji, now):
    with uji.lock, akaun.lock:  # susunan kunci sama dengan misi; kedua-dua pangkalan pada saat yang sama
        data = _bungkus(akaun, uji, now)
    if len(data) > MAKS:  # lebih baik gagal sekarang daripada memberi fail yang tidak boleh dipulihkan
        raise SandaranError("Data sudah melebihi had sandaran. Naikkan had sebelum bergantung padanya.")
    return data


def salinan(folder):
    """Nama salinan sebelum pulih, terbaharu dahulu. Yang melebihi bilangan atau tempoh simpan dibuang."""
    nama = sorted((n for n in os.listdir(folder) if SEBELUM.fullmatch(n)), reverse=True)
    kekal = [n for n in nama[:SIMPAN] if time.time() - os.path.getmtime(os.path.join(folder, n)) < SIMPAN_HARI * 86400]
    separuh = [n for n in os.listdir(folder) if n.startswith("sebelum-pulih-") and n.endswith(".tmp")]  # tulisan yang terputus
    for n in (set(nama) - set(kekal)) | set(separuh):
        with contextlib.suppress(FileNotFoundError):  # penjaga berkala dan permintaan boleh membuang fail yang sama
            if n not in separuh or time.time() - os.path.getmtime(os.path.join(folder, n)) > 3600:
                os.remove(os.path.join(folder, n))
    return kekal


def ambil(folder, nama):
    if nama not in salinan(folder):  # senarai sebenar, jadi laluan lain tidak boleh diminta
        raise SandaranError("Salinan itu sudah tiada.")
    with open(os.path.join(folder, nama), "rb") as f:
        return f.read()


def _simpan_sebelum(folder, data, now):
    asas, n = "sebelum-pulih-" + (now + dt.timedelta(hours=8)).strftime("%Y%m%d-%H%M%S"), 0
    while os.path.exists(os.path.join(folder, asas + ("-%d" % n if n else "") + ".roumlab")):
        n += 1
    p = os.path.join(folder, asas + ("-%d" % n if n else "") + ".roumlab")
    with open(p + ".tmp", "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(p + ".tmp", p)
    salinan(folder)


def _buka(data):
    """{nama: sambungan sqlite dalam ingatan} dan tarikh. Semua semakan dibuat di sini, sebelum pangkalan sebenar disentuh."""
    from cryptography.fernet import InvalidToken
    if len(data) > MAKS:
        raise SandaranError("Fail sandaran terlalu besar.")
    if not data.startswith(TANDA):
        raise SandaranError("Ini bukan fail sandaran RoumLab.")
    try:
        isi = sulit._fernet().decrypt(data[len(TANDA):])
    except InvalidToken:
        raise SandaranError("Fail tidak boleh dibuka. Ia rosak, atau dibuat dengan MESSAGES_KEY yang lain.")
    out = {}
    try:
        with zipfile.ZipFile(io.BytesIO(isi)) as f:
            dibuat = json.loads(f.read("maklumat.json"))["dibuat"]
            for nama, wajib in WAJIB.items():
                if f.getinfo(nama).file_size > MAKS * 4:
                    raise SandaranError("Fail sandaran terlalu besar.")
                c = out[nama] = sqlite3.connect(":memory:", check_same_thread=False)
                c.deserialize(f.read(nama))
                if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or not wajib <= {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}:
                    raise SandaranError("Isi sandaran tidak lengkap.")
    except (KeyError, ValueError, zipfile.BadZipFile, sqlite3.Error) as e:
        for c in out.values():
            c.close()
        raise e if isinstance(e, SandaranError) else SandaranError("Isi sandaran tidak lengkap.")
    return out, dibuat


def pulih(data, akaun, uji, folder, now, sedia=lambda: None):
    """Ganti kedua-dua pangkalan dengan isi sandaran. Keadaan sekarang disimpan dahulu dalam `folder`, dan dikembalikan jika apa-apa gagal.
    Semua sesi dan pautan emel dibatalkan. Suis Henti AI yang sedang hidup dan kos Claude yang sudah dicatat tidak hilang."""
    baru, dibuat = _buka(data)
    try:
        with uji.lock, akaun.lock:
            if uji._depth or akaun._depth:
                raise SandaranError("Pangkalan sedang dipakai. Cuba lagi.")
            sekarang = _bungkus(akaun, uji, now)
            if len(sekarang) > MAKS:
                raise SandaranError("Data sekarang melebihi had sandaran, jadi ia tidak boleh disimpan dahulu. Tiada apa-apa diubah.")
            _simpan_sebelum(folder, sekarang, now)
            asal = [(db, db.conn.serialize()) for db in (akaun, uji)]  # untuk undur: bait terus, tanpa had atau semakan yang boleh gagal
            henti, kos = tetapan.get_flag(akaun, tetapan.STOP_AI), [tuple(r) for r in akaun.all("SELECT date, model, input_tokens, output_tokens, cost_micro_usd FROM daily_costs")]
            try:
                _ganti(baru, akaun, uji)
                sedia()
                with akaun.transaction():
                    akaun.execute("DELETE FROM sessions")
                    akaun.execute("DELETE FROM login_tokens")
                    for k in kos:
                        akaun.execute("INSERT INTO daily_costs (date, model, input_tokens, output_tokens, cost_micro_usd) VALUES (?,?,?,?,?) ON CONFLICT(date, model) DO UPDATE SET "
                                      "input_tokens=MAX(input_tokens, excluded.input_tokens), output_tokens=MAX(output_tokens, excluded.output_tokens), cost_micro_usd=MAX(cost_micro_usd, excluded.cost_micro_usd)", k)
                if henti:
                    tetapan.set_flag(akaun, tetapan.STOP_AI, True)
            except Exception:
                try:
                    for db, bait in asal:
                        c = sqlite3.connect(":memory:")
                        c.deserialize(bait)
                        c.backup(db.conn)
                        c.close()
                except Exception:  # contoh cakera penuh
                    raise SandaranError("Pemulihan gagal dan data asal tidak dapat dikembalikan sepenuhnya. Pulihkan salinan sebelum pulih yang terbaharu.")
                raise SandaranError("Pemulihan gagal. Data asal dikembalikan.")
    finally:
        for c in baru.values():
            c.close()
    return dibuat


def _ganti(isi, akaun, uji):
    for nama, db in (("akaun.db", akaun), ("bilik.db", uji)):
        isi[nama].backup(db.conn)
        db.conn.executescript(SCHEMA)  # sandaran versi lama mungkin tiada jadual baharu
        db._migrate()
