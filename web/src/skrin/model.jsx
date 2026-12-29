// Pilihan cara jawab dan model terus dari kotak taip (Faz 2026-12-26). Pelayan yang menentukan akaun mana boleh memilih.
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Ikon } from "../ikon.jsx";
import { Dialog, Ralat } from "../komponen.jsx";

const NAMA_MODEL = { haiku: "Haiku 5.5", sonnet: "Sonnet 5.6", opus: "Opus 5.6" };

// Cara jawab bagi satu ruangan. Arahan setiap satu tinggal dalam app/kuasa.py (CARA).
export function PilihCara({ cara, setCara }) {
  const [buka, setBuka] = useState(false);
  const semua = {
    auto: ["Auto", T("Agent pilih sendiri cara yang sesuai.")], ringkas: [T("Ringkas"), T("Terus kepada jawapan, satu atau dua ayat.")],
    fikir: [T("Fikir dalam"), T("Cari risiko terbesar, bukti yang menentang dan jalan lain. Lebih lama.")],
    kira: [T("Kira"), T("Modal, kos dan untung, langkah demi langkah.")], banding: [T("Banding"), T("Dua atau tiga pilihan sebelah menyebelah.")],
  };
  return (
    <>
      <Cetus label={T("Cara jawab, sekarang {0}", semua[cara][0])} onClick={() => setBuka(true)}>{semua[cara][0]}</Cetus>
      {buka && (
        <Dialog bawah tajuk={T("Cara jawab")} tutup={() => setBuka(false)}>
          <div className="flex flex-col gap-2">
            {Object.entries(semua).map(([k, [nama, guna]]) => <Baris key={k} nama={nama} guna={guna} dipilih={cara === k} onClick={() => { setCara(k); setBuka(false); }} />)}
          </div>
        </Dialog>
      )}
    </>
  );
}

const Cetus = ({ label, onClick, children }) => (
  <button type="button" aria-haspopup="dialog" aria-label={label} onClick={onClick}
    className="flex min-h-11 items-center gap-1 rounded-full px-2.5 text-sm font-semibold whitespace-nowrap text-ungu active:bg-lilac">
    {children}<Ikon nama="kanan" saiz={14} className="rotate-90" />
  </button>
);

const Baris = ({ nama, guna, dipilih, onClick }) => (
  <button type="button" aria-pressed={dipilih} onClick={onClick}
    className={"flex min-h-16 items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-left active:bg-lilac " + (dipilih ? "border-ungu" : "border-nude")}>
    <span className="flex flex-col"><span className="text-[0.9375rem] font-semibold">{nama}</span><span className="text-xs text-tinta2">{guna}</span></span>
    {dipilih && <Ikon nama="tanda" saiz={20} className="shrink-0 text-ungu" />}
  </button>
);

export function PilihModel({ akaun, setAkaun }) {
  const [buka, setBuka] = useState(false);
  const [ralat, setRalat] = useState("");
  if (!akaun.power_allowed || !akaun.power) return null;
  const guna = { haiku: T("Paling jimat. Sesuai untuk kebanyakan soalan."), sonnet: T("Lebih teliti. Sesuai untuk kajian dan perbandingan."), opus: T("Paling kuat dan paling mahal. Untuk keputusan besar.") };
  const pilih = async (model) => {
    setRalat("");
    try {
      const r = await api("POST", "/account/power", { model });
      setAkaun((a) => ({ ...a, power: r.power }));
      setBuka(false);
    } catch (x) {
      setRalat(x.message);
    }
  };
  return (
    <>
      <Cetus label={T("Pilih model, sekarang {0}", NAMA_MODEL[akaun.power])} onClick={() => setBuka(true)}>{NAMA_MODEL[akaun.power]}</Cetus>
      {buka && (
        <Dialog bawah tajuk={T("Pilih model")} tutup={() => setBuka(false)}>
          <div className="flex flex-col gap-2">
            {Object.entries(NAMA_MODEL).map(([k, nama]) => <Baris key={k} nama={nama} guna={guna[k]} dipilih={akaun.power === k} onClick={() => pilih(k)} />)}
          </div>
          <Ralat>{ralat}</Ralat>
        </Dialog>
      )}
    </>
  );
}
