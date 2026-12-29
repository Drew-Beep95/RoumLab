import { T, bahasa, tukarBahasa } from "./bahasa.js";
import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { sediakan } from "./gambar.js";
import { kesan, sebut, sorok } from "./sensitif.js";
import { Ikon, Logo } from "./ikon.jsx";
import { Pautan, kembali } from "./laluan.jsx";
import { useBersalji } from "./hiasan.jsx";
import { LangkahKerja, NotaKerja, Sumber, sumberWeb } from "./skrin/langkah.jsx";

const PENAFIAN = "Maklumat penyelidikan sahaja, bukan nasihat kewangan, pelaburan, undang-undang atau cukai.";
export const penafian = () => T(PENAFIAN);

// Rangka setiap skrin: satu lajur, paling lebar 480 px, setinggi telefon.
export function Rangka({ children, className = "" }) {
  return (
    <div className={`relative mx-auto flex min-h-dvh w-full max-w-[480px] flex-col overflow-x-clip bg-latar font-sans text-tinta pt-[env(safe-area-inset-top)] ${className}`}>
      {children}
    </div>
  );
}

const BENTUK = "flex w-full min-h-13 items-center justify-center gap-2 rounded-full px-5 text-center text-base font-semibold transition-opacity active:opacity-80 disabled:opacity-60";
const JENIS = {
  utama: "bg-magenta text-atas",
  kedua: "border-[1.5px] border-ungu text-ungu",
  teks: "min-h-11! text-sm! text-ungu",
};

export function Butang({ jenis = "utama", ke, sibuk = false, className = "", children, ...lain }) {
  const kelas = `${BENTUK} ${JENIS[jenis]} ${className}`;
  if (ke) return <Pautan ke={ke} className={kelas} {...lain}>{children}</Pautan>;
  return (
    <button type="button" className={kelas} disabled={sibuk} aria-busy={sibuk || undefined} {...lain}>
      {sibuk ? T("Sebentar") : children}
    </button>
  );
}

export function ButangIkon({ nama, label, saiz = 24, ikonClass = "", className = "", ...lain }) {
  return (
    <button type="button" aria-label={label} className={`flex size-11 shrink-0 items-center justify-center rounded-full ${className}`} {...lain}>
      <Ikon nama={nama} saiz={saiz} className={ikonClass} />
    </button>
  );
}

// Topi Santa pada logo dan huruf pertama sapaan sepanjang musim salji (Faz 2026-12-28); ikut suis "Hiasan musim".
export const TopiSalji = ({ className = "-top-2.5 -right-2 h-4.5 w-5.5 rotate-12" }) => (
  <svg aria-hidden="true" data-topi="" viewBox="0 0 24 20" className={"pointer-events-none absolute " + className}>
    <path d="M4 15C5 8 9 3 14 3c4 0 6 3 7 8l-3-2c-.5 3 0 4 0 6z" fill="#d6455d" />
    <circle cx="21" cy="11.5" r="2.6" fill="#fff" stroke="#c9b8ea" strokeWidth=".8" />
    <rect x="2" y="13.5" width="18" height="5" rx="2.5" fill="#fff" stroke="#c9b8ea" strokeWidth=".8" />
  </svg>
);
export function Jenama() {
  const bersalji = useBersalji();
  return (
    <div className="flex items-center gap-2">
      <span className="relative flex">
        <Logo />
        {bersalji && <TopiSalji />}
      </span>
      <span className="font-nama text-xl leading-6 font-bold">RoumLab</span>
    </div>
  );
}

// Kepala tiga tab utama (Faz 2026-12-27): menu kecil di kiri, sebaris dengan jenama. `children` ialah butang tambahan di kanan.
export function KepalaUtama({ bukaMenu, children }) {
  return (
    <header className="flex h-14 shrink-0 items-center px-3 pt-2">
      <ButangMenu onClick={bukaMenu} />
      <Jenama />
      <span className="flex-1" />
      {children}
    </header>
  );
}
export const ButangMenu = (p) => <ButangIkon nama="menu" saiz={20} label={T("Buka menu")} {...p} />;

