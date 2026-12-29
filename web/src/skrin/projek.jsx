// Tab Projek (peringkat 3): senarai projek, isi satu projek (Ruangan dan Hasil) dan satu Hasil.
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Ikon } from "../ikon.jsx";
import { Pixel } from "../pixel.jsx";
import { Pautan, kembali, pergi } from "../laluan.jsx";
import { BarBawah, Butang, ButangIkon, Dialog, Jawapan, KAD, KepalaUtama, Medan, Ralat, Rangka, Sahkan, Skrin, Tajuk, tarikh, useBorang, useMuat } from "../komponen.jsx";

export function SenaraiProjek({ bukaMenu }) {
  const { data, status } = useMuat("/projects");
  const [baharu, setBaharu] = useState(false);
  return (
    <Rangka className="h-dvh">
      <KepalaUtama bukaMenu={bukaMenu}><ButangIkon nama="tambah" label={T("Projek baharu")} className="text-ungu" onClick={() => setBaharu(true)} /></KepalaUtama>
      <main className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 pt-2 pb-9">
        <Tajuk>{T("Projek")}</Tajuk>
        {status || (data.projects.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 pb-10 text-center">
            <div className="flex size-22 items-center justify-center rounded-full bg-lilac text-ungu"><Pixel nama="folder" saiz={48} /></div>
            <h2 className="font-tajuk text-xl leading-7 font-bold">{T("Belum ada projek")}</h2>
            <p className="max-w-72 text-[0.9375rem] leading-[1.375rem] text-tinta2">{T("Kumpulkan ruangan dan jawapan penting anda di satu tempat.")}</p>
            <Butang onClick={() => setBaharu(true)}>{T("Cipta projek pertama")}</Butang>
          </div>
        ) : (
          <ul className="flex flex-col gap-3">
            {data.projects.map((p) => (
              <li key={p.id}>
                <Pautan ke={"/projek/" + p.id} className={KAD}>
                  <Pixel nama="folder" />
                  <span className="flex min-w-0 flex-col">
                    <span className="text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{p.name}</span>
                    <span className="text-xs text-tinta2">{T("{0} ruangan, {1} hasil", p.rooms, p.results)}</span>
                  </span>
                </Pautan>
              </li>
            ))}
          </ul>
        ))}
      </main>
      <BarBawah aktif="projek" />
      {baharu && (
        <Dialog tajuk={T("Projek baharu")} tutup={() => setBaharu(false)}>
          <BorangNama butang={T("Cipta projek")} batal={() => setBaharu(false)} hantar={async (name) => pergi("/projek/" + (await api("POST", "/projects", { name })).id)} />
        </Dialog>
      )}
    </Rangka>
  );
}

function BorangNama({ nama = "", butang, hantar, batal }) {
  const { ralat, sibuk, onSubmit } = useBorang((b) => hantar(b.nama.trim()));
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4">
      <Medan label={T("Nama projek")} name="nama" semak defaultValue={nama} maxLength={60} autoComplete="off" placeholder={T("Contoh: Kedai makan Selangor")} required data-fokus />
      <Ralat>{ralat}</Ralat>
      <Butang type="submit" sibuk={sibuk}>{butang}</Butang>
      <Butang jenis="teks" onClick={batal}>{T("Batal")}</Butang>
    </form>
  );
}

