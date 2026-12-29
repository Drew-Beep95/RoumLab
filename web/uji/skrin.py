"""Ujian skrin automatik: membuka app dalam Chrome seperti pengguna telefon dan melalui semua aliran (daftar, sembang, 2FA, memori, padam akaun).
Guna: cd web && npm run build, kemudian python3 web/uji/skrin.py (lebar 390 dan 360). Pilihan: `--lebar 390`, `--gambar <folder>` untuk menyimpan tangkapan skrin.
Perlu Chrome dan `pip install playwright==1.63.0` (Apache-2.0, alat ujian sahaja, tidak masuk app). Pelayar hanya dibenarkan membuka localhost (peraturan 1: tiada scraping).
Kod keluar 0 jika lulus. Selain langkah yang gagal, ia melaporkan ralat konsol, permintaan ke luar, skrin yang melimpah dan sasaran sentuh di bawah 44 px."""
import argparse, base64, datetime as dt, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, traceback, urllib.request, uuid

from playwright.sync_api import sync_playwright

SINI = os.path.dirname(os.path.abspath(__file__))
AKAR = os.path.dirname(os.path.dirname(SINI))
sys.path.insert(0, AKAR)
from app import totp

KATA = "kata laluan ujian yang panjang"
SOALAN = "Tanya RoumLab"
TOKEN = "token-ujian-skrin-sahaja"  # hanya untuk pelayan ujian sementara
# Kod pemulihan, kunci 2FA dan ID sokongan dipaparkan sebagai X dalam gambar (dokumen 11 bahagian 7.10).
TOPENG = """()=>{const w=document.createTreeWalker(document.body,4);while(w.nextNode()){const t=w.currentNode;
  if(/^[A-Z2-9]{4,5}-[A-Z2-9]{4,5}$/.test(t.data)||/^[A-Z2-7]{32}$/.test(t.data))t.data=t.data.replace(/[A-Z0-9]/g,'X')}}"""
SUSUN = """()=>{const kecil=[...document.querySelectorAll('button,a,select,input:not([type=checkbox]):not([type=search])')].filter(e=>{
  const r=e.getBoundingClientRect();return r.width&&r.height<43.5&&!e.closest('p,label,li')}).map(e=>e.textContent||e.ariaLabel);
  return {lebar:document.documentElement.scrollWidth>innerWidth,kecil}}"""


KONTRAS = """()=>{const rgb=s=>{const m=s.match(/[\\d.]+/g).map(Number);if(s.startsWith('color(srgb'))for(let i=0;i<3;i++)m[i]*=255;/* color-mix() memberi saluran 0 hingga 1 */return m.length<4?[...m,1]:m};
  const L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const atas=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3]));const out=new Set();
  const akar=document.querySelector('dialog[open]')||document.body;const w=document.createTreeWalker(akar,4);
  while(w.nextNode()){const e=w.currentNode.parentElement,t=w.currentNode.data.trim();if(!t||!e.getClientRects().length||e.closest('.sr-only,option,[disabled],script,noscript'))continue;
    const s=getComputedStyle(e);const lapis=[];let gradasi=false;for(let n=e;n;n=n.parentElement){const c=getComputedStyle(n);if(c.backgroundImage!=='none')gradasi=true;const b=rgb(c.backgroundColor);if(b[3]>0)lapis.push(b);if(b[3]===1)break}
    if(gradasi)continue;let latar=[255,255,255];for(const b of lapis.reverse())latar=atas(b,latar);
    const a=L(atas(rgb(s.color),latar)),b=L(latar),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);const px=parseFloat(s.fontSize),besar=px>=24||(px>=18.6&&s.fontWeight>=700);
    if(k<(besar?3:4.5))out.add(t.slice(0,30)+' '+k.toFixed(2))}return [...out]}"""

# Perkataan Bahasa Melayu biasa; tidak patut muncul dalam skrin English kecuali jawapan agent, teks pengguna dan contoh arahan dalam tanda petikan.
MELAYU = re.compile(r"\b(anda|yang|dan|tidak|untuk|semua|ruangan|projek|padam|simpan|belum|dengan|daripada|ini|hasil|laporan|kata laluan|emel|tukar|batal|cuba|soalan|jawapan|catatan)\b", re.I)
TEKS = """()=>{const c=document.body.cloneNode(true);c.querySelectorAll('article,script,noscript,option').forEach(e=>e.remove());
  const a=[...c.querySelectorAll('[aria-label],[placeholder]')].filter(e=>!e.closest('[lang]')).map(e=>(e.getAttribute('aria-label')||'')+' '+(e.placeholder||''));
  c.querySelectorAll('[lang]').forEach(e=>e.remove());return [c.textContent.replace(/["(][^")]*[")]/g,' ')].concat(a)}"""


class Pelayan:
    def __init__(self, mod):
        self.folder = tempfile.mkdtemp(prefix="uji-skrin-")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = "http://localhost:%d" % port
        self.proses = subprocess.Popen([sys.executable, "-W", "ignore", os.path.join(SINI, "pelayan.py"), self.folder, str(port), mod], stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.url + "/api/config", timeout=2)
                return
            except OSError:
                time.sleep(0.5)
        self.tutup()
        raise RuntimeError("pelayan ujian tidak hidup")

    def pautan(self):
        """Pautan terakhir dalam emel ujian (sahkan emel atau set semula)."""
        with open(os.path.join(self.folder, "emel.txt"), encoding="utf-8") as f:
            return self.url + re.findall(r"(/(?:sahkan|set-semula)\?t=\S+)", f.read())[-1]

    def tutup(self):
        self.proses.terminate()
        self.proses.wait()
        shutil.rmtree(self.folder, ignore_errors=True)


class Telefon:
    """Satu pelayar telefon dengan pintasan pendek. `isu` mengumpul masalah yang tidak menghentikan ujian."""

    def __init__(self, pelayar, lebar, gambar, isu, lokal="ms-MY"):
        self.lebar, self.gambar, self.isu = lebar, gambar, isu
        k = pelayar.new_context(viewport={"width": lebar, "height": 844 if lebar == 390 else 640}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion="reduce", locale=lokal, accept_downloads=True)
        k.route("**/*", self._tapis)
        self.g = k.new_page()
        self.g.on("pageerror", lambda e: isu.append("ralat halaman: %s" % e))
        self.g.on("console", lambda m: isu.append("konsol: " + m.text) if m.type in ("error", "warning") and "Failed to load resource" not in m.text else None)

    def _tapis(self, laluan):
        if laluan.request.url.startswith(("http://localhost:", "data:", "blob:")):
            laluan.continue_()
        else:
            self.isu.append("permintaan ke luar disekat: " + laluan.request.url)
            laluan.abort()

    def butang(self, nama):
        return self.g.get_by_role("button", name=nama, exact=True)

    def simpanJawapan(self):
        self.tekan("Pilihan ruangan")
        self.tekan("Simpan jawapan terakhir")

    def tekan(self, nama):
        self.butang(nama).click()

    def pautan(self, nama):
        self.g.get_by_role("link", name=nama).click()

    def isi(self, label, teks):
        self.g.get_by_label(label, exact=True).fill(teks)

    def nampak(self, teks):
        self.g.get_by_text(teks).first.wait_for()

    def tanya(self, teks):
        bawah = self.g.get_by_role("button", name="Ke mesej terkini")
        if bawah.count():  # ujian sudah skrol ke atas untuk menekan sesuatu; kotak kembali seperti bagi pengguna
            bawah.click()
        self.g.get_by_label(SOALAN).fill(teks)
        self.tekan("Hantar")

    def simpan(self, nama):
        """Semak susun atur dan, jika diminta, simpan gambar."""
        self.g.wait_for_timeout(250)
        s = self.g.evaluate(SUSUN)
        if s["lebar"] or s["kecil"]:
            self.isu.append("susun atur %s pada %d px: melimpah=%s, sasaran kecil=%s" % (nama, self.lebar, s["lebar"], s["kecil"]))
        if self.gambar:
            self.g.evaluate("()=>document.activeElement?.blur()") if "kod" in nama or "2fa" in nama else None
            self.g.evaluate(TOPENG) if not nama.startswith("bilik") else None
            self.g.screenshot(path=os.path.join(self.gambar, "%d-%s.png" % (self.lebar, nama)))

    def kontras(self, nama):
        """Teks yang nampak mesti ada kontras sekurang-kurangnya 4.5 dengan latarnya (3 bagi teks besar). Latar gradasi dan butang mati dilangkau."""
        for x in self.g.evaluate(KONTRAS):
            self.isu.append("kontras rendah %s: %s" % (nama, x))

    def english(self, nama):
        """Skrin ini tidak mengandungi perkataan Bahasa Melayu."""
        self.g.wait_for_timeout(250)
        for s in self.g.evaluate(TEKS):
            m = MELAYU.search(s)
            if m:
                self.isu.append("Bahasa Melayu dalam skrin English %s: ...%s..." % (nama, s[max(0, m.start() - 40):m.end() + 40]))
        self.simpan("en-" + nama)

    def daftar(self, pelayan, emel="faz@contoh.my", nama="Faz", memori=True):
        self.g.goto(pelayan.url + "/daftar")
        self.isi("Emel", emel)
        self.isi("Kata laluan", KATA)
        self.isi("Nama pengguna", nama)
        self.g.get_by_role("checkbox").nth(0).check()
        if memori:
            self.g.get_by_role("checkbox").nth(1).check()
        self.tekan("Daftar")

    def masuk(self, emel="faz@contoh.my", kata=KATA):
        self.isi("Emel", emel)
        self.isi("Kata laluan", kata)
        self.tekan("Log masuk")