export function KepalaBorang({ lalai = "/", jenama = true }) {
  return (
    <header className="flex h-14 shrink-0 items-center justify-between">
      <ButangIkon nama="kembali" label={T("Kembali")} className="-ml-3" onClick={() => kembali(lalai)} />
      {jenama && <Jenama />}
    </header>
  );
}

// Tajuk skrin menerima fokus bila skrin berubah supaya pembaca skrin menyebut skrin baharu.
export function Tajuk({ children, className = "" }) {
  const ref = useRef(null);
  useEffect(() => { ref.current?.focus({ preventScroll: true }); }, []);
  return <h1 ref={ref} tabIndex={-1} className={`font-tajuk text-[1.75rem] leading-[2.125rem] font-bold ${className}`}>{children}</h1>;
}

// Amaran apabila kotak taip mengandungi data peribadi. `data-sekat` mematikan butang simpan borang itu (styles.css) dan `useBorang` menolak hantaran.
function Sekat({ jenis, sorok, ayat }) {
  return (
    <div role="alert" className="empty:hidden">
      {jenis.length > 0 && (
        <div data-sekat="" className="flex animate-muncul items-center justify-between gap-3 rounded-2xl border border-bahaya bg-jambu/40 py-1 pr-1 pl-4 text-sm font-normal">
          <span className="py-2">{ayat(sebut(jenis))}</span>
          <button type="button" onClick={sorok} className="min-h-11 shrink-0 rounded-full px-4 font-semibold text-ungu">{T("Sorok")}</button>
        </div>
      )}
    </div>
  );
}
const ayatSimpan = (n) => T("Ada {0}. Sorok atau buang dahulu, kemudian boleh simpan.", n);

// Untuk kotak dalam borang, yang nilainya dipegang oleh pelayar.
function useSekat(mula, hidup = true) {
  const ref = useRef(null);
  const [jenis, setJenis] = useState(() => (hidup ? kesan(String(mula || "")) : []));
  const semak = () => hidup && setJenis(kesan(ref.current.value));
  return { ref, onInput: semak, amaran: <Sekat jenis={jenis} ayat={ayatSimpan} sorok={() => { ref.current.value = sorok(ref.current.value); semak(); ref.current.focus(); }} /> };
}

export function KotakTeks({ label, ...lain }) {
  const { ref, onInput, amaran } = useSekat(lain.defaultValue);
  return (
    <div className="flex flex-col gap-2">
      <label className="flex flex-col gap-1 text-sm font-semibold">{label}
        <textarea ref={ref} onInput={onInput} className="w-full resize-none rounded-2xl border border-nude kaca px-4 py-3 text-base font-normal" {...lain} />
      </label>
      {amaran}
    </div>
  );
}

// `semak`: teks bebas yang tidak boleh mengandungi data peribadi.
export function Medan({ label, bantuan, jenis = "text", semak = false, ...lain }) {
  const id = useId();
  const sekat = useSekat(lain.defaultValue, semak);
  const [lihat, setLihat] = useState(false);
  const rahsia = jenis === "password";
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-sm font-semibold">{label}</label>
      <div className="relative">
        <input ref={sekat.ref} onInput={sekat.onInput} id={id} type={rahsia && lihat ? "text" : jenis} aria-describedby={bantuan ? id + "b" : undefined}
          className={`h-13 w-full rounded-2xl border border-nude kaca px-4 text-base placeholder:text-tinta2/80 ${rahsia ? "pr-13" : ""}`} {...lain} />
        {rahsia && (
          <button type="button" aria-label={T("Tunjuk kata laluan")} aria-pressed={lihat} onClick={() => setLihat(!lihat)}
            className={`absolute top-1 right-1 flex size-11 items-center justify-center rounded-full ${lihat ? "text-bahaya" : "text-tinta2"}`}>
            <Ikon nama="mata" saiz={20} />
          </button>
        )}
      </div>
      {bantuan && <p id={id + "b"} className="text-xs text-tinta2">{bantuan}</p>}
      {semak && sekat.amaran}
    </div>
  );
}

