// Catatan jualan sebenar (Faz 2026-12-27): dicatat oleh agent dalam sembang apabila pengguna memberitahu jualannya; di sini ia dilihat, diubah dan dipadam.
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Ikon } from "../ikon.jsx";
import { Butang, Dialog, Medan, Ralat, Sahkan, Skrin, tarikh, useBorang, useMuat } from "../komponen.jsx";

const nombor = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");

export function CatatanJualan() {
  const { data, muat, status } = useMuat("/sales");
  const [dialog, setDialog] = useState(null); // {jenis, r}
  const tutup = () => setDialog(null);
  const butang = "flex min-h-11 items-center px-3 text-sm font-semibold";
  return (
    <Skrin tajuk={T("Catatan jualan")}>
      <p className="text-sm text-tinta2">{T("Jualan sebenar yang anda beritahu agent. Agent membandingkannya dengan rancangan anda.")}</p>
      {status || (data.sales.length === 0
        ? <p className="text-[0.9375rem] leading-[1.375rem]">{T("Belum ada catatan. Dalam sembang, taip contohnya: catat, hari ini jual 12 bungkus nasi lemak, belanja RM30.")}</p>
        : <ul className="flex flex-col gap-3">
          {data.sales.map((r) => (
            <li key={r.id} className="flex flex-col gap-1 rounded-2xl border border-nude px-4 pt-3 pb-1">
              <h2 className="text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{r.item}: {T("{0} terjual", nombor(r.units))}</h2>
              <p className="text-xs text-tinta2 [overflow-wrap:anywhere]">{tarikh(r.date + "T04:00:00Z")}{r.project && ", " + r.project}</p>
              {(r.sales || r.spend || r.plan) && <p className="text-sm">{[r.sales && T("Masuk RM{0}", nombor(r.sales)), r.spend && T("Belanja RM{0}", nombor(r.spend)), r.plan && T("Rancangan {0} sehari", nombor(r.plan))].filter(Boolean).join(". ")}</p>}
              <div className="-ml-3 flex">
                <button type="button" aria-label={T("Ubah catatan {0}", r.item)} className={butang + " text-ungu"} onClick={() => setDialog({ jenis: "ubah", r })}>{T("Ubah")}</button>
                <button type="button" aria-label={T("Padam catatan {0}", r.item)} className={butang + " text-bahaya"} onClick={() => setDialog({ jenis: "padam", r })}>{T("Padam")}</button>
              </div>
            </li>
          ))}
        </ul>)}
      <Butang jenis="kedua" ke="/"><Ikon nama="sembang" saiz={20} />{T("Buka Sembang")}</Butang>
      {dialog?.jenis === "ubah" && <Ubah r={dialog.r} tutup={tutup} siap={async () => { await muat(); tutup(); }} />}
      {dialog?.jenis === "padam" && <Sahkan tajuk={T("Padam catatan ini?")} ayat={T("Jualan ini dipadam dan tidak boleh dikembalikan. Ruangan asalnya kekal.")} butang={T("Padam")} tutup={tutup}
        buat={async () => { await api("DELETE", "/sales/" + dialog.r.id); await muat(); tutup(); }} />}
    </Skrin>
  );
}

function Ubah({ r, tutup, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => { await api("PATCH", "/sales/" + r.id, b); await siap(); });
  const angka = { inputMode: "decimal", autoComplete: "off", maxLength: 14 };
  return (
    <Dialog tajuk={T("Ubah catatan")} tutup={tutup}>
      <form onSubmit={onSubmit} className="-mx-1 flex max-h-[70dvh] flex-col gap-3 overflow-y-auto p-1">
        <Medan label={T("Tarikh")} name="date" jenis="date" defaultValue={r.date} required />
        <Medan label={T("Barang")} name="item" semak defaultValue={r.item} maxLength={80} autoComplete="off" required />
        <div className="grid grid-cols-2 gap-3">
          <Medan label={T("Bilangan terjual")} name="units" defaultValue={r.units} required {...angka} />
          <Medan label={T("Rancangan sehari")} name="plan" defaultValue={r.plan || ""} {...angka} />
          <Medan label={T("Jumlah jualan (RM)")} name="sales" defaultValue={r.sales || ""} {...angka} />
          <Medan label={T("Belanja (RM)")} name="spend" defaultValue={r.spend || ""} {...angka} />
        </div>
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Simpan")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}
