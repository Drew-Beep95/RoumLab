// Baca jawapan dengan suara yang ada dalam peranti (Faz 2026-12-27). Hanya suara tempatan dipakai, jadi teks tidak dihantar ke mana-mana dan tiada kos.
const MELAYU = /\b(yang|dan|awak|anda|untuk|dengan|tidak|bukan|ialah|boleh|saya|ini|itu|ada|di|ke|dari|jual|harga|sudah|atau)\b/gi;
const INGGERIS = /\b(the|and|you|your|is|are|of|to|for|with|it|this|that|in|a|not|can|or|from|have)\b/gi;
export const adaSuara = () => "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;

const bilang = (s, pola) => (s.match(pola) || []).length;
export const bahasaTeks = (s) => (bilang(s, INGGERIS) > bilang(s, MELAYU) ? "en" : "ms");

// Untuk telinga: "RM1,680" dibaca "1,680 ringgit", dan tanda senarai dibuang.
export function untukSuara(s, bahasa) {
  const [wang, hingga] = bahasa === "ms" ? ["ringgit", "hingga"] : ["ringgit", "to"];
  return s.replace(/RM ?(\d+(?:,\d{3})*(?:\.\d+)?)/g, "$1 " + wang).replace(/(\d(?: ringgit)?) ?- ?(?=\d)/g, "$1 " + hingga + " ").replace(/^\s*[\u2022*-]\s*/gm, "").trim();
}

async function suaraTempatan() {
  const s = window.speechSynthesis;
  if (!s.getVoices().length) await new Promise((siap) => { s.addEventListener?.("voiceschanged", siap, { once: true }); setTimeout(siap, 800); });
  return s.getVoices().filter((v) => v.localService !== false);
}

export function berhenti() {
  if (adaSuara()) window.speechSynthesis.cancel();
}

// Pulang false jika peranti tiada suara bagi bahasa itu. Suara Indonesia tidak dipakai sebagai ganti (Faz 2026-12-27).
export async function baca(teks, habis) {
  const bahasa = bahasaTeks(teks);
  const semua = await suaraTempatan();
  const cari = (k) => semua.find((v) => v.lang.toLowerCase().replace("_", "-").startsWith(k));
  const suara = bahasa === "ms" ? cari("ms") : cari("en");
  if (!suara) return false;
  berhenti();
  const bahagian = untukSuara(teks, bahasa).split(/\n+|(?<=[.?!]) (?=\S)/).filter((x) => x.trim()); // ayat pendek: pelayar tertentu berhenti pada teks panjang
  if (!bahagian.length) return false;
  bahagian.forEach((b, i) => {
    const u = new window.SpeechSynthesisUtterance(b);
    u.voice = suara;
    u.lang = suara.lang;
    if (i === bahagian.length - 1) u.onend = habis;
    u.onerror = habis;
    window.speechSynthesis.speak(u);
  });
  return true;
}