def aliran_akaun(t, s):
    g = t.g
    g.goto(s.url)
    t.nampak("Kajian pasaran")
    t.simpan("pintu-masuk")
    g.goto(s.url + "/daftar")
    t.isi("Emel", "faz@contoh.my")
    t.isi("Kata laluan", KATA)
    t.isi("Nama pengguna", "Faz")
    t.tekan("Daftar")
    t.nampak("Tandakan persetujuan")  # persetujuan wajib tidak boleh dilangkau
    t.simpan("daftar")
    t.daftar(s)
    t.nampak("Semak emel anda")
    t.simpan("semak-emel")
    t.tekan("Hantar semula pautan")
    t.nampak("pautan baharu dihantar")
    g.goto(s.pautan())
    t.butang("Sahkan emel").wait_for()
    assert "?t=" not in g.url, "token emel kekal dalam alamat"
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk(kata="salah")
    t.nampak("tidak betul")
    t.simpan("log-masuk")
    t.masuk()
    t.nampak("Hai Faz")
    t.simpan("sembang")

    # sembang: menunggu, jawapan, tolak, tanya balik, sibuk, penuh
    t.tanya("Kira modal dan untung nasi lemak.")
    t.nampak("Sedang mencari data")
    t.nampak("Contoh jawapan ujian")
    t.simpan("bilik")
    g.reload()
    t.nampak("Contoh jawapan ujian")
    t.tanya("soalan tolak")
    t.nampak("tidak boleh bantu")
    t.tanya("timbang")
    t.nampak("cara yang mana")
    t.tanya("soalan sibuk")
    t.nampak("RoumLab sedang sibuk")
    t.simpan("sibuk")
    t.tekan("Cuba lagi")
    assert g.get_by_label(SOALAN).input_value() == "soalan sibuk", "soalan hilang selepas sibuk"
    t.tanya("dua")
    t.nampak("hampir penuh")
    t.tanya("tiga")
    t.nampak("sudah ditutup")
    t.simpan("bilik-penuh")
    t.tekan("Pilihan ruangan")
    t.tekan("Tukar tajuk")
    g.get_by_label("Tajuk ruangan").fill("Modal nasi lemak saya")
    t.tekan("Simpan")
    g.get_by_role("heading", name="Modal nasi lemak saya").wait_for()

    # kuota lapan ruangan, carian dan padam
    for i in range(7):
        g.goto(s.url)
        t.tanya("Soalan nombor %d tentang pasaran kedai makan kecil di Selangor yang panjang" % i)
        g.wait_for_url("**/ruangan/*")
        t.nampak("Contoh jawapan")
    g.goto(s.url)
    t.tanya("Banding F&B dengan servis pembersihan.")
    t.nampak("Kuota bulan ini sudah habis")
    t.simpan("kuota-habis")
    t.tekan("Kembali ke Sembang")
    t.tekan("Buka menu")
    t.nampak("Baki: 0")
    t.simpan("menu")
    g.get_by_role("searchbox").fill("nasi")
    g.wait_for_timeout(600)
    hasil = g.locator("dialog section").first.get_by_role("button", name=re.compile("^(?!Padam ruangan)"))
    assert hasil.count() == 1, "carian tajuk salah"
    hasil.click()
    g.get_by_role("heading", name="Modal nasi lemak saya").wait_for()
    t.tekan("Pilihan ruangan")
    t.tekan("Padam ruangan")
    assert g.evaluate("document.activeElement.textContent") == "Batal", "fokus mesti pada Batal sebelum padam"
    t.tekan("Padam ruangan")
    t.nampak("Hai Faz")

    # 2FA, log keluar, kod pemulihan
    g.goto(s.url + "/tetapan")
    g.get_by_role("heading", name="Tetapan akaun").wait_for()
    t.simpan("tetapan-kod")
    t.tekan("Tunjuk ID")
    t.isi("Kata laluan", "salah sekali kata laluan")
    t.tekan("Teruskan")
    t.nampak("Kata laluan tidak betul")
    t.simpan("id-sokongan")
    t.isi("Kata laluan", KATA)
    t.tekan("Teruskan")
    t.nampak(re.compile(r"^[A-Z2-9]{4}-[A-Z2-9]{4}$"))
    t.tekan("Hidupkan")
    t.isi("Kata laluan", KATA)
    t.tekan("Teruskan")
    t.nampak("Buka aplikasi pengesah")
    kunci = g.locator("dialog p.break-all").inner_text()
    t.isi("Kod 6 digit", totp.code_at(kunci, dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)))
    t.tekan("Hidupkan 2FA")
    t.nampak("Simpan kod pemulihan")
    kod = g.locator("dialog li").all_inner_texts()
    g.keyboard.press("Escape")
    g.mouse.click(5, 5)
    g.wait_for_timeout(300)
    assert len(kod) == 10 and g.get_by_text("Simpan kod pemulihan").is_visible(), "kod pemulihan boleh tertutup tanpa disimpan"
    t.simpan("2fa-kod-pemulihan")
    t.tekan("Saya sudah simpan")
    t.tekan("Log keluar")
    t.nampak("Kajian pasaran")
    g.goto(s.url + "/masuk")
    t.masuk()
    t.isi("Kod pengesah 2FA", kod[0])
    t.tekan("Log masuk")
    t.nampak("Hai Faz")

    # sesi tamat, set semula kata laluan, padam akaun
    g.context.clear_cookies()
    t.tanya("Banding F&B dengan servis pembersihan.")
    t.nampak("Sesi anda sudah tamat")
    g.get_by_text("Lupa kata laluan?").click()
    t.isi("Emel", "faz@contoh.my")
    t.tekan("Hantar pautan")
    t.nampak("pautan set semula dihantar")
    g.goto(s.pautan())
    baharu = KATA + " dua"
    t.isi("Kata laluan baharu", baharu)
    t.tekan("Tukar kata laluan")
    t.nampak("Kata laluan ditukar")
    t.masuk(kata=baharu)
    t.isi("Kod pengesah 2FA", kod[1])
    t.tekan("Log masuk")
    t.nampak("Hai Faz")
    g.goto(s.url + "/tetapan")
    t.tekan("Padam akaun dan semua data")
    t.simpan("padam-akaun-kod")
    t.isi("Kata laluan", baharu)
    t.isi("Kod pengesah 2FA", kod[2])
    t.tekan("Padam akaun saya")
    t.nampak("sudah dipadam")
    for h in ("disclaimer", "terma", "privasi"):
        g.goto(s.url + "/" + h)
        g.locator("h1").first.wait_for()
        t.simpan(h)


def aliran_memori(t, s):
    g = t.g
    t.daftar(s)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")

    # catatan automatik dan soalan pendek
    t.tanya("Berapa modal buka kedai makan di Johor?")
    t.nampak("baru nak mula berniaga")
    assert not g.get_by_text("Saya catat ini").count(), "catatan automatik tidak patut berada dalam jawapan"
    assert not g.get_by_role("button", name=re.compile("langkah.*catatan baharu")).count(), "kawasan tidak lagi dicatat merentas ruangan"
    t.tanya("baru nak mula")
    t.nampak("Mahu mula berniaga")
    t.tanya("Saya nak jual nasi lemak. Berapa modal kedai makan di Johor?")
    g.get_by_role("button", name=re.compile("langkah.*catatan baharu")).click()
    t.nampak("Jual atau minat: nasi lemak")
    t.simpan("langkah-saluran")
    g.keyboard.press("Escape")
    g.evaluate("(r)=>fetch('/api/rooms/'+r+'/close',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})", g.url.split("/")[-1])
    g.wait_for_timeout(500)

    # Titik mula saya
    t.tekan("Buka menu")
    t.tekan("Titik mula saya")
    g.get_by_label("Di mana anda").select_option("sudah")
    g.get_by_label("Apa yang anda jual").fill("kuih")
    g.get_by_label("Berapa modal").select_option("Bawah RM500")
    g.get_by_label("Jumlah tepat").fill("RM400")
    t.simpan("butiran-mula")
    t.tekan("Tambah lagi")
    g.get_by_label("Apa yang sudah ada").fill("dapur dan motor")
    g.get_by_label("Siapa yang membantu").select_option("Dibantu keluarga")
    g.get_by_label("Berapa jam").fill("20")
    g.get_by_label("Negeri").select_option("Selangor")
    g.get_by_label("Daerah").select_option("Petaling")
    g.get_by_label("Nombor SSM").fill("abc")
    t.tekan("Simpan butiran")
    t.nampak("Nombor SSM tidak sah")
    g.get_by_label("Nombor SSM").fill("")
    t.tekan("Simpan butiran")
    t.nampak("Butiran disimpan.")
    t.simpan("butiran")
    g.reload()
    g.get_by_label("Daerah").wait_for()
    assert g.get_by_label("Daerah").input_value() == "Petaling" and g.get_by_label("Apa yang anda jual").input_value() == "kuih" and g.get_by_label("Jumlah tepat").input_value() == "400" and g.get_by_label("Berapa jam").input_value() == "20", "butiran tidak kekal"

    # Memori agent: tiga folder
    g.goto(s.url + "/tetapan")
    t.pautan("Memori agent")
    t.nampak("Bisnes saya")
    t.simpan("memori")
    t.pautan("Bisnes saya")
    t.nampak("nasi lemak")
    assert g.locator("li h2").all_inner_texts() == ["Status", "Jual atau minat", "Ringkasan ruangan"], "isi folder Bisnes saya salah"
    t.simpan("memori-bisnes")
    g.get_by_role("button", name=re.compile("Ubah Jual")).click()
    g.locator("textarea").fill("nasi lemak ayam")
    t.tekan("Simpan")
    g.locator("li", has_text="nasi lemak ayam").wait_for()
    t.tekan("Kembali")
    t.pautan("Cara jawapan")
    t.nampak("Belum ada catatan")
    t.tekan("Tambah catatan")
    g.locator("textarea").fill("jawab tanpa sumber")
    t.tekan("Simpan")
    t.nampak("sentiasa dipaparkan")  # sumber dan penafian tidak boleh dimatikan
    g.locator("textarea").fill("jawab pendek dan beri contoh")
    t.tekan("Simpan")
    g.locator("li", has_text="jawab pendek").wait_for()
    t.simpan("memori-cara-jawapan")
    g.goto(s.url)
    t.tanya("Ingat, saya nak buka kedai selepas raya")
    t.nampak("perkara lain: saya nak buka kedai")
    t.simpan("bilik-ingat")
    t.tanya("Ingat, kedai tutup hari Isnin. Siapa menang bola?")
    t.nampak("perkara lain: kedai tutup hari Isnin")  # soalan ditolak tetapi catatan tetap diberitahu
    g.goto(s.url + "/memori/lain")
    g.locator("main li").nth(1).wait_for()
    g.get_by_role("button", name=re.compile("Padam Perkara")).first.click()
    t.tekan("Padam")
    g.locator("main li").nth(1).wait_for(state="detached")
    assert g.locator("main li").count() == 1, "padam satu catatan salah"
    t.tekan("Kembali")
    t.pautan("Bisnes saya")
    t.tekan("Padam semua dalam folder ini")
    t.tekan("Padam semua")
    t.nampak("Belum ada catatan")
    t.tekan("Kembali")
    t.tekan("Padam semua catatan")
    t.tekan("Padam semua")
    g.get_by_text("Kosong", exact=True).nth(2).wait_for()
    g.get_by_role("checkbox").click()
    t.tekan("Matikan dan padam memori")
    t.nampak("Memori dimatikan")


