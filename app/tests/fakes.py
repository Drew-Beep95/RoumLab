"""Model palsu untuk ujian saluran soalan: tiada kunci API, tiada rangkaian. Bukan ujian; dikongsi oleh fail ujian."""
import json


class FakeHaiku:
    """Model jawapan palsu: `replies` ialah senarai balasan (teks atau pengecualian) yang diberi mengikut giliran; yang terakhir diulang."""

    def __init__(self, replies, tokens=(120, 60)):
        self.replies = list(replies)
        self.tokens = tokens
        self.calls = []

    def __call__(self, system, user, max_tokens, timeout):
        self.calls.append({"system": system, "user": user, "max_tokens": max_tokens, "timeout": timeout})
        r = self.replies[min(len(self.calls), len(self.replies)) - 1]
        if isinstance(r, Exception):
            raise r
        return (r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)), self.tokens[0], self.tokens[1]


class FakeClassifier:
    """Pengelas Haiku palsu: (system, message) -> (teks, token_input, token_output)."""

    def __init__(self, reply, tokens=(40, 20)):
        self.reply, self.tokens, self.calls = reply, tokens, []

    def __call__(self, system, message):
        self.calls.append({"system": system, "message": message})
        if isinstance(self.reply, Exception):
            raise self.reply
        return (self.reply if isinstance(self.reply, str) else json.dumps(self.reply)), self.tokens[0], self.tokens[1]


def good_reply(ids=("f1",)):
    return {"data": [{"text": "Modal permulaan gerai pasar malam sekitar {%s}." % ids[0], "figures": list(ids)},
                     {"text": "Angka ini anggaran, jadi semak semula sebelum membuat keputusan.", "figures": []}],
            "opinion": None, "action": None,
            "suggested_questions": ["Apa risiko utama kedai makan?", "Bandingkan modal dengan tuisyen 2025", "Cuaca esok di Klang"]}


def kod_baru(db, label="ujian", now=None):
    """Satu kod jemputan segar untuk ujian pendaftaran (kod mentah dipulangkan sekali sahaja, seperti pengeluaran sebenar)."""
    import datetime as dt
    from app import jemputan
    return jemputan.generate_batch(db, 1, label, now or dt.datetime(2026, 12, 23, 12, 0, 0))[0]
