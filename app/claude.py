"""Penyambung Claude sebenar (Faz setuju 2026-12-26; dokumen 6 "Integrasi Claude API"). Pustaka standard sahaja, dan satu alamat sahaja: Messages API Anthropic.
Kunci hanya daripada persekitaran. Soalan, jawapan dan kunci tidak pernah dilog; yang disimpan dalam ingatan hanya bilangan dan jenis ralat terakhir.
Model baharu berfikir sebelum menjawab dan token berfikir dikira dalam `max_tokens` serta dibil sebagai output, jadi `FIKIR` ditambah pada had jawapan supaya jawapan tidak terpotong.
Suhu (`temperature`) tidak dihantar: versi API ini menolaknya. Cubaan semula dibuat oleh pemanggil (`error_handler.call_with_retry`)."""
import http.client, json, re, time, urllib.error, urllib.request
from .cost import Pricing
from .error_handler import BadModelOutput, ModelTimeout, ModelUnavailable
from .limits import API_CALL_TIMEOUT_SECONDS, MAX_TOKENS_EXTRACT

URL, VERSI = "https://api.anthropic.com/v1/messages", "2026-10-21"
MODEL = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-6", "opus": "claude-opus-5-6"}
# USD bagi sejuta token (input, output); sumber: dokumen 8 bahagian 7, dibandingkan oleh test_claude.py. Prompt Haiku yang panjang lebih mahal.
HARGA = Pricing({"haiku": ("0.10", "0.50"), "sonnet": ("2", "10"), "opus": ("4", "20")}, web=10, panjang={"haiku": (100000, "0.50", "2.50")},
                cache={"haiku": ("0.01", "0.05"), "sonnet": ("0.10",), "opus": ("0.20",)})
USAHA = "low"  # ANDAIAN belum diukur: aras berfikir paling jimat; dinaikkan jika ujian soalan sebenar menunjukkan jawapan lemah
USAHA_KUASA = "medium"  # aras permulaan yang disarankan Anthropic; "high" mengambil 44 hingga 71 saat dalam ujian Faz 2026-12-26. Kuasa Penuh: had output datang daripada `app/kuasa.py` dan sudah termasuk berfikir
FIKIR = {"haiku": 2000, "sonnet": 4000}  # ANDAIAN belum diukur: ruang berfikir di atas had jawapan
JEDA_MAKS, JAWAPAN_MAKS = 5, 8000000  # saat menunggu sebelum pemanggil mencuba semula; bait satu respons
RALAT = {400: "Permintaan ditolak", 401: "Kunci ditolak", 402: "Masalah bayaran akaun Claude", 403: "Kunci tiada kebenaran", 404: "Model tidak dijumpai", 413: "Permintaan terlalu besar",
         429: "Had kadar atau had belanja Claude dicapai", 529: "Claude terlalu sibuk"}


class _TiadaAlihan(urllib.request.HTTPRedirectHandler):
    """Alihan tidak diikut, supaya kunci dan soalan tidak sampai ke alamat lain."""
    def redirect_request(self, *a, **k):
        return None


def _guna(d):
    u = d.get("usage") or {}
    return sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), u.get("output_tokens") or 0


def _bahagian(e):
    """Bahagian permintaan yang ditolak, contohnya " (messages.1.content.0)". Nama medan sahaja; teks ralat asal tidak dibawa kerana ia boleh memetik isi."""
    try:
        m = re.match(r"(?:messages|tools|tool_choice|system|cache_control|max_tokens|output_config|thinking)(?:\.(?:\d+|[a-z_]{2,20}))*", str(json.loads(e.read(4000))["error"]["message"]))
        return " (%s)" % m.group(0) if m else ""
    except Exception:
        return ""


def _tapis(mesej, tutup):
    """Mesej pengguna selepas `tutup` (`safety.tutup_nama`, disambung dalam `app/mula.py`; Faz 2026-12-27). Satu tempat sahaja, jadi setiap laluan ke Claude terlindung. Hasil alat dan jawapan Claude tidak disentuh."""
    def isi(c):
        if isinstance(c, str):
            return tutup(c)
        return [dict(b, text=tutup(b["text"])) if b.get("type") == "text" else b for b in c]
    return [dict(m, content=isi(m["content"])) if m.get("role") == "user" else m for m in mesej]