export function Pilih({ label, pilihan, kosong, ...lain }) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-sm font-semibold">{label}</label>
      <select id={id} className="h-13 w-full rounded-2xl border border-nude kaca px-4 text-base disabled:opacity-60" {...lain}>
        <option value="">{kosong}</option>
        {pilihan.map(([nilai, nama]) => <option key={nilai} value={nilai}>{nama}</option>)}
      </select>
    </div>
  );
}

export function Kotak({ children, ...lain }) {
  return (
    <label className="flex min-h-11 items-start gap-3 py-1 text-sm">
      <input type="checkbox" className="size-6 shrink-0 accent-magenta" {...lain} />
      <span>{children}</span>
    </label>
  );
}

export function Ralat({ children }) {
  return (
    <div role="alert" className="empty:hidden">
      {children && <p className="rounded-2xl border border-bahaya bg-jambu/40 px-4 py-3 text-sm">{children}</p>}
    </div>
  );
}

export function Makluman({ children }) {
  return (
    <div role="status" className="empty:hidden">
      {children && <p className="rounded-2xl bg-lilac px-4 py-3 text-sm">{children}</p>}
    </div>
  );
}

// Tetingkap di atas skrin. <dialog> pelayar menguruskan fokus dan kekunci Esc.
// `kunci` menghalang Esc dan tekan luar, untuk isi yang dipaparkan sekali sahaja. Elemen dengan data-fokus mendapat fokus pertama.
// `bawah`: panel yang naik dari bawah skrin, dengan butang tutup.
export function Dialog({ tajuk, tutup, kunci = false, bawah = false, children }) {
  const ref = useRef(null);
  const id = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d.open) d.showModal();
    d.querySelector("[data-fokus]")?.focus(); // panel bawah: tajuknya, supaya butang tutup tidak bergelang tebal selepas disentuh
  }, []);
  return (
    <dialog ref={ref} aria-labelledby={id} onCancel={(e) => kunci && e.preventDefault()}
      onClose={() => (kunci ? ref.current.showModal() : tutup())} onClick={(e) => !kunci && e.target === ref.current && ref.current.close()}
      className={"bg-latar p-0 font-sans text-tinta " + (bawah ? "mx-auto mt-auto mb-0 max-h-[80dvh] w-full max-w-[480px] animate-naik rounded-t-3xl" : "m-auto w-[calc(100%-40px)] max-w-[400px] animate-muncul rounded-3xl")}>
      <div className={"flex flex-col gap-4 p-5" + (bawah ? " pt-0! pb-[max(20px,env(safe-area-inset-bottom))]" : "")}>
        <div className={"flex items-center justify-between gap-3 " + (bawah ? "sticky top-0 z-10 -mb-2 bg-latar pt-5 pb-2" : "")}>
          <h2 id={id} {...(bawah ? { tabIndex: -1, "data-fokus": "" } : {})} className="font-tajuk text-xl font-bold outline-none">{tajuk}</h2>
          {bawah && <ButangIkon nama="tutup" saiz={18} label={T("Tutup")} className="-my-2 -mr-2.5" onClick={() => ref.current.close()} />}
        </div>
        {children}
      </div>
    </dialog>
  );
}

export function ButangSalin({ teks, label, className = "" }) {
  const [siap, setSiap] = useState(false);
  const salin = async () => {
    try {
      await navigator.clipboard.writeText(teks);
      setSiap(true);
      setTimeout(() => setSiap(false), 2000);
    } catch { /* pelayar menolak akses papan klip: butang kekal seperti biasa */ }
  };
  return (
    <button type="button" onClick={salin} className={`flex min-h-11 w-fit items-center gap-2 font-semibold ${className}`}>
      <Ikon nama={siap ? "tanda" : "salin"} saiz={20} /><span aria-live="polite">{siap ? T("Disalin") : label}</span>
    </button>
  );
}