def aliran_projek(t, s):
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    t.pautan("Projek")
    t.nampak("Belum ada projek")
    t.simpan("projek-kosong")
    t.tekan("Cipta projek pertama")
    t.isi("Nama projek", "telefon 012-3456789")
    t.nampak("Ada nombor telefon. Sorok atau buang dahulu, kemudian boleh simpan.")
    t.simpan("sekat-projek")
    g.get_by_label("Nama projek", exact=True).press("Enter")  # kekunci Enter turut disekat
    assert g.get_by_role("button", name="Cipta projek", exact=True).evaluate("e=>getComputedStyle(e).pointerEvents") == "none"
    t.tekan("Sorok")
    assert g.get_by_label("Nama projek", exact=True).input_value() == "telefon [nombor telefon]"
    assert g.get_by_text("Ada nombor telefon").count() == 0
    t.isi("Nama projek", "Kedai makan Selangor")
    t.tekan("Cipta projek")
    g.get_by_role("heading", name="Kedai makan Selangor").wait_for()
    t.nampak("Belum ada ruangan")

    # sembang baharu dari dalam projek, tanpa menekan apa-apa lagi untuk memasukkannya
    t.simpan("projek-baharu")
    t.tekan("Sembang baharu")
    t.nampak("Dalam projek Kedai makan Selangor")
    t.kontras("sembang-projek")
    t.simpan("sembang-projek")
    t.tekan("Mula tanpa projek")
    assert not g.get_by_text("Dalam projek").count()
    t.pautan("Projek")
    t.pautan("Kedai makan Selangor")
    t.tekan("Sembang baharu")
    t.tanya("Siapa pelanggan kedai makan?")
    t.nampak("Contoh jawapan ujian")
    # menilai dan mendengar jawapan terakhir
    suka, tidak = t.butang("Jawapan ini membantu"), t.butang("Jawapan ini tidak membantu")
    suka.click()
    g.wait_for_timeout(300)
    t.kontras("alat")
    t.simpan("bilik-alat")
    g.reload()
    t.nampak("Contoh jawapan ujian")
    assert suka.get_attribute("aria-pressed") == "true"
    tidak.click()
    tidak.click()  # tekan dua kali membuang penilaian
    g.wait_for_timeout(300)
    assert (suka.get_attribute("aria-pressed"), tidak.get_attribute("aria-pressed")) == ("false", "false")
    g.evaluate("""() => { window.disebut = []; const palsu = { suara: [], getVoices() { return this.suara; }, speak(u) { window.disebut.push(u.text); window.akhir = u; }, cancel() { window.batal = true; }, addEventListener() {} };
      Object.defineProperty(window, "speechSynthesis", { value: palsu, configurable: true }); window.SpeechSynthesisUtterance = function (t) { this.text = t; }; palsu.suara = [{ lang: "en-US", localService: true }, { lang: "ms-MY", localService: false }]; }""")
    t.tekan("Dengar jawapan")
    t.nampak("Peranti ini tiada suara")  # suara dalam talian tidak dipakai
    g.evaluate("() => { window.speechSynthesis.suara = [{ lang: 'ms-MY', localService: true }]; }")
    t.tekan("Dengar jawapan")
    t.butang("Berhenti membaca").wait_for()
    assert g.evaluate("() => window.disebut.length") > 0
    g.evaluate("() => window.akhir.onend()")
    t.butang("Dengar jawapan").wait_for()
    t.pautan("Projek")
    t.pautan("Kedai makan Selangor")
    t.pautan("Siapa pelanggan kedai makan?")
    t.tekan("Pilihan ruangan")
    t.tekan("Padam ruangan")
    t.tekan("Padam ruangan")
    t.nampak("Hai Faz")

    # simpan jawapan ke projek sedia ada dan ke projek baharu
    t.pautan("Sembang")
    t.tanya("Berapa modal kedai makan kecil di Selangor?")
    t.nampak("Contoh jawapan ujian")
    ruangan = g.url
    t.simpan("bilik-hasil")
    t.simpanJawapan()
    t.nampak("Jawapan disimpan bersama soalan")
    t.simpan("bilik-pilih-projek")
    g.locator("dialog").get_by_role("button", name="Kedai makan Selangor").click()
    t.nampak("Jawapan disimpan dalam Hasil projek Kedai makan Selangor.")
    assert not t.butang("Salin jawapan").count() and not t.butang("Simpan ke Hasil").count()
    t.tekan("Pilihan ruangan")
    t.simpan("bilik-pilihan")
    t.tekan("Jawapan terakhir dalam Hasil")
    g.locator("dialog").get_by_role("button", name="Kedai makan Selangor").click()
    t.nampak("Jawapan ini sudah ada dalam projek ini.")
    t.tekan("Projek baharu")
    t.isi("Nama projek", "Idea kafe")
    t.tekan("Cipta dan simpan")
    t.nampak("Jawapan disimpan dalam Hasil projek Idea kafe.")

    # semat dan masukkan ke projek
    t.tekan("Pilihan ruangan")
    t.simpan("bilik-pilihan")
    t.tekan("Semat ruangan")
    t.nampak("disemat di atas dalam menu")
    t.tekan("Pilihan ruangan")
    t.tekan("Masukkan ke projek")
    g.locator("dialog").get_by_role("button", name="Kedai makan Selangor").click()
    t.nampak("Ruangan ini kini dalam projek Kedai makan Selangor.")
    g.goto(s.url)
    t.tanya("Soalan kedua")
    t.nampak("Contoh jawapan ujian")
    t.tekan("Buka menu")
    pertama = g.locator("dialog section").first.get_by_role("button").first
    pertama.wait_for()
    assert "disemat" in pertama.inner_text() and "Berapa modal" in pertama.inner_text(), "ruangan disemat tidak di atas"
    t.simpan("menu-semat")
    g.keyboard.press("Escape")

    # isi projek, buka dan padam
    t.pautan("Projek")
    t.nampak("1 ruangan, 1 hasil")
    t.simpan("projek-senarai")
    t.pautan("Kedai makan Selangor")
    g.get_by_role("button", name="Hasil (1)").wait_for()
    t.tekan("Pilihan projek")
    t.pautan("Muat turun projek")
    g.get_by_role("heading", name="Hasil", exact=True).wait_for()
    t.kontras("turun-projek")
    t.simpan("turun-projek")
    with g.expect_download() as d:
        t.tekan("Muat turun teks")
    isi = open(d.value.path(), encoding="utf-8").read()
    assert d.value.suggested_filename == "Kedai makan Selangor.txt" and "== Hasil ==" in isi and "== Ruangan ==" in isi and "Berapa modal kedai makan" in isi, isi[:300]
    t.tekan("Kembali")
    t.simpan("projek-isi")
    t.pautan("Berapa modal kedai makan")
    t.nampak("Contoh jawapan ujian")
    t.nampak("Angka mungkin sudah berubah")
    t.simpan("hasil")
    t.pautan("Buka ruangan asal")
    g.wait_for_url(ruangan)
    t.tekan("Pilihan ruangan")
    t.pautan("Muat turun sembang")
    t.nampak("Contoh jawapan ujian")
    t.simpan("turun-sembang")
    g.evaluate("() => { window.dicetak = 0; window.print = () => { window.dicetak++; }; }")
    t.tekan("Simpan sebagai PDF")
    assert g.evaluate("() => window.dicetak") == 1
    t.tekan("Kembali")
    g.wait_for_url(ruangan)
    t.tekan("Pilihan ruangan")
    t.tekan("Padam ruangan")
    t.nampak("yang disimpan dalam Hasil kekal")  # amaran sebelum padam
    t.tekan("Padam ruangan")
    t.nampak("Hai Faz")
    t.pautan("Projek")
    t.nampak("0 ruangan, 1 hasil")
    t.pautan("Kedai makan Selangor")
    t.pautan("Berapa modal kedai makan")
    t.nampak("Contoh jawapan ujian")  # Hasil kekal walaupun ruangannya dipadam
    assert g.get_by_role("link", name="Buka ruangan asal").count() == 0, "pautan ke ruangan yang sudah dipadam"
    t.tekan("Padam Hasil")
    g.locator("dialog").get_by_role("button", name="Padam Hasil").click()
    t.nampak("Belum ada ruangan")
    g.wait_for_url("**/projek/*")
    t.tekan("Pilihan projek")
    t.tekan("Tukar nama")
    t.isi("Nama projek", "Kedai makan Klang")
    t.tekan("Simpan")
    g.get_by_role("heading", name="Kedai makan Klang").wait_for()
    t.tekan("Pilihan projek")
    t.tekan("Padam projek")
    t.nampak("Ruangan anda kekal")
    t.tekan("Padam projek")
    t.nampak("Idea kafe")
    assert g.locator("main li").count() == 1, "projek tidak dipadam"


def aliran_laporan(t, s):
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    t.pautan("Dokumen")
    t.nampak("Belum ada laporan")
    t.simpan("dokumen-kosong")
    for i, soalan in enumerate(("Berapa modal kedai makan kecil di Selangor?", "Siapa pelanggan kedai makan kecil?")):
        g.goto(s.url)
        t.tanya(soalan)
        t.nampak("Contoh jawapan ujian")
        t.simpanJawapan()
        if i == 0:
            t.tekan("Projek baharu")
            t.isi("Nama projek", "Kedai makan Selangor")
            t.tekan("Cipta dan simpan")
        else:
            g.locator("dialog").get_by_role("button", name="Kedai makan Selangor").click()
        t.nampak("Jawapan disimpan dalam Hasil projek")
    t.pautan("Projek")
    t.pautan("Kedai makan Selangor")
    t.pautan("Buat laporan")
    t.nampak("Hasil untuk dimasukkan")
    g.get_by_label("Perkara belum diputuskan").fill("Lokasi kedai\nCara jual")
    t.simpan("laporan-borang")
    kotak = g.get_by_role("checkbox")
    for i in range(2):
        kotak.nth(i).uncheck()
    t.tekan("Buat laporan")
    t.nampak("Pilih sekurang-kurangnya satu Hasil.")
    for i in range(2):
        kotak.nth(i).check()
    t.tekan("Buat laporan")
    t.nampak("1. Berapa modal kedai makan kecil")  # susunan ikut masa disimpan
    t.nampak("2. Siapa pelanggan")
    t.nampak("Cara jual")
    t.simpan("laporan")
    with g.expect_download() as d:
        t.tekan("Muat turun teks")
    with open(d.value.path(), encoding="utf-8") as f:
        teks = f.read()
    assert d.value.suggested_filename == "Kedai makan Selangor.txt", d.value.suggested_filename
    assert "Tiada data untuk: Gaji pembantu dapur; Kos gas memasak." in teks, "data yang tiada hilang daripada laporan"
    for x in ("Projek: Kedai makan Selangor", "Contoh jawapan ujian", "RM13.50 hingga RM18.20", "Sumber", "Lokasi kedai\nCara jual", "bukan nasihat kewangan"):
        assert x in teks, "teks laporan tiada: " + x
    g.emulate_media(media="print")  # PDF: hanya isi laporan, tanpa butang
    assert not t.butang("Simpan sebagai PDF").is_visible() and not g.get_by_label("Bar bawah").is_visible(), "butang muncul dalam cetakan"
    tinggi = g.evaluate("[document.documentElement.scrollHeight, document.querySelector('main').scrollHeight]")
    assert tinggi[0] >= tinggi[1], "isi laporan terpotong dalam cetakan"
    if t.gambar and t.lebar == 390:
        g.pdf(path=os.path.join(t.gambar, "laporan.pdf"), format="A4")
    g.emulate_media(media="screen")
    t.pautan("Dokumen")
    t.nampak("Kedai makan Selangor, ")
    t.simpan("dokumen")
    t.pautan("Kedai makan Selangor")
    t.tekan("Padam laporan")
    t.nampak("Hasil dalam projek kekal")
    g.locator("dialog").get_by_role("button", name="Padam laporan").click()
    t.nampak("Belum ada laporan")


