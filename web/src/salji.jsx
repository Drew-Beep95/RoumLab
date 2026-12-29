// Salji skrin utama (Faz 2026-12-28): turun dari atas, melepasi belakang teks, dan terkumpul di atas kotak taip. Dilukis sendiri pada dua kanvas:
// `langit` di belakang teks, dan `timbunan` di atas bibir kotak taip. Bila timbunan berat, sebahagiannya menggelongsor ke kiri atau kanan dan jatuh; sisi, saat dan banyaknya berbeza setiap kali. Kedua-duanya tidak boleh disentuh. Ia juga mendarat nipis di atas huruf ayat sapaan. Telefon yang meminta kurang gerakan mendapat gambar diam, kecuali pengguna menghidupkan "Salji sentiasa bergerak" dalam Tetapan.
import { useEffect, useRef } from "react";

const LANGKAH = 3; // piksel setiap lajur timbunan
const TINGGI = 20; // piksel paling tebal
const ATAS = 32; // piksel ruang timbunan di atas bibir kotak
const JEJARI = 28; // sudut kotak taip

const rawak = (a, b) => a + Math.random() * (b - a);
const zarah = (w, h, y) => {
  const nasib = Math.random(), lapis = nasib < 0.55 ? "darat" : nasib < 0.78 ? "belakang" : "depan"; // mendarat pada kotak, lalu di belakangnya, atau di depannya
  const dekat = Math.random() ** 2; // kebanyakan jauh: kecil, perlahan dan pudar
  return { lapis, x: rawak(-20, w + 20), y: y ?? rawak(-h, 0), r: 0.7 + dekat * 2.4, laju: 16 + dekat * 34, ayun: rawak(4, 14), fasa: rawak(0, 6.3), rentak: rawak(0.4, 1.1), pudar: 0.35 + dekat * 0.6 };
};
// Bibir kotak yang melengkung: jarak dari puncak kotak pada x.
const bibir = (x, w) => {
  const d = Math.min(x, w - x);
  return d >= JEJARI ? 0 : JEJARI - Math.sqrt(Math.max(0, JEJARI ** 2 - (JEJARI - d) ** 2));
};
// Tebal paling banyak pada x: beralun, dan menipis di sudut kerana salji menggelongsor.
const had = (x, w) => TINGGI * Math.min(1, Math.max(0, (Math.min(x, w - x) - 8) / 34)) * (0.66 + 0.22 * Math.sin(x / 31 + 0.6) + 0.12 * Math.sin(x / 13 + 1));
// Juntaian: di mana salji melimpah ke muka kotak [bahagian lebar, panjang, separuh lebar dalam piksel].
const JUNTAI = [[0.13, 6, 9], [0.24, 3, 7], [0.38, 8, 11], [0.52, 4, 8], [0.63, 7, 9], [0.79, 5, 10], [0.9, 3, 6]];
const juntai = (x, w) => JUNTAI.reduce((n, [p, d, l]) => n + d * Math.exp(-(((x - p * w) / l) ** 2)), 0);

const PECUT = 60; // piksel sesaat kuasa dua semasa menggelongsor
const GRAVITI = 520;

// Bentuk atas huruf: bagi setiap lajur, y piksel dakwat paling atas. Huruf dilukis semula pada kanvas tersembunyi di tempat yang sama.
function bentukHuruf(el, asal) {
  const g = getComputedStyle(el), r = el.getBoundingClientRect();
  const kanvas = Object.assign(document.createElement("canvas"), { width: Math.ceil(r.width), height: Math.ceil(r.height) });
  const c = kanvas.getContext("2d", { willReadFrequently: true });
  if (!kanvas.width || !kanvas.height) return [];
  c.font = `${g.fontWeight} ${g.fontSize} ${g.fontFamily}`;
  const julat = document.createRange(), jalan = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let n = jalan.nextNode(); n; n = jalan.nextNode()) {
    for (let i = 0; i < n.length; i++) {
      julat.setStart(n, i); julat.setEnd(n, i + 1);
      const k = julat.getClientRects()[0];
      if (k) c.fillText(n.data[i], k.left - r.left, k.top - r.top + c.measureText(n.data[i]).fontBoundingBoxAscent);
    }
  }
  const { data, width, height } = c.getImageData(0, 0, kanvas.width, kanvas.height);
  const baris = parseFloat(g.lineHeight) || height, lajur = [];
  for (let x = 0; x < width; x++) { // setiap baris teks ada permukaannya sendiri
    for (let mula = 0; mula < height; mula += baris) {
      for (let y = Math.floor(mula); y < Math.min(height, mula + baris * 0.62); y++) {
        if (data[(y * width + x) * 4 + 3] > 90) { lajur.push({ x: r.left - asal.left + x, y: r.top - asal.top + y, tebal: 0, had: parseFloat(g.fontSize) > 20 ? 6 : 2.6 /* huruf kecil: salji lebih nipis supaya mudah dibaca */ }); break; }
      }
    }
  }
  return lajur;
}

