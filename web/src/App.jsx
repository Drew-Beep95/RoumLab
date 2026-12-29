import { T, useBahasa } from "./bahasa.js";
import { useCallback, useEffect, useState } from "react";
import { kosongkanGambar } from "./gambar.js";
import { api, bilaSesiTamat } from "./api.js";
import { Logo } from "./ikon.jsx";
import { Butang, Ralat, Rangka } from "./komponen.jsx";
import { pergi, useLaluan } from "./laluan.jsx";
import { Daftar, LogMasuk, LupaKataLaluan, PintuMasuk, SahkanEmel, SemakEmel, SetSemula } from "./skrin/masuk.jsx";
import { Undang } from "./skrin/had.jsx";
import { BuatLaporan, Laporan, SenaraiLaporan } from "./skrin/laporan.jsx";
import { Bilik, Utama } from "./skrin/sembang.jsx";
import { ButiranSaya, FolderMemori, MemoriAgent, NAMA_FOLDER } from "./skrin/tentang.jsx";
import { CatatanJualan } from "./skrin/jualan.jsx";
import { MuatTurun } from "./skrin/turun.jsx";
import { Hasil, Projek, SenaraiProjek } from "./skrin/projek.jsx";
import { Menu } from "./skrin/menu.jsx";
import { Tetapan } from "./skrin/tetapan.jsx";
import { Keupayaan, MuatTurunData, Penggunaan } from "./skrin/lagi.jsx";

const NAMA = {
  "/daftar": "Daftar", "/log-masuk": "Log masuk", "/semak-emel": "Semak emel", "/sahkan": "Sahkan emel", "/lupa-kata-laluan": "Lupa kata laluan",
  "/set-semula": "Kata laluan baharu", "/tetapan": "Tetapan akaun", "/penggunaan": "Penggunaan", "/keupayaan": "Apa yang agent boleh buat", "/data-saya": "Muat turun data saya", "/butiran": "Titik mula saya", "/jualan": "Catatan jualan", "/memori": "Memori agent", "/projek": "Projek", "/dokumen": "Dokumen", "/terma": "Terma Penggunaan",
  "/privasi": "Dasar Privasi", "/disclaimer": "Disclaimer",
  ...Object.fromEntries(Object.entries(NAMA_FOLDER).map(([f, nama]) => ["/memori/" + f, nama])),
};

