// Skrin 8: menu sisi. <dialog> memberi perangkap fokus, Esc dan tekan luar untuk tutup.
import { T } from "../bahasa.js";
import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { Ikon } from "../ikon.jsx";
import { usePaparan } from "../paparan.js";
import { Pixel } from "../pixel.jsx";
import { Butang, ButangIkon, PilihBahasa } from "../komponen.jsx";
import { pergi } from "../laluan.jsx";
import { PadamRuangan } from "./sembang.jsx";

export function Menu({ akaun, tutup, logKeluar }) {
  const ref = useRef(null);
  const { robot } = usePaparan();
  const nama = useRef(null); // fokus pertama, supaya butang tutup tidak bergelang selepas disentuh
  const [cari, setCari] = useState("");
  const [ruangan, setRuangan] = useState(null);
  const [kuota, setKuota] = useState(null);
  const [ralat, setRalat] = useState("");
  const [padam, setPadam] = useState(""); // id ruangan yang hendak dipadam
  useEffect(() => { if (!ref.current.open) ref.current.showModal(); nama.current.focus(); api("GET", "/quota").then(setKuota, () => {}); }, []);
  useEffect(() => {
    let lama = false;
    const q = cari.trim();
    const t = setTimeout(() => {
      api("GET", "/rooms" + (q ? "?q=" + encodeURIComponent(q) : "")).then(
        (r) => { if (!lama) { setRalat(""); setRuangan(q ? r.rooms : [...r.rooms].reverse()); } }, // senarai penuh datang terlama dahulu
        (x) => { if (!lama) setRalat(x.message); });
    }, q ? 250 : 0);
    return () => { lama = true; clearTimeout(t); };
  }, [cari]);
  const ke = (laluan) => { ref.current.close(); pergi(laluan); };
  const baris = "flex min-h-11 w-full items-center gap-3 text-left text-[0.9375rem]";
  return (
    <dialog ref={ref} aria-label={T("Menu")} onClose={tutup} onClick={(e) => e.target === ref.current && ref.current.close()}
      className="m-0 h-dvh max-h-none w-[82%] max-w-[360px] animate-geser bg-latar p-0 font-sans text-tinta min-[481px]:left-[calc(50%-240px)]">
      <div className="flex min-h-full flex-col gap-3 px-5 pt-[max(16px,env(safe-area-inset-top))] pb-4">
        <div className="flex h-12 items-center gap-3">
          <ButangIkon nama="menu" saiz={20} label={T("Tutup menu")} className="-mr-2 -ml-3" onClick={() => ref.current.close()} />
          <span className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-lilac"><Pixel nama="robot" warna={robot} /></span>
          <div className="min-w-0 flex-1">
            <p ref={nama} tabIndex={-1} className="font-nama text-xl leading-6 font-bold outline-none">RoumLab</p>
            <p className="truncate text-xs text-tinta2">{akaun.display_name}</p>
          </div>
        </div>
        <Butang className="min-h-12! text-[0.9375rem]!" onClick={() => ke("/")}><Ikon nama="tambah" saiz={20} tebal={2} />{T("Ruangan baharu")}</Butang>
        <label className="flex h-11 items-center gap-2 rounded-full border border-nude kaca px-4 text-tinta2 focus-within:border-ungu">
          <Ikon nama="cari" saiz={18} />
          <input type="search" value={cari} onChange={(e) => setCari(e.target.value)} aria-label={T("Cari tajuk ruangan")} placeholder={T("Cari tajuk ruangan")}
            className="min-w-0 flex-1 bg-transparent text-base text-tinta outline-none placeholder:text-tinta2" />
        </label>
        {kuota && (
          <div className="flex flex-col gap-1">
            <p className="text-xs text-tinta2">{T("Baki: {0} daripada {1} ruangan bulan ini", kuota.rooms_remaining, kuota.rooms_total)}</p>
            <progress aria-label={T("Baki ruangan")} value={kuota.rooms_remaining} max={kuota.rooms_total}
              className="h-2 w-full appearance-none overflow-hidden rounded-full bg-lilac [&::-moz-progress-bar]:bg-magenta-lembut [&::-webkit-progress-bar]:bg-lilac [&::-webkit-progress-value]:bg-magenta-lembut" />
          </div>
        )}
        <section aria-label={T("Ruangan")} className="flex flex-col">
          <h2 className="text-xs leading-6 font-semibold text-tinta2">{T("Ruangan")}</h2>
          {ralat ? <p role="alert" className="py-2 text-sm">{ralat}</p>
            : ruangan === null ? <p className="py-2 text-sm text-tinta2">{T("Memuatkan ruangan")}</p>
              : ruangan.length === 0 ? <p className="py-2 text-sm">{cari.trim() ? T("Tiada tajuk yang sepadan.") : T("Belum ada ruangan. Tanya soalan pertama anda.")}</p>
                : [...ruangan].sort((a, b) => b.pinned - a.pinned).map((r) => ( // yang disemat di atas; susunan lain kekal
                  <div key={r.id} className="flex items-center">
                  <button type="button" className={baris + " min-w-0 flex-1"} onClick={() => ke("/ruangan/" + r.id)}>
                    <Ikon nama={r.pinned ? "semat" : "jam"} saiz={20} className="text-ungu" /><span className="truncate">{r.title}</span>{r.pinned && <span className="sr-only">{T(", disemat")}</span>}
                  </button>
                  <ButangIkon nama="tong" saiz={18} label={T("Padam ruangan {0}", r.title)} className="-mr-2.5 shrink-0 text-tinta2" onClick={() => setPadam(r.id)} />
                  </div>
                ))}
        </section>
        <section aria-label={T("Tentang saya")} className="mt-auto flex flex-col border-t border-lilac pt-2">
          <h2 className="text-xs leading-6 font-semibold text-tinta2">{T("Tentang saya")}</h2>
          <button type="button" className={baris} onClick={() => ke("/butiran")}><Ikon nama="butiran" saiz={20} className="text-ungu" />{T("Titik mula saya")}</button>
          <button type="button" className={baris} onClick={() => ke("/jualan")}><Ikon nama="jualan" saiz={20} className="text-ungu" />{T("Catatan jualan")}</button>
        </section>
        <div className="flex items-center justify-between gap-3 border-t border-lilac pt-2 text-[0.9375rem]">{T("Bahasa")}<PilihBahasa /></div>
        <section aria-label={T("Akaun")} className="flex flex-col border-t border-lilac pt-2">
          <h2 className="text-xs leading-6 font-semibold text-tinta2">{T("Akaun")}</h2>
          <button type="button" className={baris} onClick={() => ke("/tetapan")}><Ikon nama="tetapan" saiz={20} className="text-ungu" />{T("Tetapan akaun")}</button>
          <button type="button" className={baris + " font-semibold text-bahaya"} onClick={() => { ref.current.close(); logKeluar(); }}><Ikon nama="keluar" saiz={20} />{T("Log keluar")}</button>
        </section>
      </div>
      {padam && <PadamRuangan id={padam} tutup={() => setPadam("")} siap={() => {
        setPadam("");
        setRuangan((s) => s.filter((r) => r.id !== padam));
        if (window.location.pathname === "/ruangan/" + padam) ke("/");
      }} />}
    </dialog>
  );
}
