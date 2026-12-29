// Titik mula saya (diisi pengguna sendiri) dan Memori agent (apa yang agent ingat, dengan persetujuan).
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Ikon } from "../ikon.jsx";
import { Pautan } from "../laluan.jsx";
import { Butang, Dialog, KotakTeks, Makluman, Medan, Pilih, Ralat, Sahkan, Skrin, useBorang, useMuat } from "../komponen.jsx";

export function ButiranSaya() {
  const { data, setData, status } = useMuat("/profile");
  const [pusingan, setPusingan] = useState(0); // borang dibina semula selepas dipadam
  return (
    <Skrin tajuk={T("Titik mula saya")}>
      <p className="text-sm text-tinta2">{T("Semua pilihan. Agent guna butiran ini dalam semua ruangan.")}</p>
      {status || <Borang key={pusingan} data={data} dipadam={() => {
        setData({ ...data, profile: {} });
        setPusingan(pusingan + 1);
      }} />}
    </Skrin>
  );
}

const TAMBAHAN = ["needs", "skills", "assets", "helpers", "hours", "state", "district", "industry", "business_name", "channels", "entity_type", "ssm_number"];

function Borang({ data, dipadam }) {
  const p = data.profile;
  const [negeri, setNegeri] = useState(p.state || "");
  const [daerah, setDaerah] = useState(p.district || "");
  const [lagi, setLagi] = useState(TAMBAHAN.some((k) => p[k]));
  const [pesan, setPesan] = useState("");
  const [padam, setPadam] = useState(false);
  const { ralat, setRalat, sibuk, onSubmit } = useBorang(async (b) => {
    setPesan("");
    await api("PUT", "/profile", b);
    setPesan(T("Butiran disimpan."));
  });
  const daerahNegeri = data.options.states.find((s) => s.negeri === negeri)?.daerah || [];
  return (<>
    <form onSubmit={onSubmit} onChange={() => { setPesan(""); setRalat(""); }} className="flex flex-col gap-4">
      <Pilih label={T("Di mana anda sekarang?")} name="purpose" kosong={T("Pilih satu")} defaultValue={p.purpose || ""} pilihan={[["mula", T("Saya nak mula berniaga")], ["sudah", T("Saya sudah berniaga")]]} />
      <Medan label={T("Apa yang anda jual atau minat?")} name="product" semak defaultValue={p.product || ""} maxLength={100} placeholder={T("Contoh: kuih, pakaian")} autoComplete="off" />
      <Medan label={T("Apa yang anda mahu capai?")} name="goal" semak defaultValue={p.goal || ""} maxLength={200} placeholder={T("Contoh: buka kedai pertama")} autoComplete="off" />
      <Pilih label={T("Berapa modal yang ada?")} name="capital_range" kosong={T("Pilih satu")} defaultValue={p.capital_range || ""} pilihan={data.options.capital.map(([k, nama]) => [k, T(nama)])} />
      <Medan label={T("Jumlah tepat (RM), pilihan")} name="capital" defaultValue={p.capital || ""} inputMode="numeric" maxLength={14} placeholder={T("Contoh: 400")} autoComplete="off" bantuan={T("Jika diisi, agent guna jumlah ini.")} />
      <button type="button" aria-expanded={lagi} aria-controls="tambahan" onClick={() => setLagi(!lagi)} className="flex min-h-11 items-center text-sm font-semibold text-ungu">{lagi ? T("Tutup butiran tambahan") : T("Tambah lagi")}</button>
      <div id="tambahan" hidden={!lagi} className={lagi ? "flex flex-col gap-4" : ""}>
        <Medan label={T("Apa yang anda perlukan sekarang?")} name="needs" semak defaultValue={p.needs || ""} maxLength={200} placeholder={T("Contoh: pelanggan pertama")} autoComplete="off" />
        <Medan label={T("Apa yang anda pandai buat?")} name="skills" semak defaultValue={p.skills || ""} maxLength={200} placeholder={T("Contoh: masak, ambil gambar")} autoComplete="off" />
        <Medan label={T("Apa yang sudah ada?")} name="assets" semak defaultValue={p.assets || ""} maxLength={200} placeholder={T("Contoh: dapur, motor, mesin, tapak")} autoComplete="off" />
        <Pilih label={T("Siapa yang membantu?")} name="helpers" kosong={T("Pilih satu")} defaultValue={p.helpers || ""} pilihan={data.options.helpers.map(([k, nama]) => [k, T(nama)])} />
        <Medan label={T("Berapa jam seminggu?")} name="hours" defaultValue={p.hours || ""} inputMode="numeric" maxLength={3} placeholder={T("Contoh: 20")} autoComplete="off" />
        <Pilih label={T("Negeri")} name="state" kosong={T("Pilih negeri")} value={negeri} onChange={(e) => { setNegeri(e.target.value); setDaerah(""); }} pilihan={data.options.states.map((s) => [s.negeri, s.negeri])} />
        <Pilih label={T("Daerah")} name="district" kosong={negeri ? T("Pilih daerah") : T("Pilih negeri dahulu")} value={daerah} onChange={(e) => setDaerah(e.target.value)} disabled={!negeri} pilihan={daerahNegeri.map((d) => [d, d])} />
        <Pilih label={T("Industri")} name="industry" kosong={T("Pilih industri")} defaultValue={p.industry || ""} pilihan={data.options.industries.map((i) => [i.id, T(i.name)])} />
        <Medan label={T("Nama bisnes")} name="business_name" semak defaultValue={p.business_name || ""} maxLength={100} autoComplete="organization" bantuan={T("Tidak dihantar kepada penyedia AI.")} />
        <Pilih label={T("Saluran jualan")} name="channels" kosong={T("Pilih satu")} defaultValue={p.channels || ""} pilihan={[["online", T("Dalam talian")], ["fizikal", T("Fizikal")], ["kedua-dua", T("Kedua-duanya")]]} />
        <Pilih label={T("Jenis entiti")} name="entity_type" kosong={T("Pilih satu")} defaultValue={p.entity_type || ""} pilihan={[["individu", T("Individu")], ["berdaftar", T("Perniagaan berdaftar")], ["sdn_bhd", T("Sdn Bhd")]]} />
        <Medan label={T("Nombor SSM")} name="ssm_number" defaultValue={p.ssm_number || ""} maxLength={20} autoComplete="off" autoCapitalize="characters" bantuan={T("Ditaip sendiri, tidak disahkan. Tidak dihantar kepada penyedia AI.")} />
      </div>
      <Ralat>{ralat}</Ralat>
      <Makluman>{pesan}</Makluman>
      <div className="flex flex-col gap-1">
        <Butang type="submit" sibuk={sibuk}>{T("Simpan butiran")}</Butang>
        <Butang jenis="teks" className="text-bahaya!" onClick={() => setPadam(true)}>{T("Padam semua butiran")}</Butang>
      </div>
    </form>
    {padam && <Sahkan tajuk={T("Padam semua butiran?")} ayat={T("Semua yang anda isi di sini dipadam. Ruangan dan memori agent kekal.")} butang={T("Padam butiran")} tutup={() => setPadam(false)}
        buat={async () => { await api("DELETE", "/profile"); setPadam(false); dipadam(); }} />}
  </>);
}

