// Tab Dokumen (peringkat 4 tanpa model): cipta laporan daripada Hasil, senarai laporan dan satu laporan.
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Pixel } from "../pixel.jsx";
import { Pautan, kembali, pergi } from "../laluan.jsx";
import { Angka, BarBawah, Butang, ButangIkon, ButangSalin, cetak, KAD, KepalaUtama, KotakTeks, Medan, namaFail, penafian, Ralat, Rangka, Sahkan, simpanFail, Skrin, Tajuk, tarikh, tarikhData, useBorang, useMuat } from "../komponen.jsx";
import { NotaKerja, ayatNota, ayatTiada } from "./langkah.jsx";

export function SenaraiLaporan({ bukaMenu }) {
  const { data, status } = useMuat("/reports");
  return (
    <Rangka className="h-dvh">
      <KepalaUtama bukaMenu={bukaMenu} />
      <main className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 pt-2 pb-9">
        <Tajuk>{T("Dokumen")}</Tajuk>
        {status || (data.reports.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 pb-10 text-center">
            <div className="flex size-22 items-center justify-center rounded-full bg-lilac text-ungu"><Pixel nama="pdf" saiz={48} /></div>
            <h2 className="font-tajuk text-xl leading-7 font-bold">{T("Belum ada laporan")}</h2>
            <p className="max-w-72 text-[0.9375rem] leading-[1.375rem] text-tinta2">{T("Buka satu projek, kemudian tekan Buat laporan.")}</p>
            <Butang ke="/projek">{T("Buka Projek")}</Butang>
          </div>
        ) : (
          <ul className="flex flex-col gap-3">
            {data.reports.map((l) => (
              <li key={l.id}>
                <Pautan ke={"/laporan/" + l.id} className={KAD}>
                  <Pixel nama="pdf" />
                  <span className="flex min-w-0 flex-col">
                    <span className="text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{l.title}</span>
                    <span className="text-xs text-tinta2 [overflow-wrap:anywhere]">{l.project}, {tarikh(l.created_at)}</span>
                  </span>
                </Pautan>
              </li>
            ))}
          </ul>
        ))}
      </main>
      <BarBawah aktif="dokumen" />
    </Rangka>
  );
}

export function BuatLaporan({ id }) {
  const { data, status } = useMuat("/projects/" + id);
  return (
    <Skrin tajuk={T("Buat laporan")} balik={"/projek/" + id} aktif="projek">
      {status || (data.results.length === 0
        ? <p className="text-[0.9375rem] leading-[1.375rem]">{T("Belum ada Hasil dalam projek ini. Simpan jawapan daripada sembang dahulu.")}</p>
        : <Borang data={data} />)}
    </Skrin>
  );
}

function Borang({ data }) {
  const [pilih, setPilih] = useState(() => new Set(data.results.map((h) => h.id)));
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    const { id } = await api("POST", `/projects/${data.id}/reports`, { title: b.tajuk, open_items: b.terbuka, result_ids: data.results.map((h) => h.id).filter((h) => pilih.has(h)).reverse() });
    pergi("/laporan/" + id, { ganti: true });
  });
  const tukar = (h) => setPilih((p) => {
    const s = new Set(p);
    if (!s.delete(h)) s.add(h);
    return s;
  });
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4">
      <p className="text-sm text-tinta2">{T("Laporan disusun daripada Hasil yang anda pilih, dengan sumber dan tarikh asal. Kuota tidak berkurang.")}</p>
      <Medan label={T("Tajuk laporan")} name="tajuk" semak defaultValue={data.name} maxLength={80} autoComplete="off" required />
      <fieldset className="flex flex-col gap-1">
        <legend className="pb-1 text-sm font-semibold">{T("Hasil untuk dimasukkan")}</legend>
        {data.results.map((h) => (
          <label key={h.id} className="flex min-h-11 items-center gap-3 py-1 text-[0.9375rem] leading-[1.375rem]">
            <input type="checkbox" checked={pilih.has(h.id)} onChange={() => tukar(h.id)} className="size-6 shrink-0 accent-magenta" />
            <span className="min-w-0 [overflow-wrap:anywhere]">{h.title}</span>
          </label>
        ))}
      </fieldset>
      <KotakTeks label={T("Perkara belum diputuskan (pilihan)")} name="terbuka" rows={3} maxLength={500} placeholder={T("Contoh: lokasi kedai, cara jual")} />
      <Ralat>{ralat}</Ralat>
      <Butang type="submit" sibuk={sibuk}>{T("Buat laporan")}</Butang>
    </form>
  );
}

const adaWeb = (l) => l.blocks.some((b) => (b.missing || []).some((x) => x.k === "web"));
const sumberTeks = (s) => `${s.source}. ${tarikhData(s.data_year_month)}.` + (s.source_url ? " " + s.source_url : "");

