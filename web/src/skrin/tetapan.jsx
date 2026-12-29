// Skrin 9: Tetapan akaun.
import { T } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { ROBOT, TEMA, tukarPaparan, usePaparan } from "../paparan.js";
import { Pixel } from "../pixel.jsx";
import { Ikon } from "../ikon.jsx";
import { Pautan, kembali } from "../laluan.jsx";
import { BarBawah, Butang, ButangIkon, ButangSalin, Dialog, Medan, PilihBahasa, PilihSatu, Ralat, Rangka, Tajuk, useBorang } from "../komponen.jsx";

const NAMA_ROBOT = { ungu: "Robot ungu", jambu: "Robot merah jambu", biru: "Robot biru", kuning: "Robot kuning" };
const NAMA_TEMA = { telefon: "Ikut telefon", cerah: "Cerah", gelap: "Malam Ungu", neon: "Malam Neon" };

const Bahagian = ({ tajuk, children }) => (
  <section className="flex flex-col gap-1 border-b border-lilac pb-4 last:border-0">
    <h2 className="font-tajuk text-lg font-bold">{tajuk}</h2>
    {children}
  </section>
);

const Baris = ({ nama, children }) => (
  <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-1 text-[0.9375rem]"><span>{nama}</span>{children}</div>
);

