// Langkah kerja agent (Faz 2026-12-24): satu baris di atas jawapan yang membuka panel. Isinya daripada app/kerja.py; tiada apa ditambah di sini.
import { T } from "../bahasa.js";
import { useState } from "react";
import { Ikon } from "../ikon.jsx";
import { Pautan } from "../laluan.jsx";
import { Angka, Dialog, tarikh } from "../komponen.jsx";

const ayat = (b) => T(b.t, ...b.a.map((x) => (typeof x === "string" ? T(x) : x)));

// Data yang tiada, sebagai satu ayat untuk laporan dan teks (di situ tiada panel).
export function ayatTiada(butir) {
  const tiada = butir.filter((b) => b.k === "tiada").map(ayat);
  return [tiada.length ? T("Tiada data untuk: {0}.", tiada.join("; ")) : "", ...butir.filter((b) => b.k === "kawasan").map(ayat)].filter(Boolean).join(" ");
}

// Butir cara Kerja (app/cipta.py): sentiasa nampak di bawah jawapan, dan dibawa ke Hasil serta laporan.
export const ayatNota = (butir) => (butir || []).filter((b) => ["cara", "cadangan", "kiraan", "semak", "web", "andaian"].includes(b.k)).map(ayat);

// Sumber internet ikut serta bila jawapan disalin.
export const sumberWeb = (butir) => (butir || []).filter((b) => b.k === "web").map(ayat);