// Laporan sebagai teks biasa, untuk disalin dan dimuat turun. Susunan sama dengan skrin.
function sebagaiTeks(l) {
  const bahagian = [l.title, T("Projek: {0}", l.project) + "\n" + T("Dibuat: {0}", tarikh(l.created_at))];
  l.blocks.forEach((b, i) => bahagian.push([`${i + 1}. ${b.title}`, T("Dijawab {0}", tarikh(b.answered_at)), b.text,
    ...b.figures.map((f) => "- " + f.value + " (" + f.source + ". " + tarikhData(f.data_year_month) + ". " + T("Status: {0}.", T(f.status_label)) + ")"), ayatTiada(b.missing || []), ...ayatNota(b.missing)].filter(Boolean).join("\n")));
  if (l.open_items) bahagian.push(T("Perkara belum diputuskan") + "\n" + l.open_items);
  bahagian.push([T("Sumber"), ...(l.sources.length ? l.sources.map((s) => "- " + sumberTeks(s)) : adaWeb(l) ? [T("Sumber dari internet disenaraikan di bawah setiap jawapan.")] : [T("Tiada angka bersumber dalam laporan ini.")])].join("\n"));
  bahagian.push(T("Angka mungkin sudah berubah selepas tarikh jawapan.") + " " + penafian());
  return bahagian.join("\n\n") + "\n";
}

const muatTurun = (l) => simpanFail(namaFail(l.title), sebagaiTeks(l));

export function Laporan({ id }) {
  const { data: l, status } = useMuat("/reports/" + id);
  const [padam, setPadam] = useState(false);
  return (
    <Skrin tajuk={l?.title || T("Laporan")} balik="/dokumen" aktif="dokumen"
      kanan={<ButangIkon nama="tong" label={T("Padam laporan")} className="text-bahaya disabled:opacity-60" disabled={!l} onClick={() => setPadam(true)} />}>
      {status || (
        <>
          <p className="text-sm text-tinta2 [overflow-wrap:anywhere]">{T("Projek: {0}", l.project)}<br />{T("Dibuat: {0}", tarikh(l.created_at))}</p>
          <div className="flex flex-col gap-2 print:hidden">
            <Butang onClick={() => cetak(l.title)}><Pixel nama="pdf" />{T("Simpan sebagai PDF")}</Butang>
            <p className="text-center text-xs text-tinta2">{T("Pilih Simpan sebagai PDF dalam skrin cetakan telefon anda.")}</p>
            <div className="flex flex-wrap justify-center gap-x-4">
              <ButangSalin teks={sebagaiTeks(l)} label={T("Salin teks")} className="px-2 text-sm text-ungu" />
              <button type="button" onClick={() => muatTurun(l)} className="flex min-h-11 items-center gap-2 px-2 text-sm font-semibold text-ungu"><Pixel nama="teks" />{T("Muat turun teks")}</button>
            </div>
          </div>
          {l.blocks.map((b, i) => (
            <section key={i} className="flex flex-col gap-2 border-t border-lilac pt-4">
              <h2 className="font-tajuk text-lg leading-6 font-bold [overflow-wrap:anywhere]">{i + 1}. {b.title}</h2>
              <p className="text-xs text-tinta2">{T("Dijawab {0}", tarikh(b.answered_at))}</p>
              <p className="text-[0.9375rem] leading-[1.375rem] whitespace-pre-wrap [overflow-wrap:anywhere]">{b.text}</p>
              {b.figures.length > 0 && <ul className="flex flex-col gap-2">{b.figures.map((f, j) => <Angka key={j} f={f} />)}</ul>}
              {ayatTiada(b.missing || []) && <p className="text-sm text-tinta2 [overflow-wrap:anywhere]">{ayatTiada(b.missing)}</p>}
              <NotaKerja kerja={b.missing} />
            </section>
          ))}
          {l.open_items && (
            <section className="flex flex-col gap-2 border-t border-lilac pt-4">
              <h2 className="font-tajuk text-lg font-bold">{T("Perkara belum diputuskan")}</h2>
              <p className="text-[0.9375rem] leading-[1.375rem] whitespace-pre-wrap [overflow-wrap:anywhere]">{l.open_items}</p>
            </section>
          )}
          <section className="flex flex-col gap-2 border-t border-lilac pt-4">
            <h2 className="font-tajuk text-lg font-bold">{T("Sumber")}</h2>
            {l.sources.length === 0 ? <p className="text-[0.9375rem] leading-[1.375rem]">{T(adaWeb(l) ? "Sumber dari internet disenaraikan di bawah setiap jawapan." : "Tiada angka bersumber dalam laporan ini.")}</p>
              : <ul className="flex list-disc flex-col gap-1 pl-5 text-sm">{l.sources.map((s, i) => <li key={i} className="[overflow-wrap:anywhere]">{sumberTeks(s)}</li>)}</ul>}
            <p className="text-xs leading-[1.125rem] text-tinta2">{T("Angka mungkin sudah berubah selepas tarikh jawapan.")}{" "}{penafian()}</p>
          </section>
        </>
      )}
      {padam && <Sahkan tajuk={T("Padam laporan ini?")} ayat={T("Laporan ini dipadam dan tidak boleh dikembalikan. Hasil dalam projek kekal.")} butang={T("Padam laporan")} tutup={() => setPadam(false)}
        buat={async () => { await api("DELETE", "/reports/" + id); kembali("/dokumen"); }} />}
    </Skrin>
  );
}