export function Tetapan({ akaun, setAkaun, logKeluar, akaunDipadam }) {
  const [dialog, setDialog] = useState("");
  const [idSokongan, setIdSokongan] = useState("");  // hilang semula apabila skrin ditinggalkan
  const paparan = usePaparan();
  const pautan = "flex min-h-11 items-center text-left text-[0.9375rem]";
  return (
    <Rangka className="h-dvh">
      <header className="flex h-14 shrink-0 items-center px-3 pt-2">
        <ButangIkon nama="kembali" label={T("Kembali")} onClick={() => kembali("/")} />
      </header>
      <main className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 pt-2 pb-9">
        <Tajuk>{T("Tetapan akaun")}</Tajuk>
        <Bahagian tajuk={T("Akaun")}>
          <p className="flex min-h-11 items-center justify-between gap-3 text-[0.9375rem]">{T("Nama pengguna")}<span className="min-w-0 truncate font-semibold">{akaun.display_name}</span></p>
          <p className="flex min-h-11 items-center justify-between gap-3 text-[0.9375rem]">{T("ID sokongan")}{idSokongan ? <span className="font-semibold">{idSokongan}</span>
            : <button type="button" className="min-h-11 font-semibold text-ungu" onClick={() => setDialog("sokongan")}>{T("Tunjuk ID")}</button>}</p>
        </Bahagian>
        <Bahagian tajuk={T("Paparan")}>
          <Baris nama={T("Bahasa")}><PilihBahasa /></Baris>
          <Baris nama={T("Tema")}>{/* Satu butang: setiap tekan menukar ke tema seterusnya, dan namanya ditulis pada butang (Faz 2026-12-28). */}
            <button type="button" onClick={() => tukarPaparan("tema", TEMA[(TEMA.indexOf(paparan.tema) + 1) % TEMA.length])}
              className="flex min-h-11 items-center gap-2 rounded-full bg-lilac px-4 text-sm font-semibold">
              <span aria-hidden="true" className="hantar size-4 rounded-full" /><span aria-live="polite">{T(NAMA_TEMA[paparan.tema])}</span><span className="sr-only">{T("Tukar tema")}</span>
            </button></Baris>
          <Baris nama={T("Saiz teks")}><PilihSatu label={T("Saiz teks")} nilai={paparan.saiz} tukar={(v) => tukarPaparan("saiz", v)}
            pilihan={[{ nilai: "biasa", teks: T("Biasa") }, { nilai: "besar", teks: T("Besar") }, { nilai: "terbesar", teks: T("Lebih besar") }]} /></Baris>
          <label className="flex min-h-13 items-center justify-between gap-3 py-1">
            <span className="flex flex-col"><span className="text-[0.9375rem]">{T("Fon robot")}</span><span className="text-xs text-tinta2">{T("Matikan jika anda lebih selesa membaca huruf biasa.")}</span></span>
            <input type="checkbox" checked={paparan.fon === "robot"} onChange={(e) => tukarPaparan("fon", e.target.checked ? "robot" : "biasa")} className="size-6 shrink-0 accent-magenta" />
          </label>
          <label className="flex min-h-13 items-center justify-between gap-3 py-1">
            <span className="flex flex-col"><span className="text-[0.9375rem]">{T("Hiasan musim")}</span><span className="text-xs text-tinta2">{T("Bintang, bunga atau salji yang jatuh pada skrin utama.")}</span></span>
            <input type="checkbox" checked={paparan.hiasan === "hidup"} onChange={(e) => tukarPaparan("hiasan", e.target.checked ? "hidup" : "mati")} className="size-6 shrink-0 accent-magenta" />
          </label>
          <label className="flex min-h-13 items-center justify-between gap-3 py-1">
            <span className="flex flex-col"><span className="text-[0.9375rem]">{T("Salji sentiasa bergerak")}</span><span className="text-xs text-tinta2">{T("Walaupun telefon anda meminta kurang gerakan.")}</span></span>
            <input type="checkbox" checked={paparan.salji === "sentiasa"} onChange={(e) => tukarPaparan("salji", e.target.checked ? "sentiasa" : "telefon")} className="size-6 shrink-0 accent-magenta" />
          </label>
          <Baris nama={T("Robot saya")}>
            <div role="radiogroup" aria-label={T("Robot saya")} className="flex gap-1.5">
              {ROBOT.map((w) => (
                <button key={w} type="button" role="radio" aria-checked={paparan.robot === w} aria-label={T(NAMA_ROBOT[w])} onClick={() => tukarPaparan("robot", w)}
                  className={"flex size-12 items-center justify-center rounded-2xl border-2 " + (paparan.robot === w ? "border-ungu bg-lilac" : "border-transparent")}><Pixel nama="robot" warna={w} /></button>
              ))}
            </div>
          </Baris>
        </Bahagian>
        <Bahagian tajuk="RoumLab">
          <Pautan ke="/penggunaan" className={pautan + " justify-between"}>{T("Penggunaan")}<Ikon nama="kanan" saiz={18} className="text-tinta2" /></Pautan>
          <Pautan ke="/keupayaan" className={pautan + " justify-between"}>{T("Apa yang agent boleh buat")}<Ikon nama="kanan" saiz={18} className="text-tinta2" /></Pautan>
        </Bahagian>
        <Bahagian tajuk={T("Privasi")}>
          <Pautan ke="/memori" className="flex min-h-13 items-center justify-between gap-3">
            <span className="flex flex-col"><span className="text-[0.9375rem]">{T("Memori agent")}</span><span className="text-xs text-tinta2">{T("Lihat, ubah atau padam apa yang agent ingat.")}</span></span>
            <span className="text-sm font-semibold text-ungu">{akaun.memory ? T("Hidup") : T("Mati")}</span>
          </Pautan>
          {akaun.learning !== null && akaun.learning !== undefined && <Belajar hidup={akaun.learning} tukar={(learning) => setAkaun((a) => ({ ...a, learning }))} />}
          <Pautan ke="/data-saya" className={pautan}>{T("Muat turun data saya")}</Pautan>
          <Pautan ke="/terma" className={pautan}>{T("Terma Penggunaan")}</Pautan>
          <Pautan ke="/privasi" className={pautan}>{T("Dasar Privasi")}</Pautan>
          <Pautan ke="/disclaimer" className={pautan}>{T("Disclaimer")}</Pautan>
        </Bahagian>
        <Bahagian tajuk={T("Keselamatan")}>
          <div className="flex min-h-13 items-center justify-between gap-3">
            <div>
              <p className="text-[0.9375rem]">{T("Pengesahan dua faktor (2FA)")}</p>
              <p className="text-xs text-tinta2">{akaun.totp_enabled ? T("Aktif") : T("Aplikasi pengesah dan 10 kod pemulihan")}</p>
            </div>
            <Butang jenis="kedua" className="min-h-11! w-auto! px-4! text-sm!" onClick={() => setDialog(akaun.totp_enabled ? "mati" : "hidup")}>{akaun.totp_enabled ? T("Matikan") : T("Hidupkan")}</Butang>
          </div>
        </Bahagian>
        <div className="flex flex-col">
          <button type="button" className={pautan + " font-semibold"} onClick={logKeluar}>{T("Log keluar")}</button>
          <button type="button" className={pautan + " font-semibold text-bahaya"} onClick={() => setDialog("padam")}>{T("Padam akaun dan semua data")}</button>
        </div>
      </main>
      <BarBawah aktif="" />
      {dialog === "sokongan" && <LihatSokongan tutup={() => setDialog("")} siap={(id) => { setIdSokongan(id); setDialog(""); }} />}
      {dialog === "hidup" && <Hidupkan2FA tutup={() => setDialog("")} aktif={() => setAkaun((a) => ({ ...a, totp_enabled: true }))} />}
      {dialog === "mati" && <Matikan2FA tutup={() => setDialog("")} siap={() => { setAkaun((a) => ({ ...a, totp_enabled: false })); setDialog(""); }} />}
      {dialog === "padam" && <PadamAkaun dua={akaun.totp_enabled} tutup={() => setDialog("")} siap={akaunDipadam} />}
    </Rangka>
  );
}

