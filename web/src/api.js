import { dariPelayan } from "./bahasa.js";

// Semua panggilan ke pelayan melalui satu fungsi. Ralat sentiasa menjadi RalatApi dengan ayat yang boleh dibaca pengguna.
export class RalatApi extends Error {
  constructor(status, data) {
    super(dariPelayan(data?.error || data?.message || "Berlaku masalah. Sila cuba lagi."));
    this.status = status;
    this.data = data || {};
  }
}

let apabilaSesiTamat = () => {};
export const bilaSesiTamat = (fn) => { apabilaSesiTamat = fn; };

export async function api(kaedah, laluan, badan, { senyap = false } = {}) {
  const pilihan = { method: kaedah, credentials: "same-origin", headers: {} };
  if (kaedah !== "GET") {
    pilihan.headers["Content-Type"] = "application/json";
    pilihan.body = JSON.stringify(badan || {});
  }
  let respons;
  try {
    respons = await fetch("/api" + laluan, pilihan);
  } catch {
    throw new RalatApi(0, { error: "Tiada sambungan internet. Semak talian, kemudian cuba lagi." });
  }
  const teks = await respons.text();
  let data = null;
  try {
    data = teks ? JSON.parse(teks) : null;
  } catch {
    data = null; // pelayan atau proksi memulangkan halaman, bukan JSON
  }
  if (respons.ok) {
    if (typeof data?.message === "string") data.message = dariPelayan(data.message);
    return data;
  }
  const ralat = new RalatApi(respons.status, data);
  if (respons.status === 401 && !senyap) apabilaSesiTamat();
  throw ralat;
}
