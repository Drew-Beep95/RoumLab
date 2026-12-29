import { T } from "./bahasa.js";

// Kecilkan satu gambar dalam telefon sebelum dihantar. Lukisan semula pada kanvas juga membuang maklumat tersembunyi seperti lokasi GPS.
// Had yang sama disemak semula oleh pelayan (app/gambar.py).
const TEPI = 1800; // piksel, cukup untuk membaca harga pada menu
const MAKS = 2700000; // aksara base64
export const TANDA = "[1 gambar dilampirkan. Gambar tidak disimpan.]";

export async function sediakan(fail) {
  const gagal = () => new Error(T("Gambar ini tidak boleh dibaca. Cuba gambar JPG atau PNG yang lain."));
  try {
    const asal = await new Promise((siap, batal) => {
      const r = new FileReader();
      r.onload = () => siap(r.result);
      r.onerror = batal;
      r.readAsDataURL(fail);
    });
    const img = new Image();
    img.src = asal;
    await img.decode();
    for (const [tepi, mutu] of [[TEPI, 0.85], [TEPI, 0.7], [1200, 0.7]]) {
      const s = Math.min(1, tepi / Math.max(img.naturalWidth, img.naturalHeight));
      const k = document.createElement("canvas");
      k.width = Math.max(1, Math.round(img.naturalWidth * s));
      k.height = Math.max(1, Math.round(img.naturalHeight * s));
      const c = k.getContext("2d");
      c.fillStyle = "#fff"; // PNG lut sinar menjadi hitam dalam JPEG tanpa latar ini
      c.fillRect(0, 0, k.width, k.height);
      c.drawImage(img, 0, 0, k.width, k.height);
      const url = k.toDataURL("image/jpeg", mutu);
      const data = url.split(",")[1] || "";
      if (data && data.length <= MAKS) return { url, data };
    }
  } catch {
    throw gagal();
  }
  throw gagal();
}

// Salinan untuk dipaparkan kekal dalam pelayar telefon ini sahaja (Faz 2026-12-27); pelayan tidak menyimpannya. Kunci ialah "ruangan/mesej".
// Pelayar yang menolak simpanan (contoh mod peribadi) tidak menjejaskan sembang: gambar cuma tidak kekal.
const HAD = 60; // gambar; yang paling lama dibuang dahulu
const MENUNGGU = "/menunggu"; // dihantar, tetapi mesejnya belum ada id

async function stor(mod, buat) {
  try {
    const db = await new Promise((siap, batal) => {
      const r = indexedDB.open("roumlab-gambar", 1);
      r.onupgradeneeded = () => r.result.createObjectStore("gambar");
      r.onsuccess = () => siap(r.result);
      r.onerror = () => batal(r.error);
    });
    try {
      return await new Promise((siap, batal) => {
        const t = db.transaction("gambar", mod);
        const hasil = buat(t.objectStore("gambar"));
        t.oncomplete = () => siap(hasil?.result);
        t.onerror = t.onabort = () => batal(t.error);
      });
    } finally {
      db.close();
    }
  } catch {
    return undefined;
  }
}

const ruang = (id) => IDBKeyRange.bound(id + "/", id + "/\uffff");

// `selepas`: id soalan terakhir semasa gambar dihantar. Selagi itu masih soalan terakhir, mesej baharunya belum disimpan.
export const simpanGambar = (bilik, url, selepas = "") => stor("readwrite", (s) => s.put({ url, selepas, masa: Date.now() }, bilik + MENUNGGU));
export const buangGambar = (bilik) => stor("readwrite", (s) => s.delete(ruang(bilik)));
export const buangMenunggu = (bilik) => stor("readwrite", (s) => s.delete(bilik + MENUNGGU));
export const kosongkanGambar = () => stor("readwrite", (s) => s.clear());

// {id mesej: gambar} bagi satu ruangan. Gambar yang baru dihantar diberi id mesejnya, iaitu soalan bergambar yang terakhir.
export async function gambarRuangan(bilik, mesej) {
  const akhir = mesej.findLast?.((m) => m.role === "user") || [...mesej].reverse().find((m) => m.role === "user");
  const peta = {};
  const ada = new Set(mesej.map((m) => m.id));
  await stor("readwrite", (s) => {
    s.openCursor(ruang(bilik)).onsuccess = (e) => {
      const c = e.target.result;
      if (!c) return;
      let id = c.key.slice(bilik.length + 1);
      if (c.key === bilik + MENUNGGU) {
        id = akhir?.text.endsWith(TANDA) && akhir.id !== c.value.selepas ? akhir.id : "";
        if (id) { s.put(c.value, bilik + "/" + id); c.delete(); }
      } else if (!ada.has(id)) { // mesejnya sudah diganti
        c.delete();
        id = "";
      }
      if (id) peta[id] = c.value;
      c.continue();
    };
    s.count().onsuccess = (e) => {
      let lebih = e.target.result - HAD;
      if (lebih <= 0) return;
      const semua = [];
      s.openCursor().onsuccess = (x) => {
        const c = x.target.result;
        if (c) { semua.push([c.value.masa, c.key]); c.continue(); return; }
        semua.sort((a, b) => a[0] - b[0]).slice(0, lebih).forEach(([, k]) => s.delete(k));
      };
    };
  });
  return peta;
}