export function App() {
  const laluan = useLaluan();
  const bahasa = useBahasa(); // tukar bahasa melukis semula semua skrin
  const [akaun, setAkaun] = useState(undefined); // undefined: belum diketahui, null: belum log masuk
  const [ralat, setRalat] = useState("");
  const [menu, setMenu] = useState(false);

  const muatAkaun = useCallback(async () => {
    setRalat("");
    try {
      setAkaun(await api("GET", "/account", null, { senyap: true }));
    } catch (x) {
      if (x.status === 401) setAkaun(null);
      else setRalat(x.message);
      return x;
    }
  }, []);
  useEffect(() => { muatAkaun(); }, [muatAkaun]);
  useEffect(() => bilaSesiTamat(() => {
    setMenu(false);
    setAkaun(null);
    pergi("/log-masuk", { ganti: true, keadaan: { pesan: T("Sesi anda sudah tamat. Sila log masuk semula."), balik: window.location.pathname } });
  }), []);
  // Tab lain mungkin sudah log masuk sebagai akaun lain: muat semula supaya data dua akaun tidak bercampur.
  const kunciAkaun = akaun?.key;
  useEffect(() => {
    const semak = () => {
      if (document.visibilityState !== "visible" || !kunciAkaun) return;
      api("GET", "/account").then((a) => { if (a.key !== kunciAkaun) window.location.assign("/"); }, () => {});
    };
    document.addEventListener("visibilitychange", semak);
    return () => document.removeEventListener("visibilitychange", semak);
  }, [kunciAkaun]);
  useEffect(() => { document.title = NAMA[laluan] ? T(NAMA[laluan]) + " | RoumLab" : "RoumLab"; }, [laluan, bahasa]);

  const keluar = (pesan) => { kosongkanGambar(); setAkaun(null); pergi(pesan ? "/log-masuk" : "/", { ganti: true, keadaan: pesan ? { pesan } : null }); };
  const logKeluar = async () => {
    try {
      await api("POST", "/logout", {}, { senyap: true });
    } catch (x) {
      if (x.status !== 401) { window.alert(T("Belum berjaya log keluar.") + " " + x.message); return; }
    }
    keluar();
  };

  // Skrin yang sama rupa sama ada sudah log masuk atau belum.
  if (["/terma", "/privasi", "/disclaimer"].includes(laluan)) return <Undang key={laluan} laluan={laluan} />;
  if (laluan === "/sahkan") return <SahkanEmel />;
  if (laluan === "/set-semula") return <SetSemula sesiTamat={() => setAkaun(null)} />;

  if (akaun === undefined) return (
    <Rangka className="items-center justify-center gap-6 px-5">
      <Logo saiz={64} />
      {ralat ? <div className="flex w-full flex-col gap-4"><Ralat>{ralat}</Ralat><Butang onClick={muatAkaun}>{T("Cuba lagi")}</Butang></div> : <p role="status" className="sr-only">{T("Memuatkan RoumLab")}</p>}
    </Rangka>
  );

  if (!akaun) {
    if (laluan === "/daftar") return <Daftar />;
    if (laluan === "/semak-emel") return <SemakEmel />;
    if (laluan === "/lupa-kata-laluan") return <LupaKataLaluan />;
    if (laluan === "/log-masuk" || laluan !== "/") return <LogMasuk selesai={async (balik) => {
      const gagal = await muatAkaun();
      if (gagal) throw gagal.status === 401 ? new Error(T("Pelayar tidak menyimpan sesi. Benarkan kuki, kemudian cuba lagi.")) : gagal;
      pergi(balik, { ganti: true });
    }} />;
    return <PintuMasuk />;
  }

  const bukaMenu = () => setMenu(true);
  const bilik = /^\/ruangan\/([0-9a-f]{32})$/.exec(laluan);
  const folder = Object.keys(NAMA_FOLDER).find((f) => laluan === "/memori/" + f);
  const butir = /^\/(projek|hasil|laporan)\/([0-9a-f]{32})(\/laporan)?$/.exec(laluan);
  const Butir = butir && (butir[3] ? (butir[1] === "projek" ? BuatLaporan : null) : { projek: Projek, hasil: Hasil, laporan: Laporan }[butir[1]]);
  const turun = /^\/(ruangan|projek)\/([0-9a-f]{32})\/muat-turun$/.exec(laluan);
  let skrin;
  if (bilik) skrin = <Bilik key={bilik[1]} id={bilik[1]} bukaMenu={bukaMenu} akaun={akaun} setAkaun={setAkaun} />;
  else if (laluan === "/tetapan") skrin = <Tetapan akaun={akaun} setAkaun={setAkaun} logKeluar={logKeluar} akaunDipadam={() => keluar(T("Akaun dan semua data anda sudah dipadam."))} />;
  else if (laluan === "/penggunaan") skrin = <Penggunaan />;
  else if (laluan === "/keupayaan") skrin = <Keupayaan />;
  else if (laluan === "/data-saya") skrin = <MuatTurunData />;
  else if (laluan === "/butiran") skrin = <ButiranSaya />;
  else if (laluan === "/jualan") skrin = <CatatanJualan />;
  else if (turun) skrin = <MuatTurun key={laluan} jenis={turun[1]} id={turun[2]} />;
  else if (laluan === "/memori") skrin = <MemoriAgent setAkaun={setAkaun} />;
  else if (folder) skrin = <FolderMemori key={folder} id={folder} />;
  else if (laluan === "/projek") skrin = <SenaraiProjek bukaMenu={bukaMenu} />;
  else if (Butir) skrin = <Butir key={laluan} id={butir[2]} />;
  else if (laluan === "/dokumen") skrin = <SenaraiLaporan bukaMenu={bukaMenu} />;
  else skrin = <Utama bukaMenu={bukaMenu} akaun={akaun} setAkaun={setAkaun} />;
  return (
    <>
      {skrin}
      {menu && <Menu akaun={akaun} tutup={() => setMenu(false)} logKeluar={logKeluar} />}
    </>
  );
}