def aliran_english(t, s):
    """Telefon English: semua skrin utama tanpa Bahasa Melayu, dan pertukaran bahasa diingat."""
    g = t.g
    g.goto(s.url)
    t.nampak("Malaysian market research")
    assert g.evaluate("document.documentElement.lang") == "en"
    t.english("pintu-masuk")
    for h, teks in (("terma", "Terms of Use"), ("privasi", "Privacy Policy"), ("disclaimer", "Disclaimer"), ("lupa-kata-laluan", "Forgot password?")):
        g.goto(s.url + "/" + h)
        g.get_by_role("heading", name=teks).first.wait_for()
        t.english(h)
    g.goto(s.url + "/daftar")
    t.isi("Email", "faz@contoh.my")
    t.isi("Password", KATA)
    t.isi("Username", "Faz")
    g.get_by_role("checkbox").nth(0).check()
    g.get_by_role("checkbox").nth(1).check()
    t.english("daftar")
    t.tekan("Sign up")
    t.nampak("Check your email")
    t.english("semak-emel")
    t.tekan("Resend link")
    t.nampak("a new link has been sent")  # ayat daripada pelayan
    g.goto(s.pautan())
    t.tekan("Verify email")
    t.nampak("Email verified. Please log in.")
    t.isi("Email", "faz@contoh.my")
    t.isi("Password", "salah")
    t.tekan("Log in")
    t.nampak("Wrong email or password")
    t.english("log-masuk")
    t.isi("Password", KATA)
    t.tekan("Log in")
    t.nampak("Hi Faz")
    t.english("sembang")
    g.get_by_label("Ask RoumLab").fill("Berapa modal kedai makan di Selangor?")
    t.tekan("Send")
    t.nampak("Contoh jawapan ujian")
    t.tekan("Room options")
    t.tekan("Save last answer")
    t.tekan("New project")
    t.isi("Project name", "Selangor eatery")
    t.tekan("Create and save")
    t.nampak("Answer saved in project Selangor eatery.")
    t.simpan("en-bilik")
    g.get_by_role("button", name="5 steps, 2 without data").click()
    t.nampak("Old figures not used")
    m = MELAYU.search(g.locator("dialog").inner_text())
    assert not m, "Bahasa Melayu dalam panel English: " + str(m)
    t.simpan("en-langkah")
    t.tekan("Close")
    t.tekan("Open menu")
    t.nampak("7 of 8 rooms left this month")
    t.simpan("en-menu")
    g.keyboard.press("Escape")
    t.pautan("Projects")
    t.nampak("Rooms: 0, saved answers: 1")
    t.english("projek")
    t.pautan("Selangor eatery")
    t.pautan("Create report")
    t.tekan("Create report")
    t.nampak("Project: Selangor eatery")
    t.simpan("en-laporan")
    g.goto(s.url + "/butiran")
    g.get_by_label("Where are you now?").wait_for()
    t.tekan("Add more")
    t.english("butiran")
    g.goto(s.url + "/memori/lain")
    t.tekan("Add note")
    g.locator("textarea").fill("saya ada kanser")
    t.tekan("Save")
    t.nampak("Do not enter sensitive information")
    t.english("catatan")
    for teks in ("constructor", "Fizikal {1}", "Anggaran"):  # teks pengguna dipaparkan seperti ditaip, tidak diterjemah
        g.locator("textarea").fill(teks)
        t.tekan("Save")
        g.get_by_role("listitem").get_by_text(teks, exact=True).wait_for()
        t.tekan("Add note")
    g.goto(s.url + "/memori")
    t.nampak("My business")
    t.english("memori")
    g.goto(s.url + "/tetapan")
    g.get_by_role("heading", name="Account settings").wait_for()
    t.english("tetapan")
    for h, teks in (("penggunaan", "Your quota renews on 1"), ("keupayaan", "Industries with cost data"), ("data-saya", "One text file")):
        g.goto(s.url + "/" + h)
        t.nampak(teks)
        t.english(h)
    g.goto(s.url + "/tetapan")
    g.get_by_role("button", name="Bahasa Melayu").click()
    g.get_by_role("heading", name="Tetapan akaun").wait_for()
    g.reload()
    g.get_by_role("heading", name="Tetapan akaun").wait_for()  # pilihan diingat, walaupun telefon English
    assert g.evaluate("document.documentElement.lang") == "ms"


def aliran_kerja(t, s):
    """Cara Kerja: label dan angka cadangan sentiasa nampak dalam sembang, Hasil dan laporan, dalam dua bahasa."""
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    t.tanya("Buat caption kek. Belanja iklan RM100 dapat 20 pelanggan, harga RM20")
    ayat = ("Cadangan RoumLab, bukan data.", "Angka cadangan, sila semak margin anda: RM2", "RM100 \u00f7 20 = RM5")
    for x in ("Kek lembut untuk minum petang.",) + ayat + ("[isi angka anda] orang suka",):
        t.nampak(x)
    t.simpan("kerja")
    t.simpanJawapan()
    t.tekan("Projek baharu")
    t.isi("Nama projek", "Kedai kek")
    t.tekan("Cipta dan simpan")
    t.nampak("Jawapan disimpan dalam Hasil projek")
    g.get_by_role("button", name=re.compile("5 langkah")).click()
    t.nampak("Kosongkan 1 angka yang tiada asal")
    t.simpan("kerja-langkah")
    t.tekan("Tutup")
    t.tanya("cuaca esok di Kajang")
    t.nampak("24 hingga 32 darjah. [1]")
    t.tekan("Sumber (2)")
    t.nampak("Sumber dari internet")
    pautan = g.locator("a[href$='//contoh.gov.my/ramalan']")
    assert pautan.get_attribute("target") == "_blank" and "noopener" in pautan.get_attribute("rel"), "pautan sumber tidak selamat"
    t.nampak(re.compile(r"contoh\.gov\.my\. \d+ \S+ 20\d\d\. Status: Bersumber\."))
    t.nampak("tarikh data tiada. Status: Anggaran.")
    t.kontras("carian")
    t.simpan("carian")
    t.tekan("Tutup")
    g.locator("dialog").wait_for(state="detached")
    t.pautan("Projek")
    t.pautan("Kedai kek")
    t.pautan("Buat laporan")
    t.nampak("Hasil untuk dimasukkan")
    t.tekan("Buat laporan")
    for x in ayat:
        t.nampak(x)
    t.simpan("kerja-laporan")
    with g.expect_download() as d:
        t.tekan("Muat turun teks")
    with open(d.value.path(), encoding="utf-8") as f:
        teks = f.read()
    for x in ayat:
        assert x in teks, "tiada dalam laporan teks: " + x
    g.goto(s.url + "/tetapan")
    g.get_by_role("button", name="English").click()
    g.goto(s.url + "/dokumen")
    g.get_by_role("link", name=re.compile("Kedai kek")).first.click()
    for x in ("A RoumLab suggestion, not data.", "Suggested figures, please check your margin: RM2", "Worked out from your figures"):
        t.nampak(x)