export function useBorang(hantar) {
  const [ralat, setRalat] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const onSubmit = async (e) => {
    e.preventDefault();
    if (sibuk || e.currentTarget.querySelector("[data-sekat]")) return;
    setRalat("");
    setSibuk(true);
    try {
      await hantar(Object.fromEntries(new FormData(e.currentTarget)));
    } catch (x) {
      setRalat(x.message);
    } finally {
      setSibuk(false);
    }
  };
  return { ralat, setRalat, sibuk, onSubmit };
}

const TAB = [["/", "sembang", "Sembang"], ["/projek", "projek", "Projek"], ["/dokumen", "dokumen", "Dokumen"]];
let tabLalu = -1; // tab skrin sebelum ini, supaya pil meluncur dari situ
// `pudar` dimatikan bila bekas di luar (kotak taip) sudah memudarkan kandungan.
export function BarBawah({ aktif, pudar = true }) {
  const kini = TAB.findIndex(([, ikon]) => ikon === aktif);
  const [dari] = useState(() => (tabLalu < 0 || kini < 0 ? 0 : tabLalu - kini));
  useEffect(() => { tabLalu = kini; }, [kini]);
  return (
    <nav aria-label={T("Bar bawah")} className={"relative shrink-0 px-4 pt-1 pb-[max(8px,env(safe-area-inset-bottom))] print:hidden " + (pudar ? "z-10 bg-latar pudar" : "")}>
      <div className="relative grid grid-cols-3">
        {kini >= 0 && <span aria-hidden="true" className="absolute inset-y-0 w-1/3 animate-luncur rounded-full bg-lilac" style={{ left: `${(kini * 100) / 3}%`, "--dari": dari }} />}
        {TAB.map(([ke, ikon, nama]) => {
          const hidup = aktif === ikon;
          return (
            <Pautan key={ke} ke={ke} aria-current={hidup ? "page" : undefined}
              className={`relative flex min-h-13 flex-col items-center justify-center gap-0.5 rounded-full text-xs ${hidup ? "font-semibold text-tinta" : "font-medium text-tinta2"}`}>
              <Ikon nama={ikon} saiz={22} />
              {T(nama)}
            </Pautan>
          );
        })}
      </div>
    </nav>
  );
}