export function Salji({ berhenti, sentiasa }) {
  const langit = useRef(null);
  const sapaan = useRef(null);
  const timbunan = useRef(null);
  const henti = useRef(berhenti);
  useEffect(() => { henti.current = berhenti; }, [berhenti]);
  useEffect(() => {
    const a = langit.current, b = timbunan.current, rangka = a.parentElement;
    const kotak = rangka.querySelector("[data-kotak]");
    if (!kotak) return;
    const s0 = sapaan.current, cs = s0.getContext("2d");
    const ca = a.getContext("2d"), cb = b.getContext("2d");
    const diam = !sentiasa && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const skala = Math.min(2, window.devicePixelRatio || 1);
    let w = 0, h = 0, kiri = 0, lebar = 0, tebal = [], salji = [], bingkai = 0, dahulu = 0, masa = 0, nyata = 1, teks = [], butir = null, runtuh = null, ketul = [], muatan = rawak(0.6, 0.72), tinggi = 0, H = 0, kali = 0, huruf = new Map(), kunci = "", timbun = "#fff", bayang = "#ccc";

    const baca = () => { // warna ikut tema
      const g = getComputedStyle(document.documentElement);
      timbun = g.getPropertyValue("--salji-timbun").trim();
      bayang = g.getPropertyValue("--salji-bayang").trim();
      // satu butir bertepi lembut, dilukis sekali dan disalin bagi setiap zarah
      butir = Object.assign(document.createElement("canvas"), { width: 32, height: 32 });
      const c = butir.getContext("2d"), l = c.createRadialGradient(16, 16, 0, 16, 16, 16);
      l.addColorStop(0, "#000"); l.addColorStop(0.35, "rgb(0 0 0 / 0.9)"); l.addColorStop(1, "rgb(0 0 0 / 0)");
      c.fillStyle = g.getPropertyValue("--salji").trim(); c.fillRect(0, 0, 32, 32);
      c.globalCompositeOperation = "destination-in"; c.fillStyle = l; c.fillRect(0, 0, 32, 32);
    };
    const ukur = () => {
      const r = rangka.getBoundingClientRect(), k = kotak.getBoundingClientRect();
      w = r.width; h = k.top - r.top; kiri = k.left - r.left;
      teks = [...rangka.querySelectorAll("main h1, main p")].map((e) => e.getBoundingClientRect()).map((e) => [e.left - r.left - 4, e.top - r.top - 4, e.right - r.left + 4, e.bottom - r.top + 4]);
      H = r.height; // salji yang tidak mendarat terus turun hingga ke bawah skrin
      a.width = w * skala; a.height = H * skala; a.style.height = H + "px";
      if (Math.abs(k.width - lebar) > 1) {
        lebar = k.width;
        tebal = Array.from({ length: Math.ceil(lebar / LANGKAH) + 1 }, (_, i) => had(i * LANGKAH, lebar) * (had(i * LANGKAH, lebar) > 0 ? (diam ? 0.9 : 0.5) : 0));
        runtuh = null; ketul = [];
        salji = Array.from({ length: Math.round(w / 4.2) }, () => zarah(w, h, rawak(0, H)));
      }
      tinggi = r.height - h + ATAS; // hingga ke bawah skrin, supaya ketulan salji nampak jatuh
      b.width = w * skala; b.height = tinggi * skala;
      Object.assign(b.style, { left: "0px", top: h - ATAS + "px", width: w + "px", height: tinggi + "px" });
      ukurHuruf(r);
      lukisTimbunan();
      if (diam) lukisLangit();
    };
    const ukurHuruf = (r) => {
      const elemen = [...rangka.querySelectorAll("[data-sapaan] > *")];
      const baharu = elemen.map((e) => { const k = e.getBoundingClientRect(); return [e.textContent, k.x, k.y, k.width, k.height, getComputedStyle(e).fontFamily, document.fonts.status].join(); }).join("|");
      s0.width = w * skala; s0.height = H * skala; s0.style.height = H + "px";
      if (baharu !== kunci) {
        kunci = baharu;
        huruf = new Map(); // lajur x kepada permukaan huruf di situ
        for (const e of elemen) for (const p of bentukHuruf(e, r)) {
          p.tebal = p.had * (diam ? 0.8 : 0.55) * (0.8 + 0.2 * Math.sin(p.x / 9));
          const x = Math.round(p.x);
          huruf.set(x, [...(huruf.get(x) || []), p]);
        }
      }
      lukisHuruf();
    };
    const lukisHuruf = () => {
      cs.setTransform(skala, 0, 0, skala, 0, 0);
      cs.clearRect(0, 0, w, H);
      cs.globalAlpha = nyata;
      // topi salji yang licin bagi setiap permukaan huruf yang bersambung; hujungnya membulat
      const larian = [];
      for (const x of [...huruf.keys()].sort((m, n) => m - n)) {
        for (const p of huruf.get(x)) {
          if (p.tebal <= 0.4) continue;
          const l = larian.find((q) => x - q[q.length - 1].x === 1 && Math.abs(p.y - q[q.length - 1].y) <= 2);
          if (l) l.push(p); else larian.push([p]);
        }
      }
      for (const [turun, warna] of [[0.5, bayang], [0, timbun]]) {
        cs.fillStyle = warna;
        cs.beginPath();
        for (const l of larian) {
          if (l.length < 3) continue;
          const n = l.length, licin = (i) => { let j = 0, k = 0; for (let d = -3; d <= 3; d++) if (l[i + d]) { j += l[i + d].tebal; k++; } return (j / k) * Math.min(1, Math.sin((Math.PI * (i + 0.5)) / n) * 1.8); };
          cs.moveTo(l[0].x - 0.8, l[0].y + turun);
          for (let i = 0; i < n; i++) cs.lineTo(l[i].x, l[i].y - licin(i) + turun);
          cs.lineTo(l[n - 1].x + 0.8, l[n - 1].y + turun);
          for (let i = n - 1; i >= 0; i--) cs.lineTo(l[i].x, l[i].y + turun);
          cs.closePath();
        }
        if (turun) { cs.strokeStyle = bayang; cs.lineWidth = 1.2; cs.stroke(); } // tepi ungu muda supaya salji putih nampak pada latar cerah
        cs.fill();
      }
    };
    const sekitar = (x, y, j) => (huruf.get(Math.round(x) + j) || []).filter((q) => Math.abs(q.y - y) < 14);
    // Salji jatuh pada huruf: tambah sedikit; bila penuh, kadang-kadang segumpal kecil terlepas dan jatuh.
    const atasHuruf = (s, x, dahuluY) => {
      const p = (huruf.get(Math.round(x)) || []).find((q) => dahuluY <= q.y - q.tebal && s.y >= q.y - q.tebal);
      if (!p) return false;
      const gugur = p.tebal > p.had * 0.9 && Math.random() < 0.3;
      if (gugur) ketul.push({ x: x - kiri, y: p.y - h + ATAS, vx: rawak(-8, 8), vy: 5, r: rawak(1, 2.2), nyawa: 1.4 });
      for (let j = -5; j <= 5; j++) for (const q of sekitar(x, p.y, j)) q.tebal = gugur ? q.tebal * 0.35 : q.tebal + (q.had - q.tebal) * 0.3 * Math.exp(-(j * j) / 6);
      return true;
    };
    const diDepan = (s) => s.lapis === "depan" && s.y > h - ATAS; // separuh bawah perjalanannya dilukis di atas kotak
    const butirSalji = (c, s, pudar) => {
      const x = s.x + Math.sin(masa * s.rentak + s.fasa) * s.ayun;
      c.globalAlpha = pudar * nyata;
      c.drawImage(butir, x - s.r * 1.8, s.y - s.r * 1.8, s.r * 3.6, s.r * 3.6);
      c.globalAlpha = 1;
    };
    const lukisLangit = () => {
      ca.setTransform(skala, 0, 0, skala, 0, 0);
      ca.clearRect(0, 0, w, H);
      for (const s of salji) {
        if (diDepan(s)) continue;
        const x = s.x + Math.sin(masa * s.rentak + s.fasa) * s.ayun;
        const belakang = teks.some(([p, q, u, v]) => x > p && x < u && s.y > q && s.y < v); // malap di belakang teks supaya mudah dibaca
        butirSalji(ca, s, s.pudar * (belakang ? 0.3 : 1));
      }
    };
    const lukisTimbunan = () => {
      cb.setTransform(skala, 0, 0, skala, 0, 0);
      cb.clearRect(0, 0, w, tinggi);
      cb.save(); // salji di depan kotak, dalam koordinat skrin
      cb.translate(0, ATAS - h);
      for (const s of salji) if (diDepan(s)) butirSalji(cb, s, s.pudar * 0.7);
      cb.restore();
      cb.translate(kiri, 0);
      const n = tebal.length, atas = (i) => ATAS + bibir(Math.min(i * LANGKAH, lebar), lebar) - tebal[i];
      const bawah = (i) => atas(i) + tebal[i] * (1.3 + juntai(i * LANGKAH, lebar) / TINGGI); // berjuntai melepasi bibir
      const bentuk = (geser) => {
        cb.beginPath();
        cb.moveTo(0, atas(0));
        for (let i = 1; i < n; i++) cb.lineTo(Math.min(i * LANGKAH, lebar), atas(i));
        for (let i = n - 1; i >= 0; i--) cb.lineTo(Math.min(i * LANGKAH, lebar), bawah(i) + (tebal[i] > 0.5 ? geser : 0));
        cb.closePath();
        cb.fill();
      };
      cb.fillStyle = bayang; bentuk(1.5);
      const l = cb.createLinearGradient(0, ATAS - TINGGI, 0, ATAS + 14);
      l.addColorStop(0, timbun); l.addColorStop(0.55, timbun); l.addColorStop(1, bayang);
      cb.fillStyle = l; bentuk(0);
      for (const k of ketul) {
        cb.globalAlpha = Math.min(1, k.nyawa * 2);
        cb.fillStyle = bayang; cb.beginPath(); cb.arc(k.x + 0.6, k.y + 1, k.r, 0, 6.3); cb.fill();
        cb.fillStyle = timbun; cb.beginPath(); cb.arc(k.x, k.y, k.r, 0, 6.3); cb.arc(k.x + k.r * 0.7, k.y + k.r * 0.3, k.r * 0.65, 0, 6.3); cb.fill();
      }
      cb.globalAlpha = 1;
      b.dataset.tebal = Math.round(tebal.reduce((n, x) => n + x, 0));
    };
    const mendarat = (x, r) => {
      const i = Math.round((x - kiri) / LANGKAH);
      for (let j = i - 4; j <= i + 4; j++) {
        if (j < 0 || j >= tebal.length) continue;
        const puncak = had(j * LANGKAH, lebar);
        tebal[j] += Math.max(0, puncak - tebal[j]) * 0.35 * r * Math.exp(-((j - i) ** 2) / 5);
      }
      for (let j = Math.max(1, i - 6); j <= Math.min(tebal.length - 2, i + 6); j++) tebal[j] = tebal[j] * 0.8 + (tebal[j - 1] + tebal[j + 1]) * 0.1; // salji merata sendiri
    };
    // Satu runtuhan: bahagian dari tepi (`sisi` -1 kiri, 1 kanan) hingga `luas` lajur ke dalam bergerak keluar semakin laju; sedikit salji tinggal.
    const mulaRuntuh = () => {
      const n = tebal.length, jumlah = (senarai) => senarai.reduce((x, y) => x + y, 0);
      const purata = (p, q) => jumlah(tebal.slice(p, q)) / jumlah(tebal.slice(p, q).map((_, i) => had((p + i) * LANGKAH, lebar))); // peratus penuh
      const tengah = n >> 1, kiriBerat = purata(0, tengah), kananBerat = purata(tengah, n);
      if (Math.max(kiriBerat, kananBerat) < muatan) return;
      const sisi = Math.random() < kiriBerat / (kiriBerat + kananBerat) ? -1 : 1, luas = Math.round(n * rawak(0.28, 0.75)), tinggal = rawak(0.12, 0.35);
      const sisa = [...tebal], gerak = tebal.map(() => 0);
      for (let i = 0; i < n; i++) {
        const dalam = sisi < 0 ? i : n - 1 - i; // jarak dari tepi yang runtuh
        if (dalam > luas) continue;
        const bahagi = Math.min(1, (luas - dalam) / 7); // pangkal yang patah melandai
        gerak[i] = tebal[i] * (1 - tinggal) * bahagi;
        sisa[i] = tebal[i] - gerak[i];
      }
      runtuh = { sisi, luas: luas * LANGKAH, sisa, gerak, masa: 0, lepas: 0 };
      muatan = rawak(0.58, 0.75);
      b.dataset.runtuh = ++kali;
    };
    const gerakRuntuh = (dt) => {
      const q = runtuh, n = tebal.length;
      q.masa += dt;
      const jarak = (PECUT * q.masa ** 2) / 2 + 6 * q.masa, anjak = jarak / LANGKAH;
      for (let i = 0; i < n; i++) {
        const dari = i - q.sisi * anjak, p = Math.floor(dari), c = dari - p;
        tebal[i] = q.sisa[i] + (q.gerak[p] || 0) * (1 - c) + (q.gerak[p + 1] || 0) * c;
      }
      // salji yang sudah melepasi tepi menjadi ketulan yang jatuh
      for (; q.lepas < Math.min(anjak, q.luas / LANGKAH); q.lepas++) {
        const isi = q.gerak[q.sisi < 0 ? q.lepas : n - 1 - q.lepas] || 0;
        for (let k = 0; k < isi / 3.5; k++) {
          const debu = Math.random() < 0.4;
          ketul.push({ x: q.sisi < 0 ? rawak(-3, 5) : lebar + rawak(-5, 3), y: ATAS + JEJARI * rawak(0.45, 0.95), vx: q.sisi * rawak(4, debu ? 34 : 16), vy: rawak(10, 50), r: debu ? rawak(0.6, 1.3) : rawak(1.8, 4.4), nyawa: debu ? rawak(0.5, 0.9) : 3 });
        }
      }
      if (jarak > q.luas + 6) runtuh = null;
    };
    const gerakKetul = (dt) => {
      for (const k of ketul) { k.vy += GRAVITI * dt * (k.r < 1.4 ? 0.35 : 1); k.x += k.vx * dt; k.y += k.vy * dt; k.nyawa -= dt; }
      ketul = ketul.filter((k) => k.nyawa > 0 && k.y < tinggi + 6);
    };
    const gerak = (kini) => {
      const dt = Math.min(0.05, (kini - dahulu) / 1000 || 0);
      dahulu = kini; masa += dt;
      nyata += ((henti.current ? 0 : 1) - nyata) * Math.min(1, dt * 3); // memudar selepas soalan dihantar
      if (runtuh) gerakRuntuh(dt);
      else if (!henti.current) mulaRuntuh();
      gerakKetul(dt);
      if (nyata > 0.01 || !henti.current) {
        const angin = Math.sin(masa / 7) * 7;
        for (const s of salji) {
          const dahuluY = s.y;
          s.y += s.laju * dt; s.x += angin * dt * (0.4 + s.r / 3);
          const x = s.x + Math.sin(masa * s.rentak + s.fasa) * s.ayun, atasKotak = x > kiri && x < kiri + lebar;
          if (s.lapis === "depan" && !henti.current && atasHuruf(s, x, dahuluY)) { Object.assign(s, zarah(w, h, rawak(-30, -4))); continue; }
          const mendaratDiSini = s.lapis === "darat" && atasKotak;
          if (s.y >= (mendaratDiSini ? h - (tebal[Math.round((x - kiri) / LANGKAH)] || 0) : H + 6)) {
            if (mendaratDiSini && !henti.current && !runtuh) mendarat(x, s.r);
            Object.assign(s, zarah(w, h, rawak(-30, -4)));
          }
        }
        lukisLangit();
      }
      lukisTimbunan(); lukisHuruf();
      bingkai = requestAnimationFrame(gerak);
    };
    baca(); ukur();
    const saiz = new ResizeObserver(ukur);
    saiz.observe(rangka); saiz.observe(kotak);
    const tema = new MutationObserver(() => { baca(); lukisTimbunan(); lukisHuruf(); if (diam) lukisLangit(); });
    tema.observe(document.documentElement, { attributes: true, attributeFilter: ["data-tema", "data-malam", "data-saiz", "data-fon"] });
    let hidup = true;
    document.fonts.ready.then(() => { if (hidup) ukur(); }); // bentuk huruf berubah bila fon siap dimuat
    if (!diam) bingkai = requestAnimationFrame((t) => { dahulu = t; gerak(t); });
    return () => { hidup = false; cancelAnimationFrame(bingkai); saiz.disconnect(); tema.disconnect(); };
  }, [sentiasa]);
  const pudar = "transition-opacity duration-500 " + (berhenti ? "opacity-0" : "");
  return (
    <>
      <canvas ref={langit} aria-hidden="true" data-hiasan="salji" className={"pointer-events-none absolute inset-x-0 top-0 w-full " + pudar} />
      <canvas ref={sapaan} aria-hidden="true" data-salji-huruf="" className={"pointer-events-none absolute inset-x-0 top-0 z-10 w-full " + pudar} />
      <canvas ref={timbunan} aria-hidden="true" data-timbunan="" className={"pointer-events-none absolute z-20 " + pudar} />
    </>
  );
}