// Sumber jawapan carian internet (app/carian.py). Pautan ke laman asal wajib dipaparkan; tajuk ialah teks laman itu dan tidak diterjemah.
function SumberWeb({ butir }) {
  return (
    <section aria-label={T("Sumber dari internet")} className="flex flex-col gap-1 text-sm leading-5">
      <h3 className="text-xs font-semibold text-tinta2">{T("Sumber dari internet")}</h3>
      <ul className="flex flex-col">
        {butir.map((b) => (
          <li key={b.a[0]}>
            <a href={/^https:\/\//.test(b.url) ? b.url : undefined} target="_blank" rel="noopener noreferrer nofollow" className="flex min-h-11 flex-col justify-center py-1.5 [overflow-wrap:anywhere]">
              <span className="underline">[{b.a[0]}] {b.a[1]}</span>
              <span className="text-xs text-tinta2">{b.a[2]}. {b.d ? tarikh(b.d + "T00:00:00") : T(b.a[3])}. {T("Status: {0}.", T(b.a[4]))}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

// Satu butang kecil di bawah jawapan (Faz 2026-12-26). Sumber, tarikh, status dan andaian kekal, satu ketikan sahaja dari jawapan.
export function Sumber({ angka, kerja }) {
  const [buka, setBuka] = useState(false);
  const web = kerja.filter((b) => b.k === "web");
  const andaian = kerja.filter((b) => b.k === "andaian");
  const ujian = kerja.filter((b) => b.k === "mod" || b.k === "ujian");
  const gambar = kerja.filter((b) => b.k === "gambar");
  const pengguna = kerja.filter((b) => b.k === "pengguna");
  const n = angka.length + web.length + gambar.length + pengguna.length;
  return (
    <>
      {n + andaian.length > 0 && (
        <button type="button" aria-haspopup="dialog" onClick={() => setBuka(true)} className="-my-1 flex min-h-11 w-fit items-center gap-1.5 text-left text-sm font-semibold text-ungu">
          {n > 0 ? T("Sumber ({0})", n) : T("Andaian ({0})", andaian.length)}<Ikon nama="kanan" saiz={16} />
        </button>
      )}
      {ujian.length > 0 && <p className="text-xs text-tinta2">{ujian.map(ayat).join(". ")}</p>}
      {buka && (
        <Dialog bawah tajuk={T("Sumber")} tutup={() => setBuka(false)}>
          {angka.length > 0 && <ul className="flex flex-col gap-2">{angka.map((f, i) => <Angka key={i} f={f} nama={f.item} />)}</ul>}
          {gambar.length > 0 && (
            <Bahagian tajuk={T("Dibaca daripada gambar anda")}>
              <ul className="flex list-disc flex-col gap-1 pl-5">{gambar.map((b, i) => <li key={i} className="[overflow-wrap:anywhere]">{b.a[0]}</li>)}</ul>
              <p className="text-xs text-tinta2">{T("Bacaan agent boleh tersilap. Semak harga dengan gambar asal.")}</p>
            </Bahagian>
          )}
          {pengguna.length > 0 && (
            <Bahagian tajuk={T("Anda masukkan sendiri, belum disahkan")}>
              <ul className="flex list-disc flex-col gap-1 pl-5">{pengguna.map((b, i) => <li key={i} className="[overflow-wrap:anywhere]">{b.a[0]}</li>)}</ul>
            </Bahagian>
          )}
          {web.length > 0 && <SumberWeb butir={web} />}
          {andaian.length > 0 && (
            <Bahagian tajuk={T("Andaian yang dipakai")}>
              <ul className="flex list-disc flex-col gap-1 pl-5">{andaian.map((b, i) => <li key={i} className="[overflow-wrap:anywhere]">{b.a[0]}</li>)}</ul>
            </Bahagian>
          )}
        </Dialog>
      )}
    </>
  );
}

export function NotaKerja({ kerja }) {
  kerja = (kerja || []).filter((b) => b.k !== "web" && b.k !== "andaian" && b.k !== "gambar" && b.k !== "pengguna");
  const [label, ...lain] = ayatNota(kerja);
  if (!label) return null;
  return (
    <div className="flex flex-col gap-1 rounded-2xl bg-lilac px-4 py-3 text-sm leading-5">
      <p className="font-semibold">{label}</p>
      {lain.map((x) => <p key={x} className="[overflow-wrap:anywhere]">{x}</p>)}
    </div>
  );
}

const Bahagian = ({ tajuk, children }) => (
  <section className="flex flex-col gap-2 border-t border-lilac pt-3 text-sm leading-5">
    <h3 className="text-xs font-semibold text-tinta2">{tajuk}</h3>
    {children}
  </section>
);

export function LangkahKerja({ kerja }) {
  const [buka, setBuka] = useState(false);
  const [langkah, tiada, kawasan, lama, catatan] = ["langkah", "tiada", "kawasan", "lama", "catatan"].map((k) => kerja.filter((b) => b.k === k));
  const fikir = kerja.find((b) => b.k === "fikir"); // jawapan lama tiada butir ini, jadi bilangan langkah dipaparkan seperti dahulu
  const saat = fikir ? fikir.saat : 0;
  const bilTiada = tiada.reduce((n, b) => n + (b.t === "{0}" ? 1 : b.a[0]), 0);
  const ringkas = [fikir ? ayat(fikir) : T(langkah.length === 1 ? "1 langkah" : "{0} langkah", langkah.length), bilTiada > 0 && T("{0} tiada data", bilTiada), catatan.length > 0 && T(catatan.length === 1 ? "1 catatan baharu" : "{0} catatan baharu", catatan.length)].filter(Boolean).join(", ");
  return (
    <>
      <button type="button" aria-haspopup="dialog" onClick={() => setBuka(true)} className="-my-1 flex min-h-11 w-fit max-w-full items-center gap-2 text-left text-sm text-tinta2">
        {!fikir && <Ikon nama="langkah" saiz={18} />}<span className="min-w-0 truncate">{ringkas}</span><Ikon nama="kanan" saiz={16} />
      </button>
      {buka && (
        <Dialog bawah tajuk={!fikir ? T("Langkah kerja agent") : saat < 60 ? T("Berfikir selama {0} saat", saat) : T("Berfikir selama {0} min {1} saat", Math.floor(saat / 60), saat % 60)} tutup={() => setBuka(false)}>
          {fikir && <p className="text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{ayat(fikir)}</p>}
          <ol className="flex flex-col">
            {langkah.map((b, i) => (
              <li key={i} className="flex gap-4 text-[0.9375rem] leading-[1.375rem]">
                <span aria-hidden="true" className="flex w-2 shrink-0 flex-col items-center"><span className="mt-1.75 size-2 rounded-full bg-ungu" />{i < langkah.length - 1 && <span className="my-1 w-0.5 flex-1 bg-nude" />}</span>
                <span className={"min-w-0 [overflow-wrap:anywhere] " + (i < langkah.length - 1 ? "pb-4" : "")}>{ayat(b)}</span>
              </li>
            ))}
          </ol>
          {tiada.length + kawasan.length > 0 && (
            <Bahagian tajuk={T("Tiada data")}>
              {tiada.length > 0 && <ul className="flex list-disc flex-col gap-1 pl-5">{tiada.map((b, i) => <li key={i} className="[overflow-wrap:anywhere]">{ayat(b)}</li>)}</ul>}
              {kawasan.map((b, i) => <p key={i}>{ayat(b)}</p>)}
            </Bahagian>
          )}
          {lama.length > 0 && (
            <Bahagian tajuk={T("Angka lama yang tidak dipakai")}>
              <ul className="flex flex-col gap-2">{lama.map((b, i) => <Angka key={i} f={b.f} nama={b.item} />)}</ul>
            </Bahagian>
          )}
          {catatan.length > 0 && (
            <Bahagian tajuk={T("Disimpan dalam memori")}>
              <ul className="flex list-disc flex-col gap-1 pl-5">{catatan.map((b, i) => <li key={i} className="[overflow-wrap:anywhere]">{T(b.label)}: {b.label === "Status" ? T(b.v) : b.v}</li>)}</ul>
              <Pautan ke="/memori" className="flex min-h-11 w-fit items-center font-semibold text-ungu">{T("Ubah atau padam dalam Memori agent")}</Pautan>
            </Bahagian>
          )}
        </Dialog>
      )}
    </>
  );
}