def aliran_kuasa(t, s):
    """Kuasa Penuh: pilih model dari kotak taip, masa berjalan, jawapan disiapkan di belakang, sambung selepas dimuat semula, dan sumber di belakang satu butang."""
    g = t.g
    t.daftar(s, emel="kuasa@contoh.my", memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk(emel="kuasa@contoh.my")
    t.nampak("Hai Faz")
    t.kontras("kuasa-mula")
    t.simpan("kuasa-mula")
    g.get_by_role("button", name="Pilih model, sekarang Haiku 5.5").click()  # Haiku ialah lalai
    t.nampak("Paling kuat")
    t.kontras("kuasa-model")
    t.simpan("kuasa-model")
    g.get_by_role("button", name=re.compile("^Opus")).click()
    g.get_by_role("button", name="Pilih model, sekarang Opus 5.6").wait_for()
    g.get_by_role("button", name="Cara jawab, sekarang Auto").click()
    t.nampak("Dua atau tiga pilihan sebelah menyebelah.")
    t.kontras("kuasa-cara")
    t.simpan("kuasa-cara")
    g.get_by_role("button", name=re.compile("^Fikir dalam")).click()
    asal = g.viewport_size
    for nama, w, h in TELEFON:
        g.set_viewport_size({"width": w, "height": h})
        t.simpan("kuasa-pilihan-" + nama)
        a, b = g.get_by_role("button", name="Cara jawab, sekarang Fikir dalam").bounding_box(), g.get_by_role("button", name="Hantar").bounding_box()
        assert abs(a["y"] - b["y"]) < 4, nama + ": pilihan dan butang Hantar mesti sebaris"
    g.set_viewport_size(asal)
    t.tanya("Boleh untung ke jual nasi lemak?")
    t.nampak(re.compile(r"^[1-9] saat$"))  # masa berjalan
    t.simpan("kuasa-kemajuan")
    g.reload()  # telefon menutup halaman: jawapan tetap sampai
    t.nampak("Awak sudah mula jual, atau baru nak cuba?")
    t.nampak(re.compile(r"Cara: Fikir dalam\. Opus 5\.6, "))
    g.get_by_role("button", name="Cara jawab, sekarang Fikir dalam").click()  # pilihan kekal bagi ruangan ini
    g.get_by_role("button", name=re.compile("^Auto")).click()
    assert not g.get_by_text(re.compile(r"\d+ langkah")).count() and not g.get_by_role("button", name=re.compile("^(Sumber|Mengira|Membuat|Menyemak|Membanding)")).count(), "sembang biasa tidak perlu langkah atau sumber"
    t.kontras("kuasa-sembang")
    t.simpan("kuasa-sembang")
    t.tekan("Ubah mesej")  # batal tidak mengubah apa-apa
    t.nampak("Jawapan baharu akan menggantikan jawapan lama.")
    assert g.get_by_label(SOALAN).input_value() == "Boleh untung ke jual nasi lemak?"
    t.kontras("ubah")
    t.simpan("ubah-mesej")
    t.tekan("Batal")
    assert g.get_by_label(SOALAN).input_value() == ""
    t.tekan("Ubah mesej")
    t.tanya("Boleh jual mi goreng?")
    t.nampak(re.compile(r"^[1-9] saat$"))
    assert not g.get_by_text("Awak sudah mula jual, atau baru nak cuba?").count(), "jawapan lama mesti disorok semasa menunggu"
    g.reload()
    t.nampak("Awak nak jual di gerai atau dari rumah?")
    assert not g.locator("p").filter(has_text="nasi lemak").count(), "giliran lama masih ada"  # tajuk ruangan kekal
    t.simpan("ubah-siap")
    t.tanya("Saya tak tahu kos saya. Berapa untung kalau jual 1,000 bungkus?")
    t.nampak("Berapa bungkus biasanya tidak habis?")
    t.nampak("RM1,680")
    t.nampak(re.compile(r"Opus 5\.6, \d+ saat, USD 0\.\d+, 2 pusingan"))
    assert not g.get_by_text("GUNA:").count() and not g.get_by_text("Status:").count(), "baris sistem atau status bocor ke jawapan"
    t.kontras("kuasa")
    t.simpan("kuasa-jawapan")
    fikiran = g.get_by_role("button", name=re.compile("^(Mengira|Membuat|Membanding)")).last  # baris fikiran (Faz 2026-12-27): ayat daripada kerja sebenar, satu baris walaupun panjang
    fikiran.click()
    t.nampak(re.compile(r"^Berfikir selama \d+ saat$"))
    assert g.locator("dialog li").count() >= 2, "panel fikiran tiada langkah"
    g.wait_for_timeout(400)
    t.kontras("kuasa-fikiran")
    t.simpan("kuasa-fikiran")
    t.tekan("Tutup")
    g.locator("dialog").wait_for(state="detached")
    asal_teks = fikiran.locator("span").first.evaluate("e => { const x = e.textContent; e.textContent = 'Membanding modal nasi lemak ayam berempah dan nasi tomato kenduri kahwin'; return x; }")
    kotak = fikiran.or_(g.get_by_role("button", name=re.compile("kenduri kahwin"))).last.bounding_box()
    assert kotak["height"] < 60 and kotak["x"] + kotak["width"] <= t.lebar, "baris fikiran panjang melimpah: %s" % kotak
    t.simpan("kuasa-fikiran-panjang")
    g.get_by_role("button", name=re.compile("kenduri kahwin")).last.locator("span").first.evaluate("(e, x) => { e.textContent = x; }", asal_teks)
    t.tekan("Sumber (3)")
    t.nampak("Andaian yang dipakai")
    t.nampak("Kos sebungkus: RM2")
    t.nampak("Contoh laman harga")
    tutup = g.locator("dialog").get_by_role("button", name="Tutup", exact=True)
    assert g.evaluate("()=>document.activeElement.tagName") == "H2", "tajuk panel menerima fokus, bukan butang tutup"
    g.set_viewport_size({"width": t.lebar, "height": 420})  # panel lebih panjang daripada skrin
    y = tutup.bounding_box()["y"]
    g.evaluate("()=>{const d=document.querySelector('dialog');d.scrollTop=d.scrollHeight}")
    assert g.evaluate("()=>document.querySelector('dialog').scrollTop") > 20 and abs(tutup.bounding_box()["y"] - y) < 2, "butang tutup mesti kekal bila panel diskrol"
    t.simpan("panel-skrol")
    g.set_viewport_size(asal)
    g.wait_for_timeout(100)
    t.kontras("kuasa-sumber")
    t.simpan("kuasa-sumber")
    # jualan sebenar: dicatat dalam sembang, kemudian dilihat, diubah dan dipadam
    g.goto(s.url + "/")
    t.nampak("Hai Faz")
    t.tanya("Catat: hari ini jual 12 bungkus nasi lemak, belanja RM30. Rancangan 20 sehari.")
    t.nampak("Jualan dicatat:")
    t.simpan("jualan-sembang")
    t.tekan("Buka menu")
    t.tekan("Catatan jualan")
    t.nampak("nasi lemak: 12 terjual")
    t.nampak("Belanja RM30. Rancangan 20 sehari")
    t.kontras("jualan")
    t.simpan("jualan")
    t.tekan("Ubah catatan nasi lemak")
    g.get_by_label("Bilangan terjual").fill("banyak")
    t.tekan("Simpan")
    t.nampak("Bilangan terjual mesti nombor.")
    g.get_by_label("Bilangan terjual").fill("1500")
    t.simpan("jualan-ubah")
    t.tekan("Simpan")
    t.nampak("nasi lemak: 1,500 terjual")
    t.tekan("Padam catatan nasi lemak")
    t.nampak("Padam catatan ini?")
    g.locator("dialog").get_by_role("button", name="Padam", exact=True).click()
    t.nampak("Belum ada catatan.")
    # lampir gambar: PNG besar dengan latar lut sinar, dikecilkan dalam pelayar, dihantar tanpa teks, dan tidak kekal selepas dijawab
    g.goto(s.url + "/")
    t.nampak("Hai Faz")
    png = base64.b64decode(g.evaluate("""() => { const k = document.createElement("canvas"); k.width = 2400; k.height = 3000; const c = k.getContext("2d"); c.lineWidth = 30; c.strokeRect(200, 200, 2000, 2600); c.font = "300px sans-serif"; c.fillText("BURGER", 500, 700); c.beginPath(); c.arc(1200, 1500, 500, 0, 7); c.stroke(); c.font = "120px sans-serif"; c.fillText("RM8.50", 1000, 2500); return k.toDataURL("image/png").split(",")[1]; }"""))
    g.locator("input[type=file]").set_input_files({"name": "rosak.png", "mimeType": "image/png", "buffer": b"bukan gambar"})
    t.nampak("Gambar ini tidak boleh dibaca.")
    g.locator("input[type=file]").set_input_files({"name": "lakaran.png", "mimeType": "image/png", "buffer": png})
    g.get_by_alt_text("Gambar yang akan dihantar").wait_for()
    t.nampak("Jangan hantar IC")
    for nama, w, h in TELEFON:
        g.set_viewport_size({"width": w, "height": h})
        t.simpan("gambar-lampir-" + nama)
    g.set_viewport_size(asal)
    t.kontras("gambar-lampir")
    t.tekan("Buang gambar")
    assert g.get_by_role("button", name="Hantar").is_disabled(), "tiada teks dan tiada gambar"
    g.locator("input[type=file]").set_input_files({"name": "lakaran.png", "mimeType": "image/png", "buffer": png})
    g.get_by_alt_text("Gambar yang akan dihantar").wait_for()
    t.tekan("Hantar")
    g.get_by_alt_text("Gambar anda").wait_for()
    t.nampak("Melihat gambar")
    t.simpan("gambar-kemajuan")
    t.nampak("Nak saya tulis semula ayat posternya?")
    g.get_by_alt_text("Gambar anda").wait_for()  # kekal dalam telefon ini selepas jawapan sampai
    assert not g.get_by_text("[1 gambar").count() and not g.get_by_text("Gambar tiada pada peranti ini").count()
    t.kontras("gambar-jawapan")
    t.simpan("gambar-jawapan")
    t.tekan("Sumber (2)")
    t.nampak("Burger daging: RM8.50")
    t.kontras("gambar-sumber")
    t.simpan("gambar-sumber")
    ruangan = g.url
    g.reload()
    g.get_by_alt_text("Gambar anda").wait_for()
    t.nampak("Nak saya tulis semula ayat posternya?")
    kira = """async () => { const d = await new Promise((r) => { const o = indexedDB.open("roumlab-gambar", 1); o.onsuccess = () => r(o.result); }); const n = await new Promise((r) => { const q = d.transaction("gambar").objectStore("gambar").getAllKeys(); q.onsuccess = () => r(q.result); }); d.close(); return n; }"""
    kunci = g.evaluate(kira)
    assert len(kunci) == 1 and "menunggu" not in kunci[0], kunci
    g.evaluate("""() => new Promise((r) => { const o = indexedDB.deleteDatabase("roumlab-gambar"); o.onsuccess = r; })""")  # peranti lain
    g.reload()
    t.nampak("Gambar tiada pada peranti ini")
    t.simpan("gambar-tiada")
    g.goto(s.url + "/")
    g.locator("input[type=file]").set_input_files({"name": "lakaran.png", "mimeType": "image/png", "buffer": png})
    t.tekan("Hantar")
    t.nampak("Nak saya tulis semula ayat posternya?")
    assert len(g.evaluate(kira)) == 1
    # ubah mesej bergambar, kemudian telefon memuat semula halaman sebelum jawapan sampai
    lama = g.evaluate(kira)
    t.tekan("Ubah mesej")
    g.get_by_alt_text("Gambar yang akan dihantar").wait_for()
    assert "[1 gambar" not in g.get_by_label(SOALAN).input_value()
    t.tanya("Untuk kedai burger saya")
    t.nampak(re.compile(r"^[1-9] saat$"))
    g.reload()
    t.nampak("Nak saya tulis semula ayat posternya?")
    g.get_by_alt_text("Gambar anda").wait_for()
    t.nampak("Untuk kedai burger saya")
    kini = g.evaluate(kira)
    assert len(kini) == 1 and kini != lama and "menunggu" not in kini[0], (lama, kini)
    # padam ruangan daripada menu: yang lain dahulu, kemudian yang sedang dibuka
    t.tekan("Buka menu")
    padam = g.get_by_role("button", name=re.compile("^Padam ruangan "))
    padam.first.wait_for()
    n = padam.count()
    t.kontras("menu-padam")
    t.simpan("menu-padam")
    padam.last.click()
    t.nampak("Padam ruangan ini?")
    t.simpan("menu-padam-sah")
    t.tekan("Padam ruangan")
    g.wait_for_timeout(500)
    assert padam.count() == n - 1 and "/ruangan/" in g.url
    padam.first.click()
    t.tekan("Padam ruangan")
    t.nampak("Hai Faz")
    assert g.evaluate(kira) == [], "gambar ruangan yang dipadam mesti dibuang"
    t.tekan("Buka menu")
    t.tekan("Log keluar")
    g.wait_for_timeout(800)
    assert g.evaluate(kira) == [], "gambar mesti dibuang semasa log keluar"


def aliran_gerakan(t, s):
    """Jawapan baharu muncul sebaris demi sebaris, lengkap selepasnya, tidak mengubah susun atur, dan jawapan lama tidak bergerak. Pil bar bawah meluncur dari tab sebelumnya."""
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    g.emulate_media(reduced_motion="no-preference")
    baris = g.locator("article p span.animate-baris")
    ukur = """()=>{const p=[...document.querySelectorAll('article')].at(-1).querySelector('p.whitespace-pre-wrap');return {tinggi:p.offsetHeight,teks:p.textContent,baris:p.querySelectorAll('span').length}}"""
    t.tanya("Buat caption kek, harga RM20")
    baris.first.wait_for()
    semasa = g.evaluate(ukur)
    if t.gambar:
        g.screenshot(path=os.path.join(t.gambar, "%d-gerakan.png" % t.lebar))
    baris.first.wait_for(state="detached", timeout=4000)
    selepas = g.evaluate(ukur)
    assert semasa["baris"] >= 2 and selepas["baris"] == 0, (semasa, selepas)
    assert semasa["teks"] == selepas["teks"] and semasa["tinggi"] == selepas["tinggi"], (semasa, selepas)
    g.get_by_text("Maklumat penyelidikan sahaja").last.wait_for()
    t.butang("Jawapan ini membantu").wait_for()
    asal = g.viewport_size
    g.set_viewport_size({"width": t.lebar, "height": 420})  # jawapan lebih tinggi daripada skrin: dibuka dari permulaannya
    t.tanya("Satu lagi caption kek")
    baris.first.wait_for()
    g.wait_for_timeout(300)
    atas = g.evaluate("()=>{const a=[...document.querySelectorAll('article')].at(-1).getBoundingClientRect();return [a.top,innerHeight]}")
    assert 0 < atas[0] < atas[1] * 0.6, "permulaan jawapan mesti nampak: %s" % atas
    baris.first.wait_for(state="detached", timeout=4000)
    g.set_viewport_size(asal)
    g.reload()
    g.get_by_text("Kek lembut").nth(1).wait_for()
    assert not baris.count(), "jawapan lama tidak patut bergerak"
    g.get_by_role("navigation", name="Bar bawah").get_by_role("link", name="Dokumen").click()
    pil = g.locator("nav .animate-luncur")
    g.get_by_role("link", name="Dokumen", exact=True).and_(g.locator("[aria-current=page]")).wait_for()
    assert pil.evaluate("e=>e.style.getPropertyValue('--dari')") == "-2", "pil mesti bermula dari tab Sembang"
    g.wait_for_timeout(400)
    a, b = pil.bounding_box(), g.locator("nav [aria-current=page]").bounding_box()
    assert abs(a["x"] - b["x"]) < 1 and abs(a["width"] - b["width"]) < 1, (a, b)


def aliran_musim(t, s):
    """Ayat skrin utama ikut masa dan perayaan, hiasan ikut musim, dan hiasan hilang bila menaip atau dimatikan."""
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Jom mulakan perjalanan bisnes awak sekarang.")  # belum pernah bertanya
    t.tanya("Buat caption kek, harga RM20")
    t.nampak("Kek lembut")
    g.emulate_media(reduced_motion="no-preference")
    for kini, ayat, hias in (("2027-06-15T08:00", "Pagi baru, idea baru?", "bintang"), ("2027-06-15T13:00", "Macam mana bisnes hari ini?", "bintang"), ("2027-06-15T17:00", "Ada rancangan nak diuji?", "bintang"),
                             ("2027-06-15T22:00", "Jom rancang untuk esok.", "bintang"), ("2027-01-02T09:00", "Selamat Tahun Baru!", "percik"), ("2027-02-06T09:00", "Selamat Tahun Baru Cina!", "sakura"),
                             ("2027-02-15T09:00", "Selamat berpuasa.", "sabit"), ("2027-03-01T09:00", "Raya makin dekat.", "sabit"), ("2027-03-10T09:00", "Pagi baru, idea baru?", "sabit"), ("2027-03-12T09:00", "Selamat Hari Raya!", "sabit"),
                             ("2027-04-10T09:00", "Pagi baru, idea baru?", "kelopak"), ("2027-08-31T09:00", "Selamat Hari Merdeka!", "merdeka"), ("2027-09-16T09:00", "Selamat Hari Malaysia!", "merdeka"),
                             ("2027-10-28T09:00", "Selamat Deepavali!", "diya"), ("2027-12-25T09:00", "Selamat Hari Krismas!", "salji"), ("2026-12-28T09:00", "Tahun baru makin dekat.", "salji"), ("2028-02-01T09:00", "Pagi baru, idea baru?", "bintang")):
        g.clock.set_fixed_time(kini)
        g.goto(s.url + "/")
        t.nampak(ayat)
        g.locator("[data-hiasan=%s]" % hias).wait_for(state="attached")
        if t.gambar and hias != "bintang" or "22:00" in kini:
            g.wait_for_timeout(300)
            g.screenshot(path=os.path.join(t.gambar or "/tmp", "%d-musim-%s.png" % (t.lebar, kini[:10])))
    # salji (Faz 2026-12-28): turun, terkumpul di atas kotak taip, dan ikut setiap tema
    tebal = "()=>Number(document.querySelector('[data-timbunan]').dataset.tebal)"
    g.clock.set_fixed_time("2026-12-28T09:00")
    for nama in ("cerah", "gelap", "neon"):
        g.evaluate("n=>localStorage.setItem('tema',n)", nama)
        g.goto(s.url + "/")
        g.locator("[data-timbunan]").wait_for(state="attached")
        g.wait_for_timeout(300)
        mula = g.evaluate(tebal)
        assert mula, "tiada salji pada kotak taip: " + nama
        g.wait_for_function("m=>{const d=document.querySelector('[data-timbunan]').dataset;return Number(d.tebal)>m||Number(d.runtuh)>0}", arg=mula, timeout=20000)  # terkumpul, atau sudah cukup berat lalu runtuh
        g.wait_for_timeout(2500 if t.gambar else 0)
        if t.gambar:
            g.screenshot(path=os.path.join(t.gambar, "%d-salji-%s.png" % (t.lebar, nama)))
    g.wait_for_function("()=>Number(document.querySelector('[data-timbunan]').dataset.runtuh)>0", timeout=90000)  # timbunan yang berat menggelongsor
    for i in range(6 if t.gambar else 0):
        g.screenshot(path=os.path.join(t.gambar, "%d-runtuh-%d.png" % (t.lebar, i)))
        g.wait_for_timeout(120)
    # suis: salji bergerak walaupun telefon meminta kurang gerakan (Faz 2026-12-28)
    g.emulate_media(reduced_motion="reduce")
    g.goto(s.url + "/")
    g.wait_for_timeout(300)
    mula = g.evaluate(tebal)
    g.wait_for_timeout(1200)
    assert g.evaluate(tebal) == mula, "salji bergerak walaupun telefon meminta kurang gerakan"
    g.evaluate("localStorage.setItem('tema','cerah')")
    g.goto(s.url + "/tetapan")
    g.get_by_role("checkbox", name=re.compile("^Salji sentiasa bergerak")).click()
    g.goto(s.url + "/")
    g.wait_for_timeout(300)
    mula = g.evaluate(tebal)
    g.wait_for_function("m=>Number(document.querySelector('[data-timbunan]').dataset.tebal)!==m", arg=mula, timeout=20000)
    if t.gambar:
        g.wait_for_timeout(9000)
        g.screenshot(path=os.path.join(t.gambar, "%d-huruf.png" % t.lebar))
    g.emulate_media(reduced_motion="no-preference")
    assert g.locator("[data-topi]").count() == 2, "topi pada logo dan sapaan tiada semasa musim salji"
    g.get_by_label(SOALAN).click()  # kanvas tidak menghalang sentuhan
    g.get_by_label(SOALAN).fill("Berapa")
    g.wait_for_timeout(700)
    assert not g.locator("canvas.opacity-0").count(), "salji pudar semasa menaip"
    g.get_by_label(SOALAN).press("Enter")
    g.locator("canvas[data-timbunan].opacity-0").wait_for(state="attached")  # pudar selepas hantar
    g.evaluate("localStorage.removeItem('tema')")
    g.clock.set_fixed_time("2028-02-01T09:00")
    g.goto(s.url + "/")
    hiasan = g.locator("[data-hiasan]")
    teks = g.locator("h1").bounding_box()
    kotak = hiasan.bounding_box()
    assert kotak["y"] + kotak["height"] <= teks["y"] + 4, "hiasan sampai ke teks: %s %s" % (kotak, teks)
    g.get_by_label(SOALAN).fill("Berapa")
    g.locator("[data-hiasan].opacity-0").wait_for(state="attached")
    g.goto(s.url + "/tetapan")
    g.get_by_role("checkbox", name=re.compile("^Hiasan musim")).click()
    g.goto(s.url + "/")
    t.nampak("Hai Faz")
    assert not hiasan.count() and not g.locator("[data-topi]").count(), "suis Hiasan musim tidak mematikan hiasan"


TELEFON = (("se-lama", 320, 568), ("iphone-se", 375, 667), ("iphone-13-mini", 375, 812), ("iphone-13", 390, 844), ("iphone-13-safari", 390, 664), ("pixel", 412, 915), ("iphone-besar", 430, 932), ("melintang", 844, 390), ("tablet", 768, 1024))


def aliran_saiz(t, s):
    """Setiap saiz telefon: tiada yang melimpah, dan kotak taip serta bar disorok semasa membaca perbualan panjang."""
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    t.tanya("Buat caption kek, harga RM20")
    t.nampak("Kek lembut")
    t.tanya("cuaca esok di Kajang")
    t.nampak("24 hingga 32 darjah")
    t.tanya("Satu lagi caption kek")
    g.get_by_text("Kek lembut").nth(1).wait_for()
    t.tanya("Tulis caption kek ketiga")  # cukup panjang untuk diskrol pada skrin paling tinggi
    g.get_by_text("Kek lembut").nth(2).wait_for()
    ruangan, asal = g.url, g.viewport_size
    kotak = g.get_by_label(SOALAN)
    bar = g.get_by_role("navigation", name="Bar bawah")
    skrol = lambda y: g.evaluate("y=>{const m=document.querySelector('main');m.scrollTop=y<0?m.scrollHeight:y}", y)
    for nama, w, h in TELEFON:
        g.set_viewport_size({"width": w, "height": h})
        for laluan in ("/", "/projek", "/tetapan", "/penggunaan"):
            g.goto(s.url + laluan)
            g.locator("h1").first.wait_for()
            t.simpan("saiz-%s-%s" % (nama, laluan[1:] or "mula"))
        g.goto(ruangan)
        g.get_by_text("Kek lembut").nth(1).wait_for()
        kotak.wait_for()
        t.simpan("saiz-%s-hujung" % nama)
        tajuk = g.get_by_role("heading", level=1)
        ayat = lambda: g.evaluate("()=>document.querySelector('main').scrollTop")
        assert g.evaluate("()=>{const k=[...document.querySelectorAll('article')].at(-1).getBoundingClientRect(),b=document.querySelector('textarea').getBoundingClientRect();return k.bottom<=b.top+1}"), nama + ": mesej terakhir tertutup oleh kotak taip"
        skrol(60)
        g.wait_for_timeout(100)
        skrol(150)  # ke bawah: tajuk, kotak dan bar hilang
        for x in (kotak, bar, tajuk):
            x.wait_for(state="hidden")
        t.simpan("saiz-%s-baca" % nama)
        skrol(120)  # ke atas sedikit: semuanya kembali di tempat yang sama
        for x in (kotak, bar, tajuk):
            x.wait_for()
        assert ayat() == 120, nama + ": skrin melompat apabila kotak muncul"
        t.simpan("saiz-%s-muncul" % nama)
        g.get_by_role("button", name="Ke mesej terkini").click()
        kotak.wait_for()
        g.get_by_role("button", name="Ke mesej terkini").wait_for(state="hidden")
        skrol(100)
        g.wait_for_timeout(100)
        skrol(150)
        kotak.wait_for(state="hidden")
        skrol(-1)
        kotak.wait_for()
        skrol(100)
        g.wait_for_timeout(100)
        kotak.fill("belum siap taip")
        g.wait_for_timeout(100)
        assert ayat() == 100, nama + ": menaip menarik skrin ke hujung"
        skrol(150)
        g.wait_for_timeout(100)
        assert kotak.is_visible() and kotak.input_value() == "belum siap taip", nama + ": kotak hilang semasa menaip"
    g.set_viewport_size(asal)


def aliran_tetapan(t, s):
    """Langkah kerja, tema, saiz teks dan muat turun data saya."""
    g = t.g
    t.daftar(s, memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.nampak("Emel disahkan")
    t.masuk()
    t.nampak("Hai Faz")
    kotak, hantar, dihantar = g.get_by_label(SOALAN), g.get_by_role("button", name="Hantar", exact=True), []
    g.on("request", lambda r: dihantar.append(r.post_data or ""))
    kotak.fill("Buat poster kek, WhatsApp 012-3456789, bayar akaun Maybank 164012345678")
    t.nampak("Ada nombor akaun bank dan nombor telefon. Sorok atau buang dahulu, kemudian boleh hantar.")
    assert hantar.is_disabled(), "hantar patut disekat"
    kotak.press("Enter")
    t.simpan("sekat-sembang")
    assert "/ruangan/" not in g.url and not any("3456789" in x or "164012345678" in x for x in dihantar), "nombor sudah meninggalkan telefon"
    t.tekan("Sorok")
    assert kotak.input_value() == "Buat poster kek, WhatsApp [nombor telefon], bayar akaun Maybank [nombor akaun]"
    assert hantar.is_enabled()
    t.simpan("sekat-selepas")
    t.tanya("Berapa modal kedai makan kecil di Selangor?")
    t.nampak("Contoh jawapan ujian")
    ruangan = g.url
    assert not g.get_by_text("Gaji pembantu dapur").is_visible(), "maklumat sampingan patut disorok"
    t.simpan("bilik-langkah")
    t.tekan("5 langkah, 2 tiada data")
    t.nampak("Cari data: 12 angka ditemui")
    for x in ("Gaji pembantu dapur", "data khusus Selangor: tiada data", "RM500 sebulan", "Contoh sumber lama", "Status: Lapuk"):
        assert g.locator("dialog").get_by_text(x).first.is_visible(), "tiada dalam panel: " + x
    t.simpan("langkah")
    t.tekan("Tutup")
    g.locator("dialog").wait_for(state="detached")

    warna = "getComputedStyle(document.querySelector('main').parentElement).backgroundColor"
    besar = "parseFloat(getComputedStyle(document.documentElement).fontSize)"
    g.goto(s.url + "/tetapan")
    g.get_by_role("heading", name="Tetapan akaun").wait_for()
    assert g.evaluate(warna) == "rgb(247, 242, 251)", "lalai mesti ikut telefon (cerah)"
    g.emulate_media(color_scheme="dark")
    g.locator("html[data-tema=gelap]").wait_for()  # tema ikut telefon
    assert g.evaluate(warna) == "rgb(45, 41, 55)"

    def tema(nama):  # satu butang: tekan sehingga nama tema itu keluar
        butang = g.get_by_role("button", name="Tukar tema")
        for _ in range(4):
            if nama in butang.inner_text():
                return
            butang.click()
        assert nama in butang.inner_text(), "butang tema tidak sampai ke " + nama

    tema("Cerah")
    assert g.evaluate(warna) == "rgb(247, 242, 251)"
    g.emulate_media(color_scheme="light")
    tema("Malam Ungu")
    g.reload()
    g.get_by_role("heading", name="Tetapan akaun").wait_for()
    assert g.evaluate(warna) == "rgb(45, 41, 55)", "pilihan tema tidak diingat"
    t.simpan("gelap-tetapan-kod")
    fon = "()=>getComputedStyle(document.querySelector('h1')).fontFamily"
    assert "Oxanium" in g.evaluate(fon) and g.evaluate("()=>document.fonts.check('16px \"Oxanium Variable\"')"), "fon robot mesti hidup dari awal"
    suis = g.get_by_role("checkbox", name=re.compile("^Fon robot"))
    suis.click()
    assert "Oxanium" not in g.evaluate(fon), "suis Fon robot tidak mematikan fon"
    g.get_by_role("radio", name="Robot biru").click()
    g.reload()
    suis.wait_for()
    assert not suis.is_checked() and g.get_by_role("radio", name="Robot biru").get_attribute("aria-checked") == "true", "pilihan fon atau robot tidak diingat"
    t.simpan("fon-biasa-tetapan-kod")
    suis.click()
    semua = (("", "sembang"), (ruangan[len(s.url):], "bilik"), ("/projek", "projek"), ("/butiran", "butiran"), ("/memori", "memori"), ("/penggunaan", "penggunaan"), ("/keupayaan", "keupayaan"), ("/data-saya", "data-saya"), ("/privasi", "privasi"))
    for h, nama in semua:
        g.goto(s.url + h)
        g.locator("h1").first.wait_for()
        g.wait_for_timeout(200)
        t.kontras("gelap-" + nama)
        t.simpan("gelap-" + nama)
    g.goto(ruangan)
    t.tekan("5 langkah, 2 tiada data")
    t.kontras("gelap-langkah")
    t.simpan("gelap-langkah")
    t.tekan("Tutup")
    t.tekan("Buka menu")
    t.nampak("Baki:")
    t.kontras("gelap-menu")
    t.simpan("gelap-menu")
    g.goto(s.url + "/tetapan")
    tema("Malam Neon")
    g.reload()
    g.get_by_role("heading", name="Tetapan akaun").wait_for()
    assert g.evaluate(warna) == "rgb(21, 16, 32)", "Malam Neon tidak diingat"
    t.kontras("neon-tetapan")
    t.simpan("neon-tetapan-kod")
    for h, nama in semua:
        g.goto(s.url + h)
        g.locator("h1").first.wait_for()
        g.wait_for_timeout(200)
        t.kontras("neon-" + nama)
        t.simpan("neon-" + nama)
    g.emulate_media(media="print")
    assert g.evaluate(warna) == "rgb(247, 242, 251)", "cetakan mesti cerah"
    g.emulate_media(media="screen")
    g.goto(s.url + "/tetapan")
    tema("Cerah")
    t.tekan("Lebih besar")
    assert g.evaluate(besar) == 16 * 1.3, "saiz teks tidak berubah"
    t.simpan("besar-tetapan-kod")
    for h, nama in semua:
        g.goto(s.url + h)
        g.locator("h1").first.wait_for()
        g.wait_for_timeout(200)
        t.kontras("cerah-" + nama)
        t.simpan("besar-" + nama)
    g.goto(s.url + "/data-saya")
    t.isi("Kata laluan", "salah")
    t.tekan("Muat turun")
    t.nampak("Kata laluan tidak betul.")
    t.isi("Kata laluan", KATA)
    with g.expect_download() as d:
        t.tekan("Muat turun")
    with open(d.value.path(), encoding="utf-8") as f:
        teks = f.read()
    for x in ("faz@contoh.my", "== Ruangan ==", "Soalan: Berapa modal kedai makan kecil", "RM13.50 hingga RM18.20", "Gaji pembantu dapur", "Persetujuan: Terma Penggunaan"):
        assert x in teks, "tiada dalam fail data: " + x
    assert "scrypt" not in teks
    t.nampak("Fail sudah dimuat turun.")

    # "Bantu RoumLab belajar" tidak wujud dalam skrin sehingga suisnya dihidupkan dalam bilik kerja
    g.goto(s.url + "/tetapan")
    t.nampak("Memori agent")
    assert not g.get_by_text("Bantu RoumLab belajar").count(), "ciri yang belum dibuka tidak patut kelihatan"
    hantar = "([p, b]) => fetch(p, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(b)}).then(r => r.status)"
    assert g.evaluate(hantar, ["/api/admin/masuk", {"token": TOKEN}]) < 300
    assert g.evaluate(hantar, ["/api/admin/switches", {"name": "learning", "on": True}]) < 300
    g.reload()
    suis = g.get_by_role("checkbox", name=re.compile("Bantu RoumLab belajar"))
    suis.wait_for()
    assert not suis.is_checked(), "lalai mesti mati"
    suis.click()
    g.get_by_role("checkbox", name=re.compile("^Fon robot"), checked=True).wait_for()
    suis.scroll_into_view_if_needed()
    t.simpan("tetapan-belajar")
    t.kontras("tetapan-belajar")
    g.reload()
    suis.wait_for()
    assert suis.is_checked(), "pilihan tidak kekal"


def aliran_tanpa_model(t, s):
    g = t.g
    t.daftar(s, "b@contoh.my", "B", memori=False)
    t.nampak("Semak emel anda")
    g.goto(s.pautan())
    t.tekan("Sahkan emel")
    t.masuk("b@contoh.my")
    t.tanya("Pasaran kedai makan kecil di Selangor?")
    t.nampak("Agent belum disambung")
    ruangan = g.url
    t.pautan("Sembang")
    t.tanya("Kira modal dan untung nasi lemak.")
    t.nampak("Agent belum disambung")
    assert g.url == ruangan, "ruangan kosong mesti dipakai semula"
    g.context.clear_cookies()
    t.tekan("Hantar semula")
    t.nampak("Sesi anda sudah tamat")
    t.masuk("b@contoh.my")
    g.wait_for_url(ruangan)
    db = sqlite3.connect(os.path.join(s.folder, "a.db"))
    with db:
        db.executemany("INSERT INTO users (id, email, created_at, verified_at) VALUES (?, ?, '2026', '2026')", [(uuid.uuid4().hex, "u%d@contoh.my" % i) for i in range(50)])
    db.close()
    g.context.clear_cookies()
    t.daftar(s, "c@contoh.my", "C", memori=False)
    t.nampak("Beta sudah penuh")
    t.simpan("beta-penuh")


def _masuk_bilik(t, s):
    g = t.g
    g.goto(s.url + "/internal")
    t.isi("Token admin", "token-salah")
    t.tekan("Masuk")
    t.nampak("Token tidak betul.")
    t.simpan("dalaman-masuk")
    t.isi("Token admin", TOKEN)
    t.tekan("Masuk")
    t.g.locator("#fazBar").get_by_text("perlukan awak").wait_for()
    assert "token" not in g.url, "token dalam alamat"


def _bahagian(t, nama):
    t.g.locator("#nav").get_by_role("button", name=re.compile(r"^%s\s*\d*$" % nama)).click()


def _semak_bilik(t, nama):
    """Telefon dan desktop, cerah dan malam: tiada yang melimpah, kontras cukup, gambar disimpan."""
    g, asal = t.g, t.g.viewport_size
    for rupa in ("cerah", "malam"):
        t.simpan("%s-%s" % (nama, rupa))
        t.kontras("%s-%s" % (nama, rupa))
        g.locator("#rupa").click()
    g.set_viewport_size({"width": 1366, "height": 860})
    g.wait_for_timeout(200)
    t.simpan(nama + "-desktop")
    t.kontras(nama + "-desktop")
    if g.evaluate("$('isi').scrollWidth > $('isi').clientWidth + 1"):
        t.isu.append(nama + " melimpah di desktop")
    g.set_viewport_size(asal)
    g.wait_for_timeout(150)
    if g.evaluate("$('isi').scrollWidth > $('isi').clientWidth + 1"):
        t.isu.append(nama + " melimpah di telefon")


def aliran_dalaman(t, s):
    """Bilik dalaman (Faz 2026-12-27): keputusan jabatan, benang, profil, ujian automatik dan pengajaran, data, akaun, sembang dan log keluar, dengan model dan penyemak palsu."""
    g = t.g
    _masuk_bilik(t, s)
    assert g.locator("#perlu > li").count() == 2, g.locator("#perlu").inner_text()
    t.nampak("Laporan pagi")
    _semak_bilik(t, "dalaman-hari")
    satu = g.locator("#perlu > li").first
    tajuk = satu.locator("p").first.inner_text().rstrip("?")
    satu.get_by_role("button", name="Setuju").click()
    t.nampak("Kerja yang awak luluskan")
    g.locator("#kerja").get_by_text(tajuk).wait_for()
    assert "Misi RoumLab" in g.evaluate("J.isu.find(i => i.arahan).arahan")
    t.simpan("dalaman-hari-kerja")
    g.locator("#kerja").get_by_role("button", name="Sudah siap").click()
    g.locator("#kerjaBhg").wait_for(state="hidden")
    _bahagian(t, "Jabatan")
    g.locator("#tapis").get_by_role("button", name="Selesai").click()
    g.locator("#senaraiIsu .isuB").get_by_text(tajuk).wait_for()
    g.locator("#tapis").get_by_role("button", name="Semua").click()
    g.locator(".isuB").first.click()
    g.locator("#senaraiIsu .benang").get_by_text("Perlu Faz:").wait_for()
    _semak_bilik(t, "dalaman-jabatan")
    g.locator("#semuaJabatan").get_by_role("button", name="Product").click()
    g.locator("#s-profil").get_by_text("Skill saya").wait_for()
    t.tekan("Folder")
    t.nampak("Folder ini masih kosong.")
    g.get_by_text("Tentang jabatan ini").click()
    t.butang("Salin arahan jabatan").wait_for()
    _semak_bilik(t, "dalaman-profil")
    _bahagian(t, "Ujian")
    t.nampak("Belum pernah dijalankan.")
    t.nampak("Tahap 1 daripada 5")
    t.tekan("Uji 20 soalan")
    t.butang("Berhenti").wait_for()
    t.butang("Uji 20 soalan").wait_for(timeout=180000)
    g.locator("#hasil").get_by_text("daripada 20 jawapan lulus").wait_for()
    g.locator("#punca").get_by_text("Jawapan terlalu umum").wait_for()
    ajar = g.locator("#ajar")
    ajar.get_by_role("button", name="Setuju").wait_for()
    g.get_by_text("Tanda contoh seterusnya").click()
    g.locator("#citarasa").get_by_role("button", name="Bagus").click()
    t.nampak("1 daripada 10 contoh sudah ditanda.")
    _semak_bilik(t, "dalaman-ujian")
    ajar.get_by_role("button", name="Setuju").click()
    ajar.get_by_text("Sedang dipakai agent.").wait_for()
    ajar.get_by_role("button", name="Undurkan").click()
    ajar.get_by_text("Diundurkan.").wait_for()
    _bahagian(t, "Jabatan")
    g.locator("#semuaJabatan").get_by_role("button", name="Product").click()
    t.tekan("Folder")
    with g.expect_download() as d:
        g.locator("#s-profil").get_by_role("button", name="Muat turun").first.click()
    assert "15 daripada 20" in open(d.value.path(), encoding="utf-8").read()
    _bahagian(t, "Data")
    g.locator("#kpis").get_by_text("Akaun disahkan").wait_for()
    g.locator("#industri summary").first.click()
    for lipat in ("Apa yang ditanya", "Skill yang hidup", "Data daripada pengguna"):
        g.locator("#s-data").get_by_text(lipat, exact=True).click()
    t.nampak("Dimatikan sehingga peguam setuju")
    _semak_bilik(t, "dalaman-data")
    g.locator("#keselamatan > summary").click()
    t.nampak("Token bilik kerja salah")
    g.locator("#akaun > summary").click()
    t.butang("Henti kecemasan AI").wait_for()
    t.tekan("Ujian malam: hidup. Matikan")
    t.butang("Ujian malam: mati. Hidupkan").click()
    t.butang("Ujian malam: hidup. Matikan").wait_for()
    with g.expect_download() as d:
        t.tekan("Muat turun sandaran")
    sandaran = d.value.path()
    assert d.value.suggested_filename.endswith(".roumlab"), d.value.suggested_filename
    t.nampak("Sandaran dimuat turun:")
    g.get_by_text("Pulihkan daripada sandaran").click()
    t.tekan("Pulihkan")
    t.nampak("Pilih fail sandaran dahulu.")
    g.once("dialog", lambda x: x.accept())
    g.locator("#sandFail").set_input_files(sandaran)
    t.tekan("Pulihkan")
    t.nampak("Dipulihkan daripada sandaran")
    t.nampak("Salinan sebelum pemulihan lepas")
    t.simpan("dalaman-akaun")
    t.kontras("dalaman-akaun")
    _bahagian(t, "Sembang")
    t.isi("Soalan ujian", "Berapa modal kedai makan?")
    t.tekan("Hantar")
    log = g.locator("#ujiLog")
    log.get_by_text("token masuk").wait_for()
    log.get_by_text("Angka dan sumber").click()
    log.get_by_role("textbox").fill("Terlalu ringkas")
    log.get_by_role("button", name="Tak kena").click()
    log.get_by_text("Disimpan.").wait_for()
    _semak_bilik(t, "dalaman-sembang")
    t.tekan("Ujian lepas")
    g.locator("#ujiTapis").get_by_role("button", name="Tak kena").click()
    senarai = g.locator("#ujiSenarai")
    senarai.get_by_text("Berapa modal kedai makan?").wait_for()
    assert senarai.get_by_role("textbox").input_value() == "Terlalu ringkas"
    g.locator("#ujiTapis").get_by_role("button", name="Bagus").click()
    t.nampak("Belum ada ujian.")
    t.tekan("Log keluar")
    g.get_by_label("Token admin").wait_for()
    g.goto(s.url + "/internal")
    g.get_by_label("Token admin").wait_for()


def aliran_dalaman_tanpa_model(t, s):
    g = t.g
    _masuk_bilik(t, s)
    _bahagian(t, "Data")
    t.nampak("Claude belum disambung")
    _bahagian(t, "Ujian")
    t.nampak("jadi ujian belum boleh dijalankan")
    assert t.butang("Uji 20 soalan").is_disabled()
    _bahagian(t, "Sembang")
    for q, x in (("Berapa sewa cafe kecil di Selangor?", "Fakta, pratonton tanpa Claude"), ("Berapa modal bengkel motor?", "Tiada data dalam pangkalan"), ("Buat caption kedai kek", "Kerja, pratonton tanpa Claude")):
        t.isi("Soalan ujian", q)
        t.tekan("Hantar")
        g.locator("#ujiLog").get_by_text(x).first.wait_for()
    t.simpan("dalaman-pratonton")


def main():
    p = argparse.ArgumentParser(description="Ujian skrin RoumLab")
    p.add_argument("--lebar", type=int, nargs="*", default=[390, 360])
    p.add_argument("--aliran", help="satu aliran sahaja, contoh aliran_tetapan")
    p.add_argument("--gambar", help="folder untuk tangkapan skrin (di luar repo)")
    a = p.parse_args()
    if a.gambar:
        os.makedirs(a.gambar, exist_ok=True)
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    gagal = 0
    with sync_playwright() as pw:
        pelayar = pw.chromium.launch(executable_path=chrome)
        for lebar in a.lebar:
            for mod, aliran in (("contoh", aliran_akaun), ("saluran", aliran_memori), ("contoh", aliran_musim), ("contoh", aliran_projek), ("contoh", aliran_laporan), ("contoh", aliran_english), ("contoh", aliran_tetapan), ("contoh", aliran_kerja), ("contoh", aliran_kuasa), ("contoh", aliran_saiz), ("contoh", aliran_gerakan), ("tiada", aliran_tanpa_model),
                                ("saluran", aliran_dalaman), ("tiada", aliran_dalaman_tanpa_model)):
                if a.aliran and aliran.__name__ != a.aliran:
                    continue
                isu, s = [], Pelayan(mod)
                t = Telefon(pelayar, lebar, a.gambar, isu, "en-US" if aliran is aliran_english else "ms-MY")
                try:
                    aliran(t, s)
                except Exception:
                    isu.append(traceback.format_exc()[-900:])
                    if a.gambar:
                        t.g.screenshot(path=os.path.join(a.gambar, "%d-%s-GAGAL.png" % (lebar, aliran.__name__)))
                finally:
                    s.tutup()
                print("%s %s pada %d px" % ("GAGAL" if isu else "LULUS", aliran.__name__, lebar))
                for i in dict.fromkeys(isu):
                    print("  - " + i)
                gagal += bool(isu)
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