// `pilihan` ialah baris kecil di bawah teks (pilihan model); tanpa ia kotak kekal satu baris.
// `gambar` dan `setGambar` (pilihan): satu gambar dilampirkan bersama soalan (Faz 2026-12-27).
export function KotakTaip({ nilai, setNilai, hantar, sibuk, petunjuk, pilihan = null, gambar = null, setGambar = null, ubah = null }) {
  const ref = useRef(null);
  useEffect(() => { if (ubah) { ref.current.focus(); ref.current.setSelectionRange(9999, 9999); } }, [ubah?.id]);
  const fail = useRef(null);
  const [ralat, setRalat] = useState("");
  const [sedia, setSedia] = useState(false);
  const pilih = async (e) => {
    const f = e.target.files[0];
    e.target.value = ""; // supaya gambar yang sama boleh dipilih semula
    if (!f) return;
    setRalat("");
    setSedia(true);
    try {
      setGambar(await sediakan(f));
    } catch (x) {
      setRalat(x.message);
    }
    setSedia(false);
  };
  useEffect(() => { // tinggi ikut isi, paling banyak lima baris, dan membesar perlahan dari tinggi sebelumnya
    const t = ref.current;
    const dahulu = t.style.height;
    t.style.height = "auto";
    const baharu = Math.min(t.scrollHeight, 128) + "px";
    t.style.height = dahulu;
    void t.offsetHeight;
    t.style.height = baharu;
  }, [nilai]);
  const sensitif = kesan(nilai);
  const boleh = !sibuk && !sedia && !sensitif.length && Boolean(nilai.trim() || gambar);
  const cuba = () => { if (boleh) hantar(nilai.trim() || T("Apa pendapat awak tentang gambar ini?"), false, gambar); };
  return (
    <form className="relative shrink-0 px-4 py-2" onSubmit={(e) => { e.preventDefault(); cuba(); }}>
      {ubah && (
        <div className="flex animate-muncul items-center justify-between gap-3 pb-1 text-sm">
          <span className="flex min-w-0 flex-col"><span className="flex items-center gap-2 font-semibold"><Ikon nama="pensel" saiz={16} />{T("Mengubah mesej terakhir")}</span>
            <span className="text-xs text-tinta2">{ubah.tiadaGambar ? T("Gambar asal tiada pada peranti ini. Lampirkan semula jika perlu.") : T("Jawapan baharu akan menggantikan jawapan lama.")}</span></span>
          <button type="button" onClick={ubah.batal} className="min-h-11 shrink-0 px-2 font-semibold text-ungu">{T("Batal")}</button>
        </div>
      )}
      {gambar && (
        <div className="flex animate-muncul items-start gap-3 pb-2">
          <span className="relative shrink-0">
            <img src={gambar.url} alt={T("Gambar yang akan dihantar")} className="size-16 rounded-2xl border border-nude object-cover" />
            <button type="button" aria-label={T("Buang gambar")} onClick={() => setGambar(null)} className="absolute -top-3 -right-5 flex size-11 items-center justify-center">
              <span className="flex size-6 items-center justify-center rounded-full border border-nude bg-latar text-ungu"><Ikon nama="tutup" saiz={14} /></span>
            </button>
          </span>
          <p className="min-w-0 flex-1 pl-2 text-xs leading-[1.125rem] text-tinta2">{T("Gambar dihantar kepada Claude (Anthropic) untuk dibaca. Salinannya kekal dalam telefon ini sahaja. Jangan hantar IC, muka orang atau nombor akaun.")}</p>
        </div>
      )}
      {sedia && <p role="status" className="pb-2 text-xs text-tinta2">{T("Menyediakan gambar")}</p>}
      {ralat && <div className="pb-2"><Ralat>{ralat}</Ralat></div>}
      <div className={sensitif.length ? "pb-2" : ""}><Sekat jenis={sensitif} ayat={(n) => T("Ada {0}. Sorok atau buang dahulu, kemudian boleh hantar.", n)} sorok={() => { setNilai(sorok(nilai)); ref.current.focus(); }} /></div>
      <div data-kotak="" className={"flex min-h-14 items-end gap-x-2 rounded-[28px] border border-nude kotak p-1.5 shadow-[0_6px_24px_rgb(42_18_69/0.16)] transition-colors duration-200 focus-within:border-ungu " + (pilihan ? "flex-wrap justify-between" : setGambar ? "" : "pl-5")}>
        <div className={setGambar ? "flex w-full items-end" : "contents"}>
        {setGambar && (
          <>
            <input ref={fail} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={pilih} />
            <button type="button" aria-label={T("Lampir gambar")} disabled={sibuk || sedia} onClick={() => fail.current.click()} className="flex size-11 shrink-0 items-center justify-center rounded-full bg-lilac text-ungu active:opacity-80 disabled:opacity-60">
              <Ikon nama="tambah" saiz={22} />
            </button>
          </>
        )}
        <textarea ref={ref} rows={1} maxLength={2000} value={nilai} aria-label={T("Tanya RoumLab")} placeholder={petunjuk} enterKeyHint="send"
          onChange={(e) => setNilai(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); cuba(); } }}
          className={"min-w-0 resize-none bg-transparent py-2 transition-[height] duration-150 ease-out " + (setGambar ? "flex-1 px-3 " : pilihan ? "w-full px-4 " : "flex-1 ") + " text-base leading-7 outline-none placeholder:text-tinta2/80"} />
        </div>
        {pilihan}
        <button type="submit" aria-label={T("Hantar")} disabled={!boleh} className="flex size-11 shrink-0 items-center justify-center rounded-full hantar text-atas transition duration-200 enabled:shadow-[0_0_16px_rgb(91_42_158/0.35)] active:scale-95 disabled:opacity-60">
          <Ikon nama="hantar" saiz={22} tebal={2} />
        </button>
      </div>
    </form>
  );
}