const ISI_FOLDER = {
  bisnes: ["Status, jualan, matlamat dan ringkasan setiap ruangan.", 'Belum ada catatan. Sebut dalam sembang, contohnya "saya jual kuih".'],
  gaya: ["Cara anda suka dijawab.", 'Belum ada catatan. Tambah di sini, atau taip "ingat, jawab pendek" dalam sembang.'],
  lain: ["Apa-apa yang anda minta agent ingat.", 'Belum ada catatan. Tambah di sini, atau taip "ingat, saya nak buka kedai selepas raya" dalam sembang.'],
};
export const NAMA_FOLDER = { bisnes: "Bisnes saya", gaya: "Cara jawapan", lain: "Perkara lain" };

export function MemoriAgent({ setAkaun }) {
  const { data, muat, status } = useMuat("/memory");
  const [dialog, setDialog] = useState("");
  const [ralat, setRalat] = useState("");
  const [simpan, setSimpan] = useState(false);
  const tutup = () => setDialog("");
  const suis = async (on) => {
    await api("POST", "/account/memory", { on });
    setAkaun((a) => ({ ...a, memory: on }));
    await muat();
  };
  const hidupkan = async () => {
    setRalat("");
    setSimpan(true);
    try { await suis(true); } catch (x) { setRalat(x.message); } finally { setSimpan(false); }
  };
  const jumlah = data?.folders.reduce((n, f) => n + f.items.length, 0) || 0;
  return (
    <Skrin tajuk={T("Memori agent")}>
      <p className="text-sm text-tinta2">{T("Setiap ruangan ada memorinya sendiri, dan ruangan baharu bermula kosong. Cara jawapan dan perkara yang anda tambah di sini dipakai dalam semua ruangan.")}</p>
      {status || <>
        <label className="flex min-h-13 items-center justify-between gap-3 rounded-2xl kaca px-4 py-2 text-[0.9375rem] font-semibold">
          {T("Biarkan agent ingat")}
          <input type="checkbox" checked={data.on} disabled={simpan} onChange={() => (data.on ? setDialog("mati") : hidupkan())} className="size-6 shrink-0 accent-magenta" />
        </label>
        <Ralat>{ralat}</Ralat>
        {!data.on && <p className="text-[0.9375rem] leading-[1.375rem]">{T("Memori dimatikan. Agent tidak menyimpan apa-apa tentang anda.")}</p>}
        {data.on && (
          <ul className="flex flex-col gap-3">
            {data.folders.map((f) => (
              <li key={f.id}>
                <Pautan ke={"/memori/" + f.id} className="flex min-h-18 items-center gap-3 rounded-2xl border border-nude px-4 py-3 active:bg-lilac">
                  <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-lilac text-ungu"><Ikon nama="projek" saiz={22} /></span>
                  <span className="flex min-w-0 flex-1 flex-col">
                    <span className="text-[0.9375rem] leading-[1.375rem] font-semibold">{T(f.name)}</span>
                    <span className="text-xs text-tinta2">{T(ISI_FOLDER[f.id][0])}</span>
                  </span>
                  <span className="shrink-0 text-xs font-semibold text-ungu">{f.items.length ? T("{0} catatan", f.items.length) : T("Kosong")}</span>
                </Pautan>
              </li>
            ))}
          </ul>
        )}
        {jumlah > 0 && <Butang jenis="teks" className="text-bahaya!" onClick={() => setDialog("semua")}>{T("Padam semua catatan")}</Butang>}
      </>}
      {dialog === "mati" && <Sahkan tajuk={T("Matikan memori agent?")} ayat={T("Semua catatan dalam ketiga-tiga folder akan dipadam. Ruangan, mesej dan Titik mula saya kekal.")} butang={T("Matikan dan padam memori")} tutup={tutup}
        buat={async () => { await suis(false); tutup(); }} />}
      {dialog === "semua" && <Sahkan tajuk={T("Padam semua catatan?")} ayat={T("Agent akan lupa semua dalam ketiga-tiga folder, tetapi boleh mencatat semula perkara baharu.")} butang={T("Padam semua")} tutup={tutup}
        buat={async () => { await api("DELETE", "/memory"); await muat(); tutup(); }} />}
    </Skrin>
  );
}