// Pilih projek sedia ada atau cipta baharu. `pilih` menerima projek, atau null untuk mengeluarkan daripada projek `semasa`.
export function PilihProjek({ tajuk, ayat, semasa = null, pilih, tutup }) {
  const { data, muat, status } = useMuat("/projects");
  const [baharu, setBaharu] = useState(false);
  const [ralat, setRalat] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const buat = async (p) => {
    if (sibuk) return;
    setRalat("");
    setSibuk(true);
    try {
      await pilih(p);
    } catch (x) {
      setRalat(x.message);
      setSibuk(false);
    }
  };
  const cipta = async (name) => {
    const { id } = await api("POST", "/projects", { name });
    await muat(); // jika langkah seterusnya gagal, projek baharu sudah ada dalam senarai
    setBaharu(false);
    await buat({ id, name });
  };
  if (baharu) return <Dialog key="baharu" tajuk={T("Projek baharu")} tutup={tutup}><BorangNama butang={T("Cipta dan simpan")} batal={() => setBaharu(false)} hantar={cipta} /></Dialog>;
  return (
    <Dialog key="pilih" tajuk={tajuk} tutup={tutup}>
      {ayat && <p className="text-sm text-tinta2">{ayat}</p>}
      {status || (
        <ul className="flex max-h-72 flex-col gap-2 overflow-y-auto">
          {data.projects.map((p) => (
            <li key={p.id}>
              <button type="button" disabled={sibuk || p.id === semasa} onClick={() => buat(p)} className={KAD + " w-full text-left min-h-13! disabled:opacity-60"}>
                {p.id === semasa ? <Ikon nama="tanda" saiz={32} className="text-ungu" /> : <Pixel nama="folder" />}
                <span className="min-w-0 text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{p.name}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <Ralat>{ralat}</Ralat>
      <Butang jenis="kedua" disabled={sibuk} onClick={() => setBaharu(true)}><Ikon nama="tambah" saiz={20} tebal={2} />{T("Projek baharu")}</Butang>
      {semasa && <Butang jenis="teks" className="text-bahaya!" disabled={sibuk} onClick={() => buat(null)}>{T("Keluarkan daripada projek")}</Butang>}
      <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
    </Dialog>
  );
}

const tabTerakhir = new Map(); // tab yang dipilih kekal bila pengguna kembali ke projek yang sama

export function Projek({ id }) {
  const { data, setData, status } = useMuat("/projects/" + id);
  const [pilihan, setPilihan] = useState(tabTerakhir.get(id) || "");
  const [dialog, setDialog] = useState("");
  const tab = pilihan || (data?.results.length ? "hasil" : "ruangan");
  return (
    <Skrin tajuk={data?.name || T("Projek")} balik="/projek" aktif="projek"
      kanan={<ButangIkon nama="lagi" label={T("Pilihan projek")} className="text-ungu disabled:opacity-60" disabled={!data} onClick={() => setDialog("pilihan")} />}>
      {status || (
        <>
          <Butang onClick={() => pergi("/", { keadaan: { projek: { id, name: data.name } } })}><Ikon nama="tambah" saiz={20} tebal={2} />{T("Sembang baharu")}</Butang>
          <div role="group" aria-label={T("Isi projek")} className="flex gap-1 rounded-full bg-lilac p-1">
            {[["ruangan", T("Ruangan"), data.rooms.length], ["hasil", T("Hasil"), data.results.length]].map(([k, nama, n]) => (
              <button key={k} type="button" aria-pressed={tab === k} onClick={() => { tabTerakhir.set(id, k); setPilihan(k); }}
                className={"min-h-11 flex-1 rounded-full text-sm font-semibold " + (tab === k ? "bg-latar text-tinta" : "text-tinta2")}>{nama} ({n})</button>
            ))}
          </div>
          {tab === "ruangan" ? (data.rooms.length === 0
            ? <p className="text-[0.9375rem] leading-[1.375rem]">{T("Belum ada ruangan. Tekan Sembang baharu untuk mula.")}</p>
            : <ul className="flex flex-col gap-3">{data.rooms.map((r) => (
              <li key={r.id}><Pautan ke={"/ruangan/" + r.id} className={KAD}><Ikon nama="sembang" saiz={20} className="text-ungu" /><span className="min-w-0 text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{r.title}</span></Pautan></li>
            ))}</ul>
          ) : (data.results.length === 0
            ? <p className="text-[0.9375rem] leading-[1.375rem]">{T("Belum ada Hasil. Dalam sembang, buka menu tiga titik dan tekan Simpan jawapan terakhir.")}</p>
            : <ul className="flex flex-col gap-3">{data.results.map((h) => (
              <li key={h.id}><Pautan ke={"/hasil/" + h.id} className={KAD}>
                <Ikon nama="dokumen" saiz={20} className="text-ungu" />
                <span className="flex min-w-0 flex-col"><span className="text-[0.9375rem] leading-[1.375rem] font-semibold [overflow-wrap:anywhere]">{h.title}</span><span className="text-xs text-tinta2">{T("Disimpan {0}", tarikh(h.created_at))}</span></span>
              </Pautan></li>
            ))}</ul>
          )}
          {data.results.length > 0 && <Butang jenis="kedua" ke={"/projek/" + id + "/laporan"}>{T("Buat laporan")}</Butang>}
        </>
      )}
      {dialog === "pilihan" && (
        <Dialog tajuk={T("Pilihan projek")} tutup={() => setDialog((d) => (d === "pilihan" ? "" : d))}>
          <Butang jenis="kedua" ke={"/projek/" + id + "/muat-turun"}><Ikon nama="turun" saiz={20} />{T("Muat turun projek")}</Butang>
          <Butang jenis="kedua" onClick={() => setDialog("nama")}><Ikon nama="pensel" saiz={20} />{T("Tukar nama")}</Butang>
          <Butang jenis="kedua" className="border-bahaya! text-bahaya!" onClick={() => setDialog("padam")}><Ikon nama="tong" saiz={20} />{T("Padam projek")}</Butang>
        </Dialog>
      )}
      {dialog === "nama" && (
        <Dialog tajuk={T("Tukar nama")} tutup={() => setDialog("")}>
          <BorangNama nama={data.name} butang={T("Simpan")} batal={() => setDialog("")} hantar={async (name) => { await api("PATCH", "/projects/" + id, { name }); setData({ ...data, name }); setDialog(""); }} />
        </Dialog>
      )}
      {dialog === "padam" && <Sahkan tajuk={T("Padam projek ini?")} butang={T("Padam projek")} tutup={() => setDialog("")}
        ayat={data.results.length || data.reports ? T("{0} Hasil dan {1} laporan dalam projek ini dipadam dan tidak boleh dikembalikan. Ruangan anda kekal.", data.results.length, data.reports) : T("Ruangan anda kekal.")}
        buat={async () => { await api("DELETE", "/projects/" + id); kembali("/projek"); }} />}
    </Skrin>
  );
}

export function Hasil({ id }) {
  const { data, status } = useMuat("/results/" + id);
  const [padam, setPadam] = useState(false);
  return (
    <Skrin tajuk={T("Hasil")} balik={data ? "/projek/" + data.project_id : "/projek"} aktif="projek"
      kanan={<ButangIkon nama="tong" label={T("Padam Hasil")} className="text-bahaya disabled:opacity-60" disabled={!data} onClick={() => setPadam(true)} />}>
      {status || (
        <>
          <div className="flex flex-col gap-1">
            <h2 className="text-[1.0625rem] leading-6 font-bold [overflow-wrap:anywhere]">{data.title}</h2>
            <p className="text-xs text-tinta2">{T("Dijawab {0}. Angka mungkin sudah berubah selepas tarikh itu.", tarikh(data.answered_at))}</p>
          </div>
          <article className="flex flex-col gap-3"><Jawapan m={data} salin /></article>
          {data.room_id && <Butang jenis="kedua" ke={"/ruangan/" + data.room_id}>{T("Buka ruangan asal")}</Butang>}
        </>
      )}
      {padam && <Sahkan tajuk={T("Padam Hasil ini?")} ayat={T("Salinan ini dipadam. Ruangan asal dan laporan yang sudah dibuat tidak berubah.")} butang={T("Padam Hasil")} tutup={() => setPadam(false)}
        buat={async () => { await api("DELETE", "/results/" + id); kembali("/projek/" + data.project_id); }} />}
    </Skrin>
  );
}