// Skrin biasa dengan butang kembali. `aktif` ialah tab bar bawah dan `kanan` butang di kanan atas.
export function Skrin({ tajuk, balik = "/", aktif = "", kanan = null, children }) {
  return (
    <Rangka className="h-dvh print:h-auto">
      <header className="flex h-14 shrink-0 items-center justify-between px-3 pt-2 print:hidden">
        <ButangIkon nama="kembali" label={T("Kembali")} onClick={() => kembali(balik)} />
        {kanan}
      </header>
      <main className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 pt-2 pb-9 print:overflow-visible">
        <Tajuk className="[overflow-wrap:anywhere]">{tajuk}</Tajuk>
        {children}
      </main>
      <BarBawah aktif={aktif} />
    </Rangka>
  );
}

export function useMuat(laluan) {
  const [data, setData] = useState(null);
  const [ralat, setRalat] = useState("");
  const muat = useCallback(async () => {
    setRalat("");
    try {
      setData(await api("GET", laluan));
    } catch (x) {
      setRalat(x.message);
    }
  }, [laluan]);
  useEffect(() => { muat(); }, [muat]);
  const status = ralat ? <div className="flex flex-col gap-3"><Ralat>{ralat}</Ralat><Butang jenis="kedua" onClick={muat}>{T("Cuba lagi")}</Butang></div>
    : !data ? <p role="status" className="text-sm text-tinta2">{T("Memuatkan")}</p> : null;
  return { data, setData, muat, status };
}

