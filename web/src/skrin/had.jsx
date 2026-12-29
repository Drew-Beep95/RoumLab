// Skrin 10 (mesej had) dan halaman undang-undang.
import { T, bahasa } from "../bahasa.js";
import { Ikon, Kilauan } from "../ikon.jsx";
import { ButangIkon, Butang, KepalaBorang, PilihBahasa, penafian, Rangka, Tajuk } from "../komponen.jsx";
import { kembali } from "../laluan.jsx";
import { DOKUMEN } from "../undang.js";

export function SkrinMesej({ ikon, tajuk, ayat, butang, undur }) {
  return (
    <Rangka className="px-5">
      <header className="flex h-14 shrink-0 items-center">
        <ButangIkon nama="kembali" label={T("Kembali")} className="-ml-3" onClick={undur || (() => kembali("/"))} />
      </header>
      <main className="flex flex-1 flex-col justify-center gap-6 pb-18">
        <div className="relative flex size-22 items-center justify-center rounded-full bg-jambu">
          <Ikon nama={ikon} saiz={40} tebal={1.6} />
          <Kilauan letak={["top-1 left-18.5"]} />
        </div>
        <div className="flex flex-col gap-3">
          <Tajuk>{tajuk}</Tajuk>
          <p className="text-[0.9375rem] leading-[1.375rem] text-tinta2">{ayat}</p>
        </div>
        {butang}
      </main>
    </Rangka>
  );
}

export const KuotaHabis = ({ undur }) => (
  <SkrinMesej ikon="jam" tajuk={T("Kuota bulan ini sudah habis")} ayat={T("Dibuka semula pada awal bulan depan. Ruangan lama masih boleh dibaca.")} undur={undur}
    butang={<Butang onClick={undur}>{T("Kembali ke Sembang")}</Butang>} />
);

export const Sibuk = ({ undur }) => (
  <SkrinMesej ikon="pasir" tajuk={T("RoumLab sedang sibuk")} ayat={T("Cuba lagi sebentar nanti. Soalan anda masih ada.")} undur={undur}
    butang={<Butang onClick={undur}>{T("Cuba lagi")}</Butang>} />
);

export function Undang({ laluan }) {
  const dok = DOKUMEN[laluan]?.[bahasa() === "en" ? "en" : "bm"];
  return (
    <Rangka className="px-5 pb-5">
      <KepalaBorang />
      <main className="flex flex-col gap-6 pt-6 text-[0.9375rem] leading-[1.375rem]">
        <Tajuk>{dok?.tajuk || T("Disclaimer")}</Tajuk>
        {!dok && <p>{penafian()}</p>}
        {!dok && <p>{T("Angka ialah anggaran berdasarkan sumber yang dinyatakan. Sila sahkan sebelum membuat keputusan.")}</p>}
        <PilihBahasa />
        {dok && <p className="rounded-2xl bg-lilac p-4 text-sm">{T("Draf 24 Disember 2026. Belum disemak peguam.")}</p>}
        {dok?.bahagian.map(([tajuk, ...isi]) => (
          <section key={tajuk} className="flex flex-col gap-2">
            <h2 className="font-tajuk text-lg font-bold">{tajuk}</h2>
            {isi.map((p) => Array.isArray(p)
              ? <ul key={p[0]} className="flex list-disc flex-col gap-2 pl-5">{p.map((b) => <li key={b}>{b}</li>)}</ul>
              : <p key={p} className="break-words">{p}</p>)}
          </section>
        ))}
      </main>
    </Rangka>
  );
}
