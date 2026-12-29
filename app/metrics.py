"""Simpanan kiraan dashboard (SQLite, tanpa API luar). Kiraan sahaja: tiada emel, tiada teks soalan penuh.
Pengguna unik dikira daripada pengecam rawak pelayar yang tetap (macam ID pengguna tanpa emel). Pengecam mentah tidak
disimpan: hanya HMAC dengan rahsia pelayan tetap. Dengan pengecam tetap, pengguna aktif mingguan unik boleh dikira.
Rekod pengecam lebih lama daripada RETENTION_DAYS dipadam (andaian permulaan, perlu disahkan peguam)."""
import hashlib, hmac, re, secrets, sqlite3, threading, datetime as dt

SOURCES = ("internal", "public")  # internal = ujian dalam bilik kerja, public = halaman awam
KINDS = ("query", "feedback")
RETENTION_DAYS = 90  # andaian permulaan untuk pengecam pengguna; belum disahkan peguam
TOPIC_RE = re.compile(r"[^a-z0-9 &\-]+")
SCHEMA = """
CREATE TABLE IF NOT EXISTS secret (id INTEGER PRIMARY KEY CHECK (id=1), value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS daily_seen (date TEXT, source TEXT, h TEXT, PRIMARY KEY (date, source, h));
CREATE TABLE IF NOT EXISTS daily_metrics (date TEXT, source TEXT, queries INTEGER DEFAULT 0, unanswered INTEGER DEFAULT 0,
  compares INTEGER DEFAULT 0, flows INTEGER DEFAULT 0, helpful INTEGER DEFAULT 0, not_helpful INTEGER DEFAULT 0, PRIMARY KEY (date, source));
CREATE TABLE IF NOT EXISTS topic_counts (date TEXT, source TEXT, industry TEXT, topic TEXT, count INTEGER DEFAULT 0, PRIMARY KEY (date, source, industry, topic));
CREATE TABLE IF NOT EXISTS unanswered_log (date TEXT, source TEXT, topic TEXT, count INTEGER DEFAULT 0, PRIMARY KEY (date, source, topic));
"""


def clean_topic(s):
    s = TOPIC_RE.sub(" ", str(s).lower())
    return " ".join(s.split())[:40]


class Store:
    def __init__(self, path=":memory:", industries=()):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.lock = threading.Lock()
        self.industries = set(industries)

    def _secret(self):
        row = self.db.execute("SELECT value FROM secret WHERE id=1").fetchone()
        if row:
            return row[0]
        v = secrets.token_hex(32)
        self.db.execute("INSERT INTO secret VALUES (1,?)", (v,))
        return v

    def record(self, ev, today=None):
        """Simpan satu peristiwa; pulang (ok, sebab). Hanya medan yang dibenarkan diterima."""
        day = (today or dt.date.today()).isoformat()
        if (not isinstance(ev, dict) or not isinstance(ev.get("source"), str) or ev["source"] not in SOURCES
                or not isinstance(ev.get("kind"), str) or ev["kind"] not in KINDS):
            return False, "peristiwa tidak sah"
        cid = str(ev.get("client_id", ""))[:64]
        if not cid:
            return False, "tiada pengecam"
        src = ev["source"]
        with self.lock, self.db:
            cutoff = ((today or dt.date.today()) - dt.timedelta(days=RETENTION_DAYS)).isoformat()
            self.db.execute("DELETE FROM daily_seen WHERE date<?", (cutoff,))
            h = hmac.new(self._secret().encode(), cid.encode(), hashlib.sha256).hexdigest()[:20]
            self.db.execute("INSERT OR IGNORE INTO daily_seen VALUES (?,?,?)", (day, src, h))
            self.db.execute("INSERT OR IGNORE INTO daily_metrics (date, source) VALUES (?,?)", (day, src))
            if ev["kind"] == "feedback":
                col = "helpful" if ev.get("helpful") is True else "not_helpful"
                self.db.execute("UPDATE daily_metrics SET %s=%s+1 WHERE date=? AND source=?" % (col, col), (day, src))
                return True, "ok"
            self.db.execute("UPDATE daily_metrics SET queries=queries+1 WHERE date=? AND source=?", (day, src))
            if ev.get("mode") == "compare":
                self.db.execute("UPDATE daily_metrics SET compares=compares+1 WHERE date=? AND source=?", (day, src))
            if ev.get("mode") == "flow":
                self.db.execute("UPDATE daily_metrics SET flows=flows+1 WHERE date=? AND source=?", (day, src))
            topic = clean_topic(ev.get("topic", ""))
            if ev.get("unanswered"):
                self.db.execute("UPDATE daily_metrics SET unanswered=unanswered+1 WHERE date=? AND source=?", (day, src))
                if topic:
                    self.db.execute("INSERT INTO unanswered_log VALUES (?,?,?,1) ON CONFLICT(date,source,topic) DO UPDATE SET count=count+1", (day, src, topic))
            else:
                inds = ev.get("industries")
                for ind in (inds if isinstance(inds, list) else [])[:2]:
                    if isinstance(ind, str) and ind in self.industries:
                        self.db.execute("INSERT INTO topic_counts VALUES (?,?,?,?,1) ON CONFLICT(date,source,industry,topic) DO UPDATE SET count=count+1",
                                        (day, src, ind, topic or "-"))
        return True, "ok"

    def summary(self, days=7, today=None):
        end = today or dt.date.today()
        dates = [(end - dt.timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
        lo = dates[0]
        out = {"dates": dates, "sources": {}}
        for src in SOURCES:
            seen = dict(self.db.execute("SELECT date, COUNT(*) FROM daily_seen WHERE source=? AND date>=? GROUP BY date", (src, lo)).fetchall())
            weekly = self.db.execute("SELECT COUNT(DISTINCT h) FROM daily_seen WHERE source=? AND date>=?",
                                     (src, (end - dt.timedelta(days=6)).isoformat())).fetchone()[0]
            met = {r[0]: r[1:] for r in self.db.execute(
                "SELECT date, queries, unanswered, compares, flows, helpful, not_helpful FROM daily_metrics WHERE source=? AND date>=?", (src, lo))}
            ind = self.db.execute("SELECT industry, SUM(count) c FROM topic_counts WHERE source=? AND date>=? GROUP BY industry ORDER BY c DESC LIMIT 8", (src, lo)).fetchall()
            kw = self.db.execute("SELECT topic, SUM(count) c FROM topic_counts WHERE source=? AND date>=? AND topic!='-' GROUP BY topic ORDER BY c DESC LIMIT 8", (src, lo)).fetchall()
            un = self.db.execute("SELECT topic, SUM(count) c FROM unanswered_log WHERE source=? AND date>=? GROUP BY topic ORDER BY c DESC LIMIT 10", (src, lo)).fetchall()
            out["sources"][src] = {
                "active": [seen.get(d, 0) for d in dates],
                "weekly_unique": weekly,
                "queries": [(met.get(d) or (0,) * 6)[0] for d in dates],
                "unanswered": [(met.get(d) or (0,) * 6)[1] for d in dates],
                "compares": sum((met.get(d) or (0,) * 6)[2] for d in dates),
                "flows": sum((met.get(d) or (0,) * 6)[3] for d in dates),
                "helpful": sum((met.get(d) or (0,) * 6)[4] for d in dates),
                "not_helpful": sum((met.get(d) or (0,) * 6)[5] for d in dates),
                "industries": [list(r) for r in ind], "keywords": [list(r) for r in kw], "unanswered_topics": [list(r) for r in un],
            }
        return out
