// Data peribadi disekat dalam telefon sebelum dihantar (Faz 2026-12-27). Coraknya dijana daripada `app/sensitif.py`, jadi pelayan dan telefon menyemak perkara yang sama.
import { T } from "./bahasa.js";
import SENARAI from "./sensitif.json";

const CORAK = SENARAI.map((s) => ({ ...s, re: new RegExp(s.corak, "gi") }));

// Satu demi satu, sama seperti `sensitif._semak` dalam pelayan.
function semak(teks) {
  const jenis = new Set();
  const t = CORAK.reduce((a, c) => a.replace(c.re, (_, kekal) => { jenis.add(c.jenis); return kekal + c.ruang; }), teks);
  return [[...jenis], t];
}
export const kesan = (teks) => semak(teks)[0];
export const sorok = (teks) => semak(teks)[1];

export function sebut(jenis) {
  const nama = { telefon: T("nombor telefon"), emel: T("emel"), ic: T("nombor IC"), akaun: T("nombor akaun bank"), kad: T("nombor kad"), alamat: T("nombor rumah") };
  const n = jenis.map((j) => nama[j]);
  return n.length < 2 ? n.join("") : n.slice(0, -1).join(", ") + " " + T("dan") + " " + n.at(-1);
}