export function Sahkan({ tajuk, ayat, butang, tutup, buat }) {
  const { ralat, sibuk, onSubmit } = useBorang(buat);
  return (
    <Dialog tajuk={tajuk} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <p className="text-[0.9375rem] leading-[1.375rem]">{ayat}</p>
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{butang}</Butang>
        <Butang jenis="teks" onClick={tutup} data-fokus>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}

export const KAD = "flex min-h-16 items-center gap-3 rounded-2xl border border-nude px-4 py-3 active:bg-lilac";
const LOKAL = () => (bahasa() === "en" ? "en-MY" : "ms-MY");
export const tarikh = (iso) => new Date(/(Z|[+-]\d\d:\d\d)$/.test(iso) ? iso : iso + "Z").toLocaleDateString(LOKAL(), { timeZone: "Asia/Kuala_Lumpur", day: "numeric", month: "long", year: "numeric" });
export function tarikhData(ym) {
  const m = /^(\d{4})(?:-(\d{2}))?/.exec(ym || "");
  if (!m) return T("tarikh data tiada");
  return T("Data setakat {0}", m[2] ? new Date(Number(m[1]), Number(m[2]) - 1, 1).toLocaleDateString(LOKAL(), { month: "long", year: "numeric" }) : m[1]);
}

// RM47500 dipaparkan RM47,500. Tahun dan nombor lain tidak disentuh.
export const rapi = (s) => String(s).replace(/\bRM ?(\d{4,})(?!\d|,\d)/g, (asal, n) => "RM" + n.replace(/\B(?=(\d{3})+$)/g, ","))
  .replace(/\bRM ?[\d,]+\.\d(?!\d)(?!\s*(?:juta|bilion|ribu|million|billion|thousand|k\b|m\b))/gi, (asal) => asal + "0"); // RM3.5 kepada RM3.50

export function Angka({ f, nama }) {
  const url = /^https:\/\//.test(f.source_url || "") ? f.source_url : null;
  return (
    <li className="flex flex-col gap-1 rounded-2xl border border-nude p-3">
      {nama && <span className="text-xs">{nama}</span>}
      <span className="text-[0.9375rem] leading-[1.375rem] font-semibold">{rapi(f.value)}</span>
      <span className="text-xs text-tinta2 [overflow-wrap:anywhere]">
        {T("Sumber:")} {url ? <a href={url} target="_blank" rel="noopener noreferrer" className="underline">{f.source}</a> : f.source}. {tarikhData(f.data_year_month)}. {T("Status: {0}.", T(f.status_label))}
      </span>
    </li>
  );
}

// Teks jawapan, angka bersumber dan penafian: sama dalam sembang dan dalam Hasil. Butang salin ada dalam Hasil sahaja (Faz 2026-12-27).
// Gerakan jawapan baharu (Faz 2026-12-27): sebaris demi sebaris dari atas, 65% tenang dan 35% pantas. Dua angka pertama ialah rentaknya, dalam saat.
const TEMPOH_BARIS = 0.45; // sama dengan --animate-baris dalam styles.css
const SELANG_BARIS = 0.12;
const PALING_LAMA = 2; // baris terakhir jawapan panjang siap dalam masa ini

// Pecahkan teks mengikut baris yang benar-benar dipaparkan, supaya susun aturnya tidak berubah semasa atau selepas bergerak.
function pecahBaris(p) {
  const nod = p.firstChild;
  if (nod?.nodeType !== Node.TEXT_NODE) return [];
  const [teks, julat, baris] = [nod.data, document.createRange(), []];
  let [mula, atas] = [0, null];
  const tutup = (i) => { baris.push(teks.slice(mula, i)); mula = i; atas = null; };
  for (let i = 0; i < teks.length; i++) {
    if (teks[i] === "\n") { tutup(i + 1); continue; }
    if (/\s/.test(teks[i])) continue;
    julat.setStart(nod, i);
    julat.setEnd(nod, i + 1);
    const { top, height } = julat.getBoundingClientRect();
    if (atas !== null && height && top - atas > height / 2) tutup(i);
    if (atas === null && height) atas = top;
  }
  if (mula < teks.length) tutup(teks.length);
  return baris;
}

// Teks jawapan. `bilaMula` menerima saat bila baris terakhir hampir siap, supaya sumber dan butang menyusul selepasnya.
export function TeksJawapan({ teks, gerak = false, bilaMula, ...lain }) {
  const ref = useRef(null);
  const [baris, setBaris] = useState(null);
  const [awal] = useState(gerak); // hanya sekali, semasa jawapan sampai
  useLayoutEffect(() => {
    if (!awal || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const b = pecahBaris(ref.current);
    const selang = Math.min(SELANG_BARIS, (PALING_LAMA - TEMPOH_BARIS) / Math.max(1, b.length - 1));
    const habis = selang * Math.max(0, b.length - 1) + TEMPOH_BARIS;
    setBaris({ b, selang });
    bilaMula?.(habis);
    const t = setTimeout(() => setBaris(null), habis * 1000 + 100); // kembali kepada teks biasa: mudah disalin dan dibaca kuat
    return () => clearTimeout(t);
  }, []);
  return (
    <p ref={ref} className="text-[0.9375rem] leading-[1.375rem] whitespace-pre-wrap [overflow-wrap:anywhere]" {...lain}>
      {baris ? baris.b.map((s, i) => <span key={i} className="block animate-baris" style={{ animationDelay: i * baris.selang + "s" }}>{s}</span>) : teks}
    </p>
  );
}

export function Jawapan({ m, salin = false, gerak = false, children }) {
  const [tangguh, setTangguh] = useState(0);
  const [awal] = useState(gerak);
  return (
    <>
      {m.work?.some((b) => ["fikir", "langkah", "tiada", "kawasan", "lama", "catatan"].includes(b.k)) && <LangkahKerja kerja={m.work} />}
      <TeksJawapan teks={rapi(T(m.text))} gerak={awal} bilaMula={setTangguh} />
      <div className={"flex flex-col gap-3 " + (awal ? "animate-baris" : "")} style={awal ? { animationDelay: tangguh + "s" } : undefined}>
      <Sumber angka={m.figures || []} kerja={m.work || []} />
      <NotaKerja kerja={m.work} />
      {salin && <ButangSalin teks={[rapi(m.text), ...sumberWeb(m.work)].join("\n")} label={T("Salin jawapan")} className="-ml-2 w-fit px-2 text-xs text-tinta2" />}
      <p className="text-xs leading-[1.125rem] text-tinta2">{penafian()}</p>
      {children}
      </div>
    </>
  );
}

// Beberapa pilihan dalam satu bar. Setiap pilihan ialah {nilai, teks, dan atribut butang tambahan}.
export function PilihSatu({ label, nilai, pilihan, tukar, className = "" }) {
  return (
    <div role="group" aria-label={label} className={"flex w-fit max-w-full gap-1 rounded-3xl bg-lilac p-1 " + className}>
      {pilihan.map(({ nilai: v, teks, ...lain }) => (
        <button key={v} type="button" aria-pressed={nilai === v} onClick={() => tukar(v)} {...lain}
          className={"min-h-11 min-w-13 rounded-full px-3 text-sm font-semibold " + (nilai === v ? "bg-latar text-tinta" : "text-tinta2")}>{teks}</button>
      ))}
    </div>
  );
}

// Setiap bahasa ditulis dalam bahasanya sendiri supaya sentiasa boleh dibaca.
export const PilihBahasa = ({ className }) => (
  <PilihSatu label="Bahasa / Language" className={className} nilai={bahasa()} tukar={tukarBahasa}
    pilihan={[{ nilai: "en", teks: "EN", lang: "en", "aria-label": "English" }, { nilai: "ms", teks: "BM", lang: "ms", "aria-label": "Bahasa Melayu" }]} />
);

export function simpanFail(nama, teks) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([teks], { type: "text/plain;charset=utf-8" }));
  a.download = nama;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export const namaFail = (tajuk) => (tajuk.replace(/[^\p{L}\p{N} _-]/gu, "").trim() || "RoumLab") + ".txt";

export function cetak(tajuk) {
  const lama = document.title;
  document.title = tajuk; // nama fail PDF yang dicadangkan pelayar
  window.addEventListener("afterprint", () => { document.title = lama; }, { once: true });
  window.print();
}

// Bahagian muat turun daripada pelayan (`app/eksport.py`): label diterjemah; nilai pula hanya bila ia datang daripada senarai kod, bukan ditaip pengguna.
const LABEL_TERJEMAH = ["Status", "Industri", "Saluran jualan", "Jenis entiti", "Julat modal", "Siapa yang membantu", "Pengesahan dua faktor (2FA)", "Persetujuan", "Disemat", "Penilaian anda"];
const MASA = /^\d{4}-\d\d-\d\dT[\d:.]+(Z|\+00:00)?$/; // masa daripada pelayan
export const nilaiButir = ([label, nilai]) => (MASA.test(nilai) ? tarikh(nilai) : LABEL_TERJEMAH.includes(label) ? T(nilai) : label === "Jawapan" ? rapi(String(nilai)) : nilai);

export function failTeks(tajuk, { sections, created_at }) {
  const isi = sections.map(({ title, items }) => "== " + T(title) + " ==\n" + (items.map((i) => (i.length ? T(i[0]) + ": " + nilaiButir(i) : "")).join("\n").trim() || T("Tiada")));
  return ["RoumLab. " + tajuk + ", " + tarikh(created_at), ...isi].join("\n\n") + "\n";
}
