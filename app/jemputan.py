"""Kod jemputan beta tertutup (keputusan Faz 2026-12-23; dokumen 8 bahagian 3.1 dan 6). Satu kod untuk satu pendaftaran.
Bentuk `XXXX-XXXX`: 8 aksara rawak daripada `secrets`, abjad 32 aksara tanpa 0, O, 1 dan I (sama dengan ID sokongan, `auth.SUPPORT_ID_ALPHABET`).
Kod mentah dipulangkan SEKALI sahaja oleh `generate_batch`; pangkalan hanya menyimpan HMAC-SHA256 kod ternormal (huruf besar, tanpa sengkang dan ruang) dengan subkunci
daripada `MESSAGES_KEY` (ruang kod hanya 32^8, jadi SHA-256 tanpa kunci boleh diteka jika pangkalan bocor). Tanpa `MESSAGES_KEY`, jana, tebus dan cari gagal tertutup (`SulitError`);
menukar `MESSAGES_KEY` membatalkan kod `active` yang belum dipakai.
`label` ialah label kelompok (contoh "beta-1"), bukan nama orang. Mesej gagal sama bagi kod yang tidak wujud, sudah dipakai atau dibatalkan
(`auth.InviteInvalid.MESSAGE`), supaya keadaan kod tidak terdedah. Had cubaan kod salah bagi setiap IP ada dalam `auth.register_user`: `ip` mesti IP pelanggan
sebenar (bukan IP proksi) bila titik akhir daftar dibina, dan `ip` kosong berkongsi satu baldi."""
import hashlib, hmac, re, secrets
from .auth import SUPPORT_ID_ALPHABET
from .db import iso
from . import limits, sulit

CODE_LENGTH = 8
LABEL_MAX = 40  # andaian permulaan, belum disahkan Faz


def normalise(raw):
    """Huruf besar, tanpa sengkang dan ruang. Pulang None jika bukan 8 aksara daripada abjad kod (tidak mungkin kod sah)."""
    c = re.sub(r"[\s\-]", "", str(raw or "")).upper()
    if len(c) != CODE_LENGTH or any(ch not in SUPPORT_ID_ALPHABET for ch in c):
        return None
    return c


def format_code(c):
    return "%s-%s" % (c[:4], c[4:])


def hash_code(normalised):
    """HMAC-SHA256 (hex) kod ternormal dengan subkunci jemputan daripada `MESSAGES_KEY`; SulitError jika kunci tiada."""
    return hmac.new(sulit.subkey("jemputan-v1"), normalised.encode(), hashlib.sha256).hexdigest()


def _clean_label(label):
    s = re.sub(r"\s+", " ", str(label or "")).strip()
    if "@" in s:
        raise ValueError("label kelompok tidak boleh mengandungi @ (bentuk emel); guna label kelompok seperti beta-1, bukan emel atau nama orang")
    if not s or len(s) > LABEL_MAX or any(ord(c) < 32 for c in s):
        raise ValueError("label kelompok mesti teks pendek (1 hingga %d aksara) tanpa aksara kawalan" % LABEL_MAX)
    return s


def generate_batch(db, count, label, now):
    """Jana `count` kod baharu dengan label kelompok dan pulang senarai kod mentah (`XXXX-XXXX`) SEKALI sahaja; kod tidak boleh diambil semula.
    Semua dalam satu transaksi: jika gagal, tiada kod disimpan. Kod yang bertembung dengan hash sedia ada dijana semula."""
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= limits.INVITE_BATCH_MAX:
        raise ValueError("bilangan kod mesti nombor bulat 1 hingga %d" % limits.INVITE_BATCH_MAX)
    lab = _clean_label(label)
    codes = []
    with db.transaction():
        while len(codes) < count:
            c = "".join(secrets.choice(SUPPORT_ID_ALPHABET) for _ in range(CODE_LENGTH))
            cur = db.execute("INSERT OR IGNORE INTO invite_codes (code_hash, label, status, created_at) VALUES (?,?,?,?)",
                             (hash_code(c), lab, "active", iso(now)))
            if cur.rowcount == 1:
                codes.append(format_code(c))
    return codes


def is_redeemable(db, code):
    """Semak tanpa mengubah: benar jika kod wujud dan berstatus `active`."""
    c = normalise(code)
    if c is None:
        return False
    return db.one("SELECT 1 FROM invite_codes WHERE code_hash=? AND status='active'", (hash_code(c),)) is not None


def redeem(db, code, user_id, now):
    """Tebus kod secara atom: kemas kini bersyarat `active` kepada `used`; hanya satu pemanggil menang walaupun serentak. Pulang True jika berjaya.
    Had cubaan kod salah dikira dalam `auth.register_user` mengikut `ip`: ia mesti IP pelanggan sebenar (bukan IP proksi) dan `ip` kosong berkongsi satu baldi.
    Pemanggil (`auth.register_user`) memanggilnya dalam transaksi yang sama dengan penciptaan akaun, jadi kod tidak hangus jika pendaftaran gagal."""
    c = normalise(code)
    if c is None:
        return False
    cur = db.execute("UPDATE invite_codes SET status='used', used_by_user_id=?, used_at=? WHERE code_hash=? AND status='active'",
                     (user_id, iso(now), hash_code(c)))
    return cur.rowcount == 1


def find_id(db, code):
    """ID baris bagi kod mentah (untuk operator yang memegang kod dan mahu membatalkannya), atau None."""
    c = normalise(code)
    row = db.one("SELECT id FROM invite_codes WHERE code_hash=?", (hash_code(c),)) if c else None
    return row["id"] if row else None


def revoke(db, code_id, now):
    """Batalkan kod yang masih `active`. Pulang True jika dibatalkan; kod yang sudah dipakai atau dibatalkan tidak berubah (False)."""
    cur = db.execute("UPDATE invite_codes SET status='revoked', revoked_at=? WHERE id=? AND status='active'", (iso(now), code_id))
    return cur.rowcount == 1


def list_batch_status(db):
    """Ringkasan setiap kelompok: label, status dan bilangan. Tiada kod mentah (tidak disimpan) dan tiada pengenalan pengguna."""
    return [{"label": r["label"], "status": r["status"], "count": r["n"]}
            for r in db.all("SELECT label, status, COUNT(*) AS n FROM invite_codes GROUP BY label, status ORDER BY label, status")]


def revoke_batch(db, label, now):
    """Batalkan semua kod `active` dalam satu kelompok. Pulang bilangan yang dibatalkan."""
    return db.execute("UPDATE invite_codes SET status='revoked', revoked_at=? WHERE label=? AND status='active'", (iso(now), _clean_label(label))).rowcount
