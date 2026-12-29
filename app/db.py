"""Pangkalan asas pengguna, token log masuk, sesi dan ruangan (SQLite, pustaka standard sahaja; langkah 1, kegunaan dalaman).
Jadual dan medan mengikut dokumen 8 bahagian 3.1. Fasa 1: emel, hash kata laluan, nama pengguna (display_name), nama bisnes, ID sokongan, tarikh nyahaktif dan medan 2FA (rahsia TOTP disulitkan, tarikh aktif, langkah kod terakhir) dan ingatan lokasi (last_state, last_district, nama sahaja; dibina 2026-12-21), nota ruangan, topik aktif dan lokasi ruangan (`rooms`), jadual `messages` dan `business_profiles` (dibina 2026-12-22); tiada IC, telefon, nama penuh atau nombor SSM.
Emel hanya wujud dalam `users` dan `login_tokens` (pautan sementara). Token mentah tidak disimpan: hanya hash SHA-256.
SQLite ialah pengganti demo; produksi guna PostgreSQL (dokumen 6). Masa disimpan sebagai teks ISO 8601 UTC."""
import os, re, sqlite3, threading, contextlib, datetime as dt
from . import sulit

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, verified_at TEXT, last_active_at TEXT,
  support_id TEXT, password_hash TEXT, display_name TEXT, business_name TEXT, deactivated_at TEXT,
  totp_secret_enc TEXT, totp_enabled_at TEXT, totp_last_step INTEGER, last_state TEXT, last_district TEXT);
