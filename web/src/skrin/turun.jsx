// Muat turun satu sembang atau satu projek sebagai PDF (melalui cetakan pelayar) atau teks (Faz 2026-12-27).
import { T } from "../bahasa.js";
import { Pixel } from "../pixel.jsx";
import { Butang, cetak, failTeks, namaFail, nilaiButir, penafian, simpanFail, Skrin, useMuat } from "../komponen.jsx";

export function MuatTurun({ jenis, id }) {
  const { data, status } = useMuat((jenis === "projek" ? "/projects/" : "/rooms/") + id + "/export");
  const teks = () => failTeks(data.title, data) + "\n" + penafian() + "\n";
  return (
    <Skrin tajuk={data?.title || T("Muat turun")} balik={`/${jenis}/${id}`} aktif={jenis === "projek" ? "projek" : "sembang"}>
      {status || <>
        <div className="flex flex-col gap-2 print:hidden">
          <Butang onClick={() => cetak(data.title)}><Pixel nama="pdf" />{T("Simpan sebagai PDF")}</Butang>
          <p className="text-center text-xs text-tinta2">{T("Pilih Simpan sebagai PDF dalam skrin cetakan telefon anda.")}</p>
          <Butang jenis="kedua" onClick={() => simpanFail(namaFail(data.title), teks())}><Pixel nama="teks" />{T("Muat turun teks")}</Butang>
        </div>
        {data.sections.length === 0 && <p className="text-[0.9375rem] leading-[1.375rem]">{T("Projek ini masih kosong.")}</p>}
        {data.sections.map((s) => (
          <section key={s.title} className="flex flex-col gap-2 border-t border-lilac pt-4">
            <h2 className="font-tajuk text-lg font-bold">{T(s.title)}</h2>
            {s.items.map((i, n) => (i.length === 0 ? <hr key={n} className="my-2 border-lilac last:hidden" /> : (
              <div key={n} className="text-[0.9375rem] leading-[1.375rem]">
                <h3 className="text-xs font-semibold text-tinta2">{T(i[0])}</h3>
                <p className="whitespace-pre-wrap [overflow-wrap:anywhere]">{nilaiButir(i)}</p>
              </div>
            )))}
          </section>
        ))}
        <p className="text-xs leading-[1.125rem] text-tinta2">{T("Angka mungkin sudah berubah selepas tarikh jawapan.")}{" "}{penafian()}</p>
      </>}
    </Skrin>
  );
}
