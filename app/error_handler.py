"""Error Handler Agent (kod; dokumen 7 piagam, dokumen 9 "Failed State Handling").
Setiap kegagalan menjadi mesej manusiawi dalam BM dengan kod HTTP; pengguna tidak pernah nampak ralat mentah, jejak tindanan atau
teks pengecualian. Mesej kuota dan kos diambil daripada `app/quota.py` dan `app/cost.py` (satu tempat bagi satu fakta).
`call_with_retry` cuba semula panggilan model sekali (`API_RETRY_COUNT`) sebelum menyerah."""
from . import limits as L
from .access import Forbidden, Unauthorized
from .cost import MSG_BUSY
from .kb import KUMPULAN_ADA
from .quota import QuotaExceeded


class ModelUnavailable(Exception):
    """Model tidak dapat dihubungi (API down)."""


class ModelTimeout(Exception):
    """Model tidak menjawab dalam masa yang ditetapkan. `usage` ialah (token_input_anggaran, 0) yang dipasang oleh pemanggil model
    supaya kos panggilan yang tamat masa tetap dicatat (lihat `estimate_input_tokens`)."""
    usage = None


def estimate_input_tokens(*texts):
    """ANDAIAN belum diukur: token input daripada jumlah aksara dibahagi `CHARS_PER_TOKEN_ESTIMATE` (dibundarkan ke atas)."""
    chars = sum(len(str(t or "")) for t in texts)
    return -(-chars // L.CHARS_PER_TOKEN_ESTIMATE)


class BadModelOutput(Exception):
    """Output model tidak mengikut bentuk yang diminta, atau tiada butir yang boleh dipaparkan."""


class ClassifierError(Exception):
    """Output pengelas Haiku tidak sah; soalan tidak diteka, pengguna diminta nyatakan semula."""


class BudgetBlocked(Exception):
    """Kill switch kos menolak panggilan (503)."""
    status = 503

    def __init__(self, level):
        super().__init__(MSG_BUSY)
        self.level = level


MSG_LOGIN = "Sesi anda sudah tamat atau belum log masuk. Sila log masuk semula."


def _scope_hint():
    return "Industri dalam data kami: " + ", ".join(KUMPULAN_ADA.values()) + "."


# kod ke (status HTTP, mesej). Mesej yang perlukan nilai dibina oleh fungsi di bawah.
MESSAGES = {
    "empty": (400, "Sila taip soalan anda dahulu."),
    "too_long": (400, "Soalan terlalu panjang. Ringkaskan kepada kurang daripada %d aksara dan cuba lagi." % L.MAX_INPUT_LENGTH_CHARS),
    "injection": (400, "Saya tidak dapat memproses permintaan itu. Tanya soalan tentang pasaran atau bisnes di Malaysia dan saya akan cuba bantu."),
    "pii": (400, "Sila buang nombor IC, telefon, akaun bank atau kad, emel, atau nombor rumah daripada soalan. Maklumat peribadi tidak diperlukan untuk menjawab."),
    "out_of_scope": (200, "Soalan ini di luar skop RoumLab, yang membantu penyelidikan pasaran dan bisnes di Malaysia. " + _scope_hint()),
    "rejected": (200, "Saya tidak boleh memberi jaminan hasil atau nasihat pelaburan, cukai atau undang-undang. Sila rujuk pihak berlesen. "
                      "Saya boleh membantu dengan maklumat pasaran berasaskan data, contohnya modal, kos dan risiko mengikut industri."),
    "no_data": (200, "Data untuk soalan ini tiada dalam pangkalan kami, jadi tiada jawapan direka. " + _scope_hint()),
    "web_quota": (200, "Carian internet anda bulan ini sudah habis. Soalan yang menggunakan data RoumLab masih boleh dijawab."),
    "compare_thin": (200, "Data belum cukup untuk membandingkan kedua-dua industri ini, jadi tiada perbandingan direka."),
    "unclear": (200, "Saya kurang pasti maksud soalan itu. Boleh nyatakan industri atau jenis bisnes yang anda maksudkan?"),
    "unsafe_output": (200, "Jawapan tidak dapat dipaparkan kerana tidak lulus semakan keselamatan. Cuba tanya dengan cara lain."),
    "bad_output": (503, "Jawapan tidak siap kali ini. Sila cuba lagi sebentar lagi."),
    "model_down": (503, "Perkhidmatan jawapan sedang tidak dapat dihubungi. Sila cuba lagi sebentar lagi."),
    "timeout": (503, "Jawapan mengambil masa terlalu lama. Sila cuba lagi sebentar lagi."),
    "busy": (503, MSG_BUSY),
    "internal": (500, "Berlaku masalah di pihak kami. Sila cuba lagi sebentar lagi."),
}


def reply(code, message=None, status=None):
    """Jawapan ralat piawai. `message` dan `status` hanya diganti bila berasal daripada kod lain (contoh kuota)."""
    if code not in MESSAGES and message is None:
        code = "internal"
    st, msg = MESSAGES.get(code, (500, ""))
    return {"ok": False, "code": code, "status": status or st, "message": message or msg}


def from_exception(exc):
    """Tukar pengecualian kepada jawapan manusiawi. Teks pengecualian mentah tidak pernah dipaparkan."""
    if isinstance(exc, QuotaExceeded):
        return reply("quota_" + exc.code, exc.message, exc.status)
    if isinstance(exc, BudgetBlocked):
        return reply("busy")
    if isinstance(exc, Unauthorized):
        return reply("unauthorized", MSG_LOGIN, exc.status)
    if isinstance(exc, Forbidden):
        return reply("forbidden", "Anda tidak mempunyai akses ke ruangan ini.", exc.status)
    if isinstance(exc, ModelTimeout):
        return reply("timeout")
    if isinstance(exc, ModelUnavailable):
        return reply("model_down")
    if isinstance(exc, BadModelOutput):
        return reply("bad_output")
    if isinstance(exc, ClassifierError):
        return reply("unclear")
    return reply("internal")


def call_with_retry(fn, retries=None):
    """Panggil fn(); jika model tidak dapat dihubungi atau tamat masa, cuba semula `retries` kali (lalai API_RETRY_COUNT)."""
    left = L.API_RETRY_COUNT if retries is None else retries
    while True:
        try:
            return fn()
        except (ModelUnavailable, ModelTimeout):
            if left <= 0:
                raise
            left -= 1
