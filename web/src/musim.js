// Ayat skrin utama ikut masa, dan hiasan ikut musim (Faz 2026-12-27; dokumen 11 bahagian 7.4). Tarikh ikut jam telefon. Tiada panggilan ke pelayan.
import { T } from "./bahasa.js";

// Perayaan yang tarikhnya bergerak: Jadual Hari Kelepasan Am Persekutuan 2027, kabinet.gov.my, disemak 2026-12-27 (Aidilfitri dan Deepavali bertanda boleh berubah).
// Awal Ramadan dan Aidilfitri diberi jarak sehari supaya ucapan tidak keluar awal jika tarikhnya berganjak. Tahun tanpa baris di sini hanya mendapat musim bertarikh tetap.
const BERGERAK = {
  2027: [["01-30", "02-08", "cina"], ["02-09", "02-21", "ramadan"], ["02-22", "03-09", "menjelangRaya"], ["03-10", "03-10", "sabit"], ["03-11", "03-24", "raya"], ["10-21", "10-29", "deepavali"]],
};
// Perayaan Malaysia didahulukan daripada musim dunia: yang pertama padan dipakai.
const TETAP = [["01-01", "01-03", "tahunBaru"], ["08-25", "08-31", "merdeka"], ["09-01", "09-16", "malaysia"], ["12-20", "12-25", "krismas"], ["12-26", "12-30", "hujungTahun"], ["12-31", "12-31", "malamTahunBaru"], ["12-01", "12-19", "salji"], ["03-01", "05-31", "bunga"]];

// nama musim: bentuk dalam `hiasan.jsx`, dan ayatnya jika ada. Tanpa ayat, ayat ikut masa dipakai.
const ISI = {
  biasa: [["bintang"]],
  tahunBaru: [["percik", "bintang"], () => T("Selamat Tahun Baru! Apa rancangan bisnes tahun ini?")],
  malamTahunBaru: [["percik", "bintang"], () => T("Tahun baru hampir tiba. Apa rancangan bisnes awak?")],
  cina: [["sakura"], () => T("Selamat Tahun Baru Cina! Dah sedia untuk jualan perayaan?")],
  ramadan: [["sabit", "pelita"], () => T("Selamat berpuasa. Nak rancang jualan Ramadan?")],
  menjelangRaya: [["sabit", "pelita"], () => T("Raya makin dekat. Dah sedia untuk jualan Raya?")],
  sabit: [["sabit", "pelita"]],
  raya: [["sabit", "pelita"], () => T("Selamat Hari Raya! Apa rancangan bisnes lepas Raya?")],
  merdeka: [["merdeka"], () => T("Selamat Hari Merdeka! Apa idea bisnes tempatan awak?")],
  malaysia: [["merdeka"], () => T("Selamat Hari Malaysia! Apa idea bisnes tempatan awak?")],
  deepavali: [["diya"], () => T("Selamat Deepavali! Dah sedia untuk jualan perayaan?")],
  krismas: [["salji"], () => T("Selamat Hari Krismas! Apa rancangan bisnes hujung tahun?")],
  hujungTahun: [["salji"], () => T("Tahun baru makin dekat. Apa nak diuji dahulu?")],
  salji: [["salji"]],
  bunga: [["kelopak", "daun"]],
};

const dua = (n) => String(n).padStart(2, "0");
export function musim(kini = new Date()) {
  const hari = dua(kini.getMonth() + 1) + "-" + dua(kini.getDate());
  const baris = [...(BERGERAK[kini.getFullYear()] || []), ...TETAP].find(([dari, hingga]) => dari <= hari && hari <= hingga);
  return baris ? baris[2] : "biasa";
}
export const bentuk = (nama) => ISI[nama][0];

export function ayat(baharu, kini = new Date()) {
  if (baharu) return T("Jom mulakan perjalanan bisnes awak sekarang.");
  const khas = ISI[musim(kini)][1];
  if (khas) return khas();
  const jam = kini.getHours();
  if (jam >= 5 && jam < 12) return T("Pagi baru, idea baru?");
  if (jam >= 12 && jam < 15) return T("Macam mana bisnes hari ini?");
  if (jam >= 15 && jam < 19) return T("Ada rancangan nak diuji?");
  return T("Jom rancang untuk esok.");
}