CREATE TABLE IF NOT EXISTS recovery_codes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, code_hash TEXT NOT NULL, used_at TEXT);
CREATE TABLE IF NOT EXISTS login_tokens (
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, expires_at TEXT NOT NULL, used_at TEXT, purpose TEXT);
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id);
CREATE TABLE IF NOT EXISTS rooms (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL,
  created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','closed')),
  message_count INTEGER NOT NULL DEFAULT 0, tokens_used INTEGER NOT NULL DEFAULT 0, last_message_at TEXT,
  clarify_count INTEGER NOT NULL DEFAULT 0, note TEXT, active_topic TEXT, location_state TEXT, location_district TEXT, user_capital TEXT, profile_ask TEXT,
  pinned INTEGER NOT NULL DEFAULT 0, project_id TEXT REFERENCES projects(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, role TEXT NOT NULL CHECK (role IN ('user','assistant')),
  text TEXT NOT NULL, model TEXT, figures TEXT, user_data TEXT, suggested_questions TEXT,
  location_state TEXT, location_district TEXT, location_source TEXT, input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL, work TEXT);
CREATE TABLE IF NOT EXISTS business_profiles (
  user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, data_enc TEXT);
CREATE TABLE IF NOT EXISTS agent_notes (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, room_id TEXT REFERENCES rooms(id) ON DELETE SET NULL,
  kind TEXT NOT NULL, text_enc TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, shared INTEGER NOT NULL DEFAULT 0);
DROP INDEX IF EXISTS idx_agent_notes_satu;
CREATE UNIQUE INDEX IF NOT EXISTS idx_agent_notes_bilik ON agent_notes(user_id, room_id, kind) WHERE kind IN ('tujuan','produk','matlamat');
CREATE INDEX IF NOT EXISTS idx_agent_notes_user ON agent_notes(user_id);
CREATE TABLE IF NOT EXISTS saved_results (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  room_id TEXT REFERENCES rooms(id) ON DELETE SET NULL, message_id TEXT NOT NULL, title TEXT NOT NULL, body_enc TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE (project_id, message_id));
CREATE INDEX IF NOT EXISTS idx_saved_results_user ON saved_results(user_id);
CREATE TABLE IF NOT EXISTS reports (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  title TEXT NOT NULL, body_enc TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_reports_user ON reports(user_id);
CREATE TABLE IF NOT EXISTS room_summaries (
  room_id TEXT PRIMARY KEY REFERENCES rooms(id) ON DELETE CASCADE, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  summary TEXT NOT NULL, industry TEXT, district TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_room_summaries_user ON room_summaries(user_id);
CREATE TABLE IF NOT EXISTS invite_codes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, code_hash TEXT NOT NULL UNIQUE, label TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','used','revoked')), created_at TEXT NOT NULL,
  used_by_user_id TEXT REFERENCES users(id) ON DELETE SET NULL, used_at TEXT, revoked_at TEXT);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS consents (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, kind TEXT NOT NULL, notice_version TEXT NOT NULL, given_at TEXT NOT NULL, withdrawn_at TEXT,
  PRIMARY KEY (user_id, kind));
CREATE TABLE IF NOT EXISTS deleted_rooms (user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS web_usage (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, month TEXT NOT NULL, searches INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (user_id, month));
CREATE TABLE IF NOT EXISTS feedback (message_id TEXT PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE, helpful INTEGER NOT NULL CHECK (helpful IN (0,1)), created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sales (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
  message_id TEXT, sold_on TEXT NOT NULL, body_enc TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_sales_user ON sales(user_id);
CREATE TABLE IF NOT EXISTS cara_ruangan (room_id TEXT PRIMARY KEY REFERENCES rooms(id) ON DELETE CASCADE, cara TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kuasa_penuh (user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, model TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS daily_costs (
  date TEXT NOT NULL, model TEXT NOT NULL, input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
  cost_micro_usd INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (date, model));
CREATE INDEX IF NOT EXISTS idx_rooms_user ON rooms(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_room ON messages(room_id);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_recovery_user ON recovery_codes(user_id);
"""

# Lajur akaun ditambah 2026-12-21; pangkalan lama dinaikkan di tempat oleh _migrate().
# Lajur 2FA ditambah 2026-12-21 (rahsia TOTP disulitkan, tarikh aktif, langkah kod terakhir yang diterima; tiada data peribadi).
USER_COLUMNS = {"support_id": "TEXT", "password_hash": "TEXT", "display_name": "TEXT", "business_name": "TEXT", "deactivated_at": "TEXT",
                "totp_secret_enc": "TEXT", "totp_enabled_at": "TEXT", "totp_last_step": "INTEGER",
                "last_state": "TEXT", "last_district": "TEXT"}  # ingatan lokasi: nama negeri dan daerah sahaja, cadangan lalai (dokumen 8)


def iso(t):
    """Teks ISO 8601 UTC untuk satu masa (naif dianggap UTC)."""
    return t.replace(tzinfo=None).isoformat(timespec="seconds")


_FERNET_RE = re.compile(r"^gAAAAA[A-Za-z0-9_\-]{60,}={0,2}$")


def is_encrypted_token(teks):
    """Benar jika teks berbentuk token Fernet (bukan teks biasa)."""
    return isinstance(teks, str) and bool(_FERNET_RE.match(teks))


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class DB:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self._migrate()
        self.lock = threading.RLock()
        self._depth = 0  # kedalaman transaction(); lebih daripada 0 bermakna execute() tidak commit sendiri
        self.encrypt_legacy_room_titles()  # naik taraf tajuk lama jika MESSAGES_KEY ada

    def _migrate(self):
        """Pangkalan lama (dicipta sebelum lajur ditambah) dinaikkan di tempat: lajur diperiksa dahulu, kemudian ALTER TABLE."""
        ucols = {r["name"] for r in self.conn.execute("PRAGMA table_info(users)")}
        for nama, jenis in USER_COLUMNS.items():
            if nama not in ucols:
                with self.conn:
                    self.conn.execute("ALTER TABLE users ADD COLUMN %s %s" % (nama, jenis))
        with self.conn:
            self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_support_id ON users(support_id)")
        tcols = {r["name"] for r in self.conn.execute("PRAGMA table_info(login_tokens)")}
        if "purpose" not in tcols:  # token lama tanpa tujuan kekal sah sebagai pautan log masuk ('login')
            with self.conn:
                self.conn.execute("ALTER TABLE login_tokens ADD COLUMN purpose TEXT")
        if "work" not in {r["name"] for r in self.conn.execute("PRAGMA table_info(messages)")}:  # langkah kerja agent (2026-12-24), disulitkan
            with self.conn:
                self.conn.execute("ALTER TABLE messages ADD COLUMN work TEXT")
        if "data_enc" not in {r["name"] for r in self.conn.execute("PRAGMA table_info(business_profiles)")}:  # sebelum 2026-12-24 medan disimpan sebagai teks biasa
            with self.conn:
                self.conn.execute("ALTER TABLE business_profiles ADD COLUMN data_enc TEXT")
        lama = self.conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='agent_notes'").fetchone()["sql"]
        if "UNIQUE" in lama.upper():  # versi pertama 2026-12-24 hanya membenarkan satu catatan bagi setiap jenis
            with self.conn:
                self.conn.execute("ALTER TABLE agent_notes RENAME TO agent_notes_lama")
                self.conn.execute(lama[:lama.upper().rindex("UNIQUE")].rstrip().rstrip(",") + ")")
                self.conn.execute("INSERT INTO agent_notes SELECT * FROM agent_notes_lama")
                self.conn.execute("DROP TABLE agent_notes_lama")
                self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_agent_notes_bilik ON agent_notes(user_id, room_id, kind) WHERE kind IN ('tujuan','produk','matlamat')")
                self.conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_notes_user ON agent_notes(user_id)")
        if "shared" not in {r["name"] for r in self.conn.execute("PRAGMA table_info(agent_notes)")}:  # memori setiap ruangan (2026-12-27); perkara lain tanpa ruangan ialah yang ditambah pada skrin
            with self.conn:
                self.conn.execute("ALTER TABLE agent_notes ADD COLUMN shared INTEGER NOT NULL DEFAULT 0")
                self.conn.execute("UPDATE agent_notes SET shared=1 WHERE kind='gaya' OR (kind='lain' AND room_id IS NULL)")
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(rooms)")}
        for nama, jenis in (("last_message_at", "TEXT"), ("clarify_count", "INTEGER NOT NULL DEFAULT 0"), ("note", "TEXT"), ("active_topic", "TEXT"),
                            ("location_state", "TEXT"), ("location_district", "TEXT"), ("user_capital", "TEXT"), ("profile_ask", "TEXT"),
                            ("pinned", "INTEGER NOT NULL DEFAULT 0"), ("project_id", "TEXT REFERENCES projects(id) ON DELETE SET NULL")):
            if nama not in cols:
                with self.conn:
                    self.conn.execute("ALTER TABLE rooms ADD COLUMN %s %s" % (nama, jenis))

    def encrypt_legacy_room_titles(self, key=None):
        """Sulitkan tajuk ruangan lama yang masih teks biasa (keputusan Faz 2026-12-23). Boleh diulang: tajuk yang sudah berbentuk token Fernet
        dilangkau, jadi tiada penyulitan berganda. Tanpa kunci (pembolehubah `MESSAGES_KEY` atau `key`) tiada apa dibuat dan 0 dipulangkan;
        tajuk kekal teks biasa dan pembacaan melalui `access` gagal tertutup sehingga kunci ada. Pulang bilangan tajuk disulitkan."""
        if key is None and not os.environ.get(sulit.KEY_ENV):
            return 0
        n = 0
        with self.transaction():
            for r in self.conn.execute("SELECT id, title FROM rooms").fetchall():
                if not is_encrypted_token(r["title"]):
                    self.conn.execute("UPDATE rooms SET title=? WHERE id=?", (sulit.encrypt(r["title"], key), r["id"]))
                    n += 1
        return n

    @contextlib.contextmanager
    def transaction(self):
        """Satu transaksi bagi beberapa execute(): semua berjaya (commit sekali) atau tiada langsung (rollback). Boleh disarang;
        hanya lapisan luar yang commit atau rollback. Kunci dipegang sepanjang transaksi."""
        with self.lock:
            outer = self._depth == 0
            self._depth += 1
            try:
                yield self
                if outer:
                    self.conn.commit()
            except BaseException:
                if outer:
                    self.conn.rollback()
                raise
            finally:
                self._depth -= 1

    def execute(self, sql, params=()):
        with self.lock:
            if self._depth:
                return self.conn.execute(sql, params)
            with self.conn:
                return self.conn.execute(sql, params)

    def one(self, sql, params=()):
        with self.lock:
            return self.conn.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        with self.lock:
            return self.conn.execute(sql, params).fetchall()

    def close(self):
        self.conn.close()
