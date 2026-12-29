// Dua bahasa (Faz 2026-12-24). Bahasa Melayu ialah teks asal dalam kod dan `en.json` ialah terjemahannya: satu tempat sahaja, disemak oleh app/tests/test_bahasa.py.
// Jawapan agent tidak diterjemah di sini; ia kekal Bahasa Melayu sehingga model sebenar disambung.
import { useSyncExternalStore } from "react";
import EN from "./en.json";

const KUNCI = "bahasa";
const pendengar = new Set();

function mula() {
  try {
    const s = window.localStorage.getItem(KUNCI);
    if (s === "ms" || s === "en") return s;
  } catch { /* storan disekat: ikut bahasa telefon */ }
  return /^ms\b/i.test(window.navigator.language || "") ? "ms" : "en";
}

let kini = mula();
document.documentElement.lang = kini;

export const bahasa = () => kini;
export function tukarBahasa(b) {
  kini = b;
  document.documentElement.lang = b;
  try { window.localStorage.setItem(KUNCI, b); } catch { /* pilihan hanya untuk sesi ini */ }
  pendengar.forEach((f) => f());
}
export const useBahasa = () => useSyncExternalStore((f) => { pendengar.add(f); return () => pendengar.delete(f); }, bahasa);

const isi = (s, nilai) => s.replace(/\{(\d)\}/g, (asal, i) => (i < nilai.length ? nilai[i] : asal));
const ada = (s) => Object.hasOwn(EN, s); // teks seperti "constructor" bukan kunci kamus
// Hanya untuk ayat daripada kod. Teks yang pengguna taip dipaparkan terus, tidak melalui T.
export const T = (s, ...nilai) => isi(kini === "en" && ada(s) ? EN[s] : s, nilai);

// Ayat daripada pelayan mungkin sudah mengandungi nilai (contoh "Folder Cara jawapan sudah penuh (20 catatan)."), jadi ia dipadankan dengan corak {0}, {1}.
const CORAK = Object.keys(EN).filter((k) => k.includes("{0}")).map((k) => [new RegExp("^" + k.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{\d\}/g, "(.+?)") + "$"), k]);
export function dariPelayan(s) {
  if (kini !== "en" || typeof s !== "string" || ada(s)) return T(s);
  for (const [corak, k] of CORAK) {
    const m = corak.exec(s);
    if (m) return T(k, ...m.slice(1).map((x) => T(x)));
  }
  return s;
}
