// Tema (`gelap` ialah Malam Ungu, `neon` ialah Malam Neon), saiz teks, fon robot, warna robot profil, hiasan skrin utama dan gerakan salji. Disimpan dalam pelayar ini sahaja, seperti bahasa. Lalai: tema ikut telefon, saiz biasa, fon robot hidup.
import { useSyncExternalStore } from "react";

const SAH = { tema: ["telefon", "cerah", "gelap", "neon"], saiz: ["biasa", "besar", "terbesar"], fon: ["robot", "biasa"], robot: ["ungu", "jambu", "biru", "kuning"], hiasan: ["hidup", "mati"], salji: ["telefon", "sentiasa"] };
export const TEMA = SAH.tema;
export const ROBOT = SAH.robot; // yang pertama ialah lalai
const gelapTelefon = window.matchMedia("(prefers-color-scheme: dark)");
const pendengar = new Set();

function baca(k) {
  try {
    const v = window.localStorage.getItem(k);
    if (SAH[k].includes(v)) return v;
  } catch { /* storan disekat: guna lalai */ }
  return SAH[k][0];
}
let kini = Object.fromEntries(Object.keys(SAH).map((k) => [k, baca(k)]));

function pakai() {
  const neon = kini.tema === "neon";
  const gelap = kini.tema === "gelap" || neon || (kini.tema === "telefon" && gelapTelefon.matches);
  const d = document.documentElement.dataset;
  d.tema = gelap ? "gelap" : "cerah";
  d.malam = neon ? "neon" : "ungu";
  d.saiz = kini.saiz;
  d.fon = kini.fon;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", neon ? "#151020" : gelap ? "#2D2937" : "#F7F2FB");
}
pakai();
gelapTelefon.addEventListener("change", pakai);

export function tukarPaparan(k, v) {
  kini = { ...kini, [k]: v };
  try { window.localStorage.setItem(k, v); } catch { /* pilihan hanya untuk sesi ini */ }
  pakai();
  pendengar.forEach((f) => f());
}
export const usePaparan = () => useSyncExternalStore((f) => { pendengar.add(f); return () => pendengar.delete(f); }, () => kini);