const teksCatatan = (i) => (i.label === "Status" ? T(i.text) : i.text); // status datang daripada kod; yang lain ditulis pengguna

export function FolderMemori({ id }) {
  const { data, muat, status } = useMuat("/memory");
  const [dialog, setDialog] = useState(null); // {jenis, item}
  const tutup = () => setDialog(null);
  const folder = data?.folders.find((f) => f.id === id);
  const penuh = Boolean(folder?.limit && folder.items.length >= folder.limit);
  const butangKecil = "flex min-h-11 items-center px-3 text-sm font-semibold";
  const selesai = async () => {
    await muat();
    tutup();
    document.querySelector("h1")?.focus();
  };
  return (
    <Skrin tajuk={T(NAMA_FOLDER[id])} balik="/memori">
      <p className="text-sm text-tinta2">{T(ISI_FOLDER[id][0])}</p>
      {status || (!data.on ? <p className="text-[0.9375rem] leading-[1.375rem]">{T("Memori dimatikan. Hidupkan dalam Memori agent.")}</p> : <>
        {folder.add_max && <Butang jenis="kedua" disabled={penuh} onClick={() => setDialog({ jenis: "tambah" })}><Ikon nama="tambah" saiz={20} tebal={2} />{T("Tambah catatan")}</Butang>}
        {penuh && <p className="text-sm">{T("Folder ini sudah penuh ({0} catatan). Padam yang lama dahulu.", folder.limit)}</p>}
        {folder.items.length === 0 && <p className="text-[0.9375rem] leading-[1.375rem]">{T(ISI_FOLDER[id][1])}</p>}
        {folder.items.length > 0 && (
          <ul className="flex flex-col gap-3">
            {folder.items.map((i) => (
              <li key={i.path} className="flex flex-col gap-1 rounded-2xl border border-nude px-4 pt-3 pb-1">
                {id === "bisnes" && <h2 className="text-xs font-semibold text-bahaya">{T(i.label)}</h2>}
                <p className="text-[0.9375rem] leading-[1.375rem] font-semibold whitespace-pre-wrap [overflow-wrap:anywhere]">{teksCatatan(i)}</p>
                {i.room && <p className="text-xs text-tinta2 [overflow-wrap:anywhere]">{T("Dari ruangan: {0}", i.room)}</p>}
                <div className="-ml-3 flex">
                  <button type="button" aria-label={T("Ubah {0}: {1}", T(i.label), teksCatatan(i).slice(0, 40))} className={butangKecil + " text-ungu"} onClick={() => setDialog({ jenis: "ubah", item: i })}>{T("Ubah")}</button>
                  <button type="button" aria-label={T("Padam {0}: {1}", T(i.label), teksCatatan(i).slice(0, 40))} className={butangKecil + " text-bahaya"} onClick={() => setDialog({ jenis: "padam", item: i })}>{T("Padam")}</button>
                </div>
              </li>
            ))}
          </ul>
        )}
        {folder.items.length > 0 && <Butang jenis="teks" className="text-bahaya!" onClick={() => setDialog({ jenis: "folder" })}>{T("Padam semua dalam folder ini")}</Butang>}
      </>)}
      {dialog?.jenis === "tambah" && <BorangCatatan tajuk={T("Tambah catatan")} label={T(folder.name)} maks={folder.add_max} tutup={tutup}
        hantar={async (teks) => { await api("POST", "/memory/nota", { folder: id, text: teks }); await selesai(); }} />}
      {dialog?.jenis === "ubah" && <BorangCatatan tajuk={T("Ubah catatan")} label={T(dialog.item.label)} teks={dialog.item.text} maks={dialog.item.max} tutup={tutup}
        hantar={async (teks) => { await api("PATCH", "/memory/" + dialog.item.path, { text: teks }); await muat(); tutup(); }} />}
      {dialog?.jenis === "padam" && <Sahkan tajuk={T("Padam catatan ini?")} ayat={T(dialog.item.label) + ": " + teksCatatan(dialog.item)} butang={T("Padam")} tutup={tutup}
        buat={async () => {
          await api("DELETE", "/memory/" + dialog.item.path).catch((x) => { if (x.status !== 404) throw x; }); // sudah dipadam di tab lain
          await selesai();
        }} />}
      {dialog?.jenis === "folder" && <Sahkan tajuk={T("Kosongkan {0}?", T(folder.name))} ayat={T("Semua catatan dalam folder ini dipadam. Folder lain, ruangan dan mesej kekal.")} butang={T("Padam semua")} tutup={tutup}
        buat={async () => { await api("DELETE", "/memory/folder/" + id); await selesai(); }} />}
    </Skrin>
  );
}

function BorangCatatan({ tajuk, label, teks = "", maks, hantar, tutup }) {
  const { ralat, sibuk, onSubmit } = useBorang((b) => hantar(b.teks));
  return (
    <Dialog tajuk={tajuk} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <KotakTeks label={label} name="teks" defaultValue={teks} rows={maks > 200 ? 6 : 3} maxLength={maks} required data-fokus />
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Simpan")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}