function Belajar({ hidup, tukar }) {
  const [sibuk, setSibuk] = useState(false);
  const [ralat, setRalat] = useState("");
  const suis = async () => {
    setSibuk(true);
    setRalat("");
    try { tukar((await api("POST", "/account/learning", { on: !hidup })).learning); } catch (e) { setRalat(e.message); }
    setSibuk(false);
  };
  return (
    <>
      <label className="flex min-h-13 items-center justify-between gap-3 py-1">
        <span className="flex flex-col"><span className="text-[0.9375rem]">{T("Bantu RoumLab belajar")}</span><span className="text-xs text-tinta2">{T("Harga, kos, sewa dan cara menjual yang anda sebut dikumpul tanpa nama atau akaun anda. Pilihan, dan boleh dimatikan bila-bila masa.")}</span></span>
        <input type="checkbox" checked={hidup} disabled={sibuk} onChange={suis} className="size-6 shrink-0 accent-magenta" />
      </label>
      <Ralat>{ralat}</Ralat>
    </>
  );
}

function LihatSokongan({ tutup, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => siap((await api("POST", "/account/support", { password: b.kata })).support_id));
  return (
    <Dialog tajuk={T("Tunjuk ID sokongan")} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <p className="text-[0.9375rem] leading-[1.375rem]">{T("Masukkan kata laluan anda dahulu.")}</p>
        <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required data-fokus />
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Teruskan")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}

function Hidupkan2FA({ tutup, aktif }) {
  const [rahsia, setRahsia] = useState(null);
  const [kod, setKod] = useState(null);
  const mula = useBorang(async (b) => setRahsia(await api("POST", "/2fa/setup", { password: b.kata })));
  const sahkan = useBorang(async (b) => {
    const r = await api("POST", "/2fa/enable", { code: b.kod });
    setKod(r.recovery_codes);
    aktif();
  });
  if (kod) return (
    <Dialog key="kod" kunci tajuk={T("Simpan kod pemulihan")} tutup={tutup}>
      <p className="text-[0.9375rem] leading-[1.375rem]">{T("2FA sudah aktif. Kod ini dipaparkan sekali sahaja. Simpan di tempat selamat untuk masuk jika telefon hilang.")}</p>
      <ul className="grid grid-cols-2 gap-2 rounded-2xl bg-lilac p-4 text-sm tabular-nums">{kod.map((k) => <li key={k}>{k}</li>)}</ul>
      <ButangSalin teks={kod.join("\n")} label={T("Salin semua kod")} className="text-sm text-ungu" />
      <Butang onClick={tutup}>{T("Saya sudah simpan")}</Butang>
    </Dialog>
  );
  if (rahsia) return (
    <Dialog key="rahsia" kunci={sahkan.sibuk} tajuk={T("Tambah ke aplikasi pengesah")} tutup={tutup}>
      <form onSubmit={sahkan.onSubmit} className="flex flex-col gap-4">
        <a href={rahsia.uri} className="flex min-h-13 items-center justify-center rounded-full border-[1.5px] border-ungu px-5 text-base font-semibold text-ungu">{T("Buka aplikasi pengesah")}</a>
        <div className="flex flex-col gap-1">
          <p className="text-sm">{T("Atau masukkan kunci ini sendiri:")}</p>
          <p className="rounded-2xl bg-lilac p-4 text-sm tracking-wide break-all">{rahsia.secret}</p>
          <ButangSalin teks={rahsia.secret} label={T("Salin kunci")} className="text-sm text-ungu" />
        </div>
        <Medan label={T("Kod 6 digit")} name="kod" inputMode="numeric" autoComplete="one-time-code" maxLength={7} required />
        <Ralat>{sahkan.ralat}</Ralat>
        <Butang type="submit" sibuk={sahkan.sibuk}>{T("Hidupkan 2FA")}</Butang>
      </form>
    </Dialog>
  );
  return (
    <Dialog tajuk={T("Hidupkan 2FA")} tutup={tutup}>
      <form onSubmit={mula.onSubmit} className="flex flex-col gap-4">
        <p className="text-[0.9375rem] leading-[1.375rem]">{T("Masukkan kata laluan anda dahulu.")}</p>
        <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required data-fokus />
        <Ralat>{mula.ralat}</Ralat>
        <Butang type="submit" sibuk={mula.sibuk}>{T("Teruskan")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}

function Matikan2FA({ tutup, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    await api("POST", "/2fa/disable", { password: b.kata, code: b.kod });
    siap();
  });
  return (
    <Dialog tajuk={T("Matikan 2FA?")} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required data-fokus />
        <Medan label={T("Kod pengesah 2FA")} name="kod" autoComplete="one-time-code" placeholder={T("6 digit atau kod pemulihan")} required />
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Matikan 2FA")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}

function PadamAkaun({ dua, tutup, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    await api("DELETE", "/account", { password: b.kata, code: b.kod || "" });
    siap();
  });
  return (
    <Dialog tajuk={T("Padam akaun dan semua data?")} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <p className="text-[0.9375rem] leading-[1.375rem]">{T("Akaun, ruangan dan semua mesej anda dipadam. Tindakan ini tidak boleh dibatalkan.")}</p>
        <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required />
        {dua && <Medan label={T("Kod pengesah 2FA")} name="kod" autoComplete="one-time-code" placeholder={T("6 digit atau kod pemulihan")} required />}
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Padam akaun saya")}</Butang>
        <Butang jenis="teks" onClick={tutup} data-fokus>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}
