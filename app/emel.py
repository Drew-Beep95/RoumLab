"""Penghantar emel sebenar melalui Resend (HTTPS; Railway Hobby menyekat SMTP). Pustaka standard sahaja.
Emel dihantar oleh satu benang di belakang, supaya jawapan kepada pelayar tidak menunggu dan masanya tidak mendedahkan sama ada emel berdaftar.
Kunci hanya daripada persekitaran. Alamat penerima, isi emel dan pautan tidak pernah dilog; yang disimpan dalam ingatan hanya bilangan dan jenis ralat terakhir."""
import http.client, json, queue, re, threading, time, urllib.error, urllib.request, uuid

URL = "https://api.resend.com/emails"
CUBAAN, JEDA, TAMAT_MASA, BARIS_MAKS = 3, (2, 8), 15, 200
RALAT = {401: "Kunci ditolak", 403: "Ditolak: semak kunci, pengirim dan penerima", 422: "Medan tidak sah", 429: "Had Resend dicapai"}


class _TiadaAlihan(urllib.request.HTTPRedirectHandler):
    """Alihan tidak diikut, supaya kunci tidak sampai ke alamat lain."""
    def redirect_request(self, *a, **k):
        return None


class Resend:
    def __init__(self, kunci, dari, alamat, buka=None, tidur=time.sleep):
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?", alamat or ""):
            raise ValueError("alamat app mesti bermula dengan https:// dan tanpa laluan")
        self._kunci, self.dari, self.alamat, self.tidur = kunci, dari, alamat, tidur
        self.buka = buka or urllib.request.build_opener(_TiadaAlihan()).open
        self.baris, self.dihantar, self.gagal, self.ralat = queue.Queue(BARIS_MAKS), 0, 0, ""
        threading.Thread(target=self._kerja, daemon=True).start()

    def send(self, to, subject, body):
        """Pautan dalam isi ditulis sebagai laluan (`/sahkan?t=...`); alamat penuh datang daripada tetapan pelayan, bukan pengepala Host."""
        try:
            self.baris.put_nowait({"from": self.dari, "to": [to], "subject": subject, "text": re.sub(r"(?m)^/(?=[a-z])", self.alamat + "/", body)})
        except queue.Full:
            self._catat("Terlalu banyak emel menunggu")

    def _catat(self, ralat):
        self.gagal, self.ralat = self.gagal + 1, ralat

    def _kerja(self):
        while True:
            m = self.baris.get()
            try:
                self._hantar(m)
            except Exception:  # satu emel rosak tidak boleh menghentikan emel lain
                self._catat("Ralat dalaman")
            finally:
                self.baris.task_done()

    def _hantar(self, m):
        kepala = {"Authorization": "Bearer " + self._kunci, "Content-Type": "application/json", "User-Agent": "RoumLab/1.0", "Idempotency-Key": uuid.uuid4().hex}  # kunci sama bagi cubaan semula: tiada emel berganda
        sebab = ""
        for n in range(CUBAAN):
            if n:
                self.tidur(JEDA[n - 1])
            try:
                with self.buka(urllib.request.Request(URL, json.dumps(m).encode(), kepala, method="POST"), timeout=TAMAT_MASA) as r:
                    r.read(1000)
                self.dihantar += 1
                return
            except urllib.error.HTTPError as e:
                sebab = RALAT.get(e.code, "Kod %d" % e.code)
                if e.code != 429 and e.code < 500:
                    break
            except (OSError, http.client.HTTPException):
                sebab = "Tidak dapat menghubungi Resend"
        self._catat(sebab)

    def status(self):
        return {"dihantar": self.dihantar, "gagal": self.gagal, "menunggu": self.baris.unfinished_tasks, "ralat": self.ralat}

    def tunggu(self, saat):
        """Beri peluang emel yang menunggu dihantar sebelum pelayan berhenti."""
        tamat = time.monotonic() + saat
        while self.baris.unfinished_tasks and time.monotonic() < tamat:
            time.sleep(.05)