class Claude:
    def __init__(self, kunci, buka=None, tidur=time.sleep, tutup=lambda t: t):
        self._kunci, self.tidur, self.tutup = kunci, tidur, tutup
        self.buka = buka or urllib.request.build_opener(_TiadaAlihan()).open
        self.berjaya, self.gagal, self.ralat = 0, 0, ""

    def _catat(self, ralat):
        self.gagal, self.ralat = self.gagal + 1, ralat
        return ralat

    def _minta(self, nama, badan, timeout, tunggu=True, kuasa=False):
        """Satu permintaan. Pulang respons JSON; ralat ditukar kepada ModelTimeout atau ModelUnavailable tanpa teks asal."""
        badan = dict(badan)
        usaha = badan.pop("usaha", None) or USAHA_KUASA  # Kuasa Penuh sahaja: cara "Fikir dalam" meminta "high"
        isi = dict(badan, messages=_tapis(badan["messages"], self.tutup), model=MODEL[nama], max_tokens=badan["max_tokens"] + (0 if kuasa else FIKIR[nama]), output_config={"effort": usaha if kuasa else USAHA})
        kepala = {"x-api-key": self._kunci, "anthropic-version": VERSI, "Content-Type": "application/json", "User-Agent": "RoumLab/1.0"}
        jeda = 0
        try:
            with self.buka(urllib.request.Request(URL, json.dumps(isi).encode(), kepala, method="POST"), timeout=timeout) as r:
                d = json.loads(r.read(JAWAPAN_MAKS))
            if not isinstance(d, dict) or not isinstance(d.get("content"), list):
                raise ValueError
            self.berjaya += 1
            return d
        except urllib.error.HTTPError as e:
            sebab, kepala_balas = RALAT.get(e.code, "Kod %d" % e.code), e.headers or {}
            if e.code == 400:
                sebab += _bahagian(e)
            if e.code == 429 or e.code >= 500:
                t = str(kepala_balas.get("retry-after") or "")
                jeda = min(int(t), JEDA_MAKS) if t.isdigit() else 1
        except TimeoutError:
            self._catat("Claude tidak menjawab dalam masa")
            raise ModelTimeout("tamat masa") from None
        except ValueError:
            sebab = "Respons Claude tidak boleh dibaca"
        except (OSError, http.client.HTTPException):
            sebab = "Tidak dapat menghubungi Claude"
        if tunggu and jeda:
            self.tidur(jeda)
        raise ModelUnavailable(self._catat(sebab))

    def _teks(self, nama, system, user, had, timeout):
        """(teks, token input, token output). Blok berfikir dibuang. Jawapan yang ditolak, terpotong atau kosong tidak dipaparkan, tetapi kosnya dicatat."""
        d = self._minta(nama, {"max_tokens": had, "system": system, "messages": [{"role": "user", "content": user}]}, timeout)
        teks = "".join(str(b.get("text") or "") for b in d["content"] if b.get("type") == "text")
        if d.get("stop_reason") != "end_turn" or not teks.strip():
            exc = BadModelOutput("jawapan tidak lengkap")
            exc.usage = _guna(d)
            raise exc
        return (teks,) + _guna(d)

    def haiku(self, system, user, max_tokens, timeout):
        return self._teks("haiku", system, user, max_tokens, timeout)

    def sonnet(self, system, user, max_tokens, timeout):
        return self._teks("sonnet", system, user, max_tokens, timeout)

    def pengelas(self, system, message):
        return self._teks("haiku", system, message, MAX_TOKENS_EXTRACT, API_CALL_TIMEOUT_SECONDS)

    def web(self, badan, timeout):
        """Permintaan dengan carian internet (`carian.badan`). Pulang respons penuh. Tiada jeda: `carian.generate` tidak mencuba semula.
        `pause_turn` bermaksud Claude berhenti di tengah: jawapan setakat itu dipakai dan ayat akhirnya dianggap terpotong, tanpa membayar permintaan kedua."""
        d = self._minta("haiku", badan, timeout, tunggu=False)
        return dict(d, stop_reason="max_tokens") if d.get("stop_reason") == "pause_turn" else d

    def kuasa(self, nama, badan, timeout):
        """Satu pusingan Kuasa Penuh (`app/kuasa.py`): respons penuh dengan alat. Cuba semula sekali jika Claude sibuk."""
        try:
            return self._minta(nama, badan, timeout, kuasa=True)
        except ModelUnavailable:
            return self._minta(nama, badan, timeout, kuasa=True)

    def status(self):
        return {"berjaya": self.berjaya, "gagal": self.gagal, "ralat": self.ralat}
