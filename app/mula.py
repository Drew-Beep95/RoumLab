"""Pintu mula di hos (Railway): baca tetapan daripada pemboleh ubah persekitaran, tolak dengan jelas jika ada yang kurang, kemudian jalankan pelayan.
Nilai kunci tidak pernah dicetak. Jalankan: python3 -m app.mula"""
import base64, os, re, sys
from . import claude, emel, safety, server

PENGGUNA = 10001  # pelayan tidak berjalan sebagai root
WAJIB = ("ADMIN_TOKEN", "MESSAGES_KEY", "TOTP_KEY", "RESEND_API_KEY", "EMEL_UJIAN")
KUNCI = WAJIB[:4]
CLAUDE = "ANTHROPIC_API_KEY"  # pilihan: tanpa kunci ini agent belum menjawab, tetapi app tetap berjalan
DARI = "RoumLab <onboarding@resend.dev>"  # alamat ujian Resend: hanya sampai kepada emel pemilik akaun Resend


def _fernet_sah(k):
    try:
        return len(base64.urlsafe_b64decode(k)) == 32
    except ValueError:
        return False


def tetapan(env):
    """(argumen pelayan, alamat app, pengirim, folder data). SystemExit dengan nama pemboleh ubah yang perlu dibaiki."""
    tiada = [k for k in WAJIB if not env.get(k, "").strip()]
    if tiada:
        raise SystemExit("Belum boleh mula. Isi pemboleh ubah ini di Railway: %s." % ", ".join(tiada))
    ruang = [k for k in WAJIB + (CLAUDE,) if env.get(k, "") != env.get(k, "").strip()]
    if ruang:
        raise SystemExit("Ada ruang kosong atau baris baharu di hujung nilai: %s." % ", ".join(ruang))
    if len(env["ADMIN_TOKEN"]) < server.ADMIN_TOKEN_MIN:
        raise SystemExit("ADMIN_TOKEN mesti sekurang-kurangnya %d aksara." % server.ADMIN_TOKEN_MIN)
    rosak = [k for k in ("MESSAGES_KEY", "TOTP_KEY") if not _fernet_sah(env[k])]
    if rosak:
        raise SystemExit("Bentuk kunci tidak betul: %s. Jana semula dengan halaman jana kunci." % ", ".join(rosak))
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", env["EMEL_UJIAN"]):
        raise SystemExit("EMEL_UJIAN mesti satu alamat emel: hanya emel itu boleh mendaftar semasa ujian.")
    kunci = [env[k] for k in KUNCI + (CLAUDE,) if env.get(k)]
    if len(set(kunci)) != len(kunci):
        raise SystemExit("Setiap kunci mesti berlainan.")
    data = env.get("RAILWAY_VOLUME_MOUNT_PATH") or env.get("DATA_DIR")
    if not data:
        raise SystemExit("Tiada storan kekal. Tambah Volume pada servis ini dahulu, jika tidak semua akaun hilang setiap kali pelayan dimulakan semula.")
    alamat = env.get("ALAMAT_APP") or ("https://" + env["RAILWAY_PUBLIC_DOMAIN"] if env.get("RAILWAY_PUBLIC_DOMAIN") else "")
    alamat = alamat.rstrip("/")
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?", alamat):
        raise SystemExit("Tiada alamat app. Tekan Generate Domain di Railway, atau isi ALAMAT_APP (contoh https://contoh.up.railway.app).")
    port = env.get("PORT", "8080")
    if not port.isdigit():
        raise SystemExit("PORT tidak sah.")
    f = lambda n: os.path.join(data, n)
    return ["--host", "0.0.0.0", "--port", port, "--db", f("metrics.db"), "--akaun-db", f("akaun.db"), "--uji-db", f("bilik.db"),
            "--web", os.path.join("web", "dist"), "--percaya-proksi", "--kepala-ip", "X-Real-IP"], alamat, env.get("EMEL_DARI") or DARI, data


def turun(data, uid=PENGGUNA):
    """Volume dipasang sebagai milik root. Serahkan kepada pengguna biasa, kemudian lepaskan kuasa root."""
    os.makedirs(data, exist_ok=True)
    if os.getuid() != 0:
        return
    for akar, _, nama in os.walk(data):
        for p in [akar] + [os.path.join(akar, n) for n in nama]:
            os.chown(p, uid, uid, follow_symlinks=False)
    os.setgroups([])
    os.setgid(uid)
    os.setuid(uid)


def main(env=os.environ):
    arg, alamat, dari, data = tetapan(env)
    turun(data)
    print("Claude: %s." % ("kunci diisi" if env.get(CLAUDE) else "belum disambung (%s kosong)" % CLAUDE))
    os.umask(0o077)
    server.main(arg, emel.Resend(env["RESEND_API_KEY"], dari, alamat), env["EMEL_UJIAN"], claude.Claude(env[CLAUDE], tutup=safety.tutup_nama) if env.get(CLAUDE) else None)  # notis privasi belum sepadan dengan hos ujian, jadi pendaftaran dikunci kepada Faz


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    main()
