// Skrin 6 dan 7: Sembang utama dan Bilik sembang.
import { T, bahasa } from "../bahasa.js";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { adaSuara, baca, berhenti } from "../dengar.js";
import { buangGambar, buangMenunggu, gambarRuangan, simpanGambar, TANDA } from "../gambar.js";
import { Hiasan, useBersalji } from "../hiasan.jsx";
import { Ikon } from "../ikon.jsx";
import { ambilKeadaan, pergi } from "../laluan.jsx";
import { BarBawah, Butang, ButangIkon, ButangMenu, Dialog, Jawapan, KepalaUtama, KotakTaip, Makluman, Medan, penafian, Ralat, rapi, Rangka, Tajuk, TopiSalji, TeksJawapan, useBorang } from "../komponen.jsx";
import { ayat } from "../musim.js";
import { KuotaHabis, Sibuk } from "./had.jsx";
import { PilihCara, PilihModel } from "./model.jsx";
import { PilihProjek } from "./projek.jsx";

const TAJUK_MAKS = 60;

export function tajukDaripada(soalan) {
  const s = soalan.replace(/\s+/g, " ").trim();
  if (s.length <= TAJUK_MAKS) return s;
  const potong = s.slice(0, TAJUK_MAKS);
  return potong.slice(0, Math.max(potong.lastIndexOf(" "), 20)).trim();
}

export function Utama({ bukaMenu, akaun, setAkaun }) {
  const [teks, setTeks] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const [ralat, setRalat] = useState("");
  const [habis, setHabis] = useState(false);
  const [cara, setCara] = useState("auto");
  const [gambar, setGambar] = useState(null);
  const [projek, setProjek] = useState(() => ambilKeadaan()?.projek || null); // sembang baharu yang dimulakan dari dalam projek
  const mula = async (soalan) => {
    if (sibuk) return;
    setSibuk(true);
    setRalat("");
    try {
      const [r] = await Promise.all([api("POST", "/rooms", { title: tajukDaripada(soalan), reuse_empty: true, ...(projek ? { project_id: projek.id } : {}) }),
        new Promise((siap) => setTimeout(siap, bersalji ? 600 : 0))]); // beri salji masa untuk pudar
      pergi("/ruangan/" + r.room_id, { keadaan: { soalan, cara, gambar } });
    } catch (x) {
      setTeks(soalan);
      if (x.status === 429) setHabis(true);
      else setRalat(x.message);
      setSibuk(false);
    }
  };
  const bersalji = useBersalji();
  if (habis) return <KuotaHabis undur={() => setHabis(false)} />;
  return (
    <Rangka className="cahaya h-dvh">
      {/* salji kekal semasa menaip dan pudar selepas hantar (Faz 2026-12-28); hiasan lain berhenti semasa menaip */}
      <Hiasan berhenti={bersalji ? sibuk : Boolean(teks.trim())} />
      <KepalaUtama bukaMenu={bukaMenu} />
      <main className="relative flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto px-5 pt-3 pb-8">
        {/* sapaan sahaja (Faz 2026-12-26): pengguna mula dengan soalan sendiri */}
        <div data-sapaan="" className="flex flex-1 flex-col justify-center gap-3">
          <Tajuk><span className="relative">{bersalji && <TopiSalji className="-top-3.5 -left-2.5 z-30 h-5 w-6 -scale-x-100 rotate-[-18deg]" />}{T("Hai {0}!", akaun.display_name)}</span></Tajuk>
          <p className="text-[0.9375rem] leading-[1.375rem] text-tinta2">{ayat(akaun.fresh)}</p>
        </div>
        {projek && (
          <div className="flex items-center gap-2 rounded-2xl bg-lilac pl-4 text-sm">
            <Ikon nama="projek" saiz={18} className="text-ungu" /><span className="min-w-0 flex-1 truncate">{T("Dalam projek {0}", projek.name)}</span>
            <ButangIkon nama="tutup" saiz={16} label={T("Mula tanpa projek")} onClick={() => setProjek(null)} />
          </div>
        )}
        <p className="text-xs leading-[1.125rem] text-tinta2">{T("Jangan isi data peribadi.")}<br />{penafian()}</p>
        {bahasa() === "en" && !akaun.power && <p className="rounded-2xl bg-lilac px-4 py-3 text-sm">{T("Agent menjawab dalam Bahasa Melayu buat masa ini.")}</p>}
        <Ralat>{ralat}</Ralat>
      </main>
      <div data-bersalji={bersalji || undefined} className={"relative shrink-0 " + (bersalji ? "" : "bg-latar pudar")}>
      <KotakTaip nilai={teks} setNilai={setTeks} hantar={mula} sibuk={sibuk} petunjuk={T("Tanya tentang pasaran")} gambar={gambar} setGambar={akaun.power ? setGambar : null} pilihan={akaun.power ? <span className="flex min-w-0 items-center"><PilihCara cara={cara} setCara={setCara} /><PilihModel akaun={akaun} setAkaun={setAkaun} /></span> : null} />
      <BarBawah aktif="sembang" pudar={false} />
      </div>
    </Rangka>
  );
}

function Mesej({ m, gambar, bilaMuat, ubah, terakhir, gerak }) {
  if (m.role === "user") return <SoalanSaya teks={m.text} gambar={gambar} bilaMuat={bilaMuat} ubah={ubah} />;
  return <article className="flex flex-col gap-3"><Jawapan m={m} gerak={gerak}>{terakhir && <Alat m={m} />}</Jawapan></article>;
}

// Dengar, suka dan tidak suka: di bawah jawapan terakhir sahaja (Faz 2026-12-27).
function Alat({ m }) {
  const [nilai, setNilai] = useState(m.helpful ?? null);
  const [bunyi, setBunyi] = useState(false);
  const [nota, setNota] = useState("");
  useEffect(() => berhenti, []); // suara berhenti bila jawapan baharu datang atau skrin ditutup
  const hantar = async (v) => {
    const dahulu = nilai;
    const baharu = v === nilai ? null : v; // tekan sekali lagi untuk membuang penilaian
    setNilai(baharu);
    setNota("");
    try {
      await api("POST", "/feedback", { message_id: m.id, helpful: baharu });
    } catch (x) {
      setNilai(dahulu);
      setNota(x.message);
    }
  };
  const dengar = async () => {
    setNota("");
    if (bunyi) { berhenti(); setBunyi(false); return; }
    setBunyi(true);
    if (!(await baca(rapi(T(m.text)), () => setBunyi(false)))) { setBunyi(false); setNota(T("Peranti ini tiada suara untuk bahasa jawapan ini.")); }
  };
  const warna = (v) => (nilai === v ? "bg-lilac text-ungu" : "text-tinta2");
  return (
    <div className="-mt-1 -ml-3 flex flex-col">
      <div className="flex items-center">
        {adaSuara() && <ButangIkon nama={bunyi ? "henti" : "dengar"} saiz={20} label={bunyi ? T("Berhenti membaca") : T("Dengar jawapan")} className={bunyi ? "bg-lilac text-ungu" : "text-tinta2"} onClick={dengar} />}
        <ButangIkon nama="suka" saiz={20} label={T("Jawapan ini membantu")} aria-pressed={nilai === true} className={warna(true)} onClick={() => hantar(true)} />
        <ButangIkon nama="suka" saiz={20} ikonClass="rotate-180" label={T("Jawapan ini tidak membantu")} aria-pressed={nilai === false} className={warna(false)} onClick={() => hantar(false)} />
      </div>
      {nota && <p role="status" className="ml-3 text-xs text-tinta2">{nota}</p>}
    </div>
  );
}

// Gambar datang daripada telefon ini sahaja. Pada peranti lain hanya tandanya dipaparkan.
function SoalanSaya({ teks, gambar, bilaMuat, ubah }) {
  const ada = teks.endsWith(TANDA);
  return (
    <div className="flex max-w-[80%] flex-col items-end gap-2 self-end">
      {gambar && <img src={gambar.url} alt={T("Gambar anda")} onLoad={bilaMuat} className="max-h-60 max-w-full rounded-[20px] border border-nude" />}
      <p className="rounded-[20px_20px_4px_20px] bg-lilac px-4 py-3 text-[0.9375rem] leading-[1.375rem] whitespace-pre-wrap [overflow-wrap:anywhere]">{ada ? teks.slice(0, -TANDA.length).trimEnd() : teks}</p>
      {ada && !gambar && <p className="flex items-center gap-1.5 text-xs text-tinta2"><Ikon nama="gambar" saiz={16} />{T("Gambar tiada pada peranti ini")}</p>}
      {ubah && <button type="button" onClick={ubah} className="-my-2 flex min-h-11 items-center gap-1.5 px-2 text-xs font-semibold text-tinta2"><Ikon nama="pensel" saiz={16} />{T("Ubah mesej")}</button>}
    </div>
  );
}

// Jawapan yang mengambil masa disiapkan di belakang; skrin bertanya setiap dua saat. Talian yang terputus sekejap (telefon dikunci) tidak dikira gagal.
async function tungguJawapan(id, hidup, langkah) {
  for (const had = Date.now() + 15 * 60000; hidup.current;) {
    await new Promise((r) => setTimeout(r, 2000));
    try {
      const r = await api("GET", `/rooms/${id}/answer`);
      if (!r?.pending) return r;
      if (hidup.current) langkah(r);
    } catch (x) {
      if (x.status === 404 && (await api("GET", "/rooms/" + id)).messages.at(-1)?.role === "assistant") return null; // sudah siap dan tersimpan
      if (x.status !== 0 || Date.now() > had) throw x;
    }
  }
  return null;
}

// Langkah agent semasa ia bekerja, dengan masa yang berjalan. `saat` daripada pelayan; di antaranya telefon mengira sendiri.
function Kemajuan({ langkah = "Sedang mencari data", siap = [], saat = 0 }) {
  const [mula, setMula] = useState(() => Date.now() - saat * 1000);
  const [kini, setKini] = useState(() => Date.now());
  useEffect(() => { setMula((m) => Math.min(m, Date.now() - saat * 1000)); }, [saat]);
  useEffect(() => {
    const t = setInterval(() => setKini(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const n = Math.max(0, Math.floor((kini - mula) / 1000));
  return (
    <div className="flex flex-col gap-2 text-sm text-tinta2">
      {siap.map((s) => <p key={s} className="flex items-center gap-2"><Ikon nama="tanda" saiz={16} />{T(s)}</p>)}
      <p className="flex items-center gap-2">
        <span aria-hidden="true" className="mx-1 flex gap-1">
          {[0, 1, 2, 3].map((i) => <span key={i} className={"size-1.5 animate-ombak rounded-full " + (i % 2 ? "bg-ungu" : "bg-magenta")} style={{ animationDelay: i * 0.15 + "s" }} />)}
        </span>
        <span role="status">{T(langkah)}</span>
        <span aria-hidden="true" className="tabular-nums">{n < 60 ? T("{0} saat", n) : T("{0} min {1} saat", Math.floor(n / 60), n % 60)}</span>
      </p>
    </div>
  );
}

const NAIK = 16; // piksel skrol ke atas yang memunculkan semula kotak taip
const HAMPIR_BAWAH = 48; // piksel dari hujung yang dikira sudah sampai ke mesej terkini

// Tajuk, meter, kotak taip dan bar disorok semasa skrol ke bawah, dan muncul semula di tempat yang sama apabila skrol ke atas sedikit (Faz 2026-12-27) atau sampai di hujung.
// `kekal`: pengguna sedang menaip, jadi kotak tidak disorok. `had`: skrin sibuk menggantikan ruangan, jadi ukuran dipasang semula selepasnya.
function useBacaPanjang(kekal, had) {
  const utama = useRef(null);
  const bawah = useRef(null);
  const [jauh, setJauh] = useState(false); // tidak di hujung: butang ke mesej terkini dipaparkan
  const dahulu = useRef(0);
  const diHujung = useRef(true);
  const [tinggi, setTinggi] = useState(0);
  const [sorok, setSorok] = useState(false);
  const keBawah = useCallback(() => {
    const m = utama.current;
    diHujung.current = true;
    setSorok(false);
    setJauh(false);
    if (m) { m.scrollTop = m.scrollHeight; dahulu.current = m.scrollTop; }
  }, []);
  useEffect(() => {
    const b = bawah.current;
    if (!b) return;
    const o = new ResizeObserver(() => setTinggi(b.offsetHeight));
    o.observe(b);
    return () => o.disconnect();
  }, [had]);
  useEffect(() => { if (diHujung.current) keBawah(); }, [tinggi, keBawah]);
  useEffect(() => { // papan kekunci atau putaran telefon mengubah tinggi skrin
    if (!utama.current) return;
    const o = new ResizeObserver(() => { if (diHujung.current) keBawah(); });
    o.observe(utama.current);
    return () => o.disconnect();
  }, [keBawah, had]);
  const onScroll = () => {
    const m = utama.current;
    const kini = Math.max(0, Math.min(m.scrollTop, m.scrollHeight - m.clientHeight)); // iOS melantun melepasi hujung
    const beza = kini - dahulu.current;
    diHujung.current = m.scrollHeight - kini - m.clientHeight < HAMPIR_BAWAH;
    setJauh(!diHujung.current);
    if (diHujung.current || kini === 0 || beza < -NAIK) setSorok(false);
    else if (beza > 6 && !kekal && !bawah.current.contains(document.activeElement)) setSorok(true);
    // arah naik dikumpul sehingga cukup, jadi gegaran jari tidak memunculkan kotak
    if (beza > 0 || beza < -NAIK) dahulu.current = kini;
  };
  const ikut = useCallback(() => { if (diHujung.current) keBawah(); }, [keBawah]); // gambar yang baru dimuat menambah tinggi perbualan
  // Jawapan baharu yang lebih tinggi daripada skrin dibuka dari permulaannya, bukan dari hujung (Faz 2026-12-27). Pengguna yang sedang membaca di atas tidak ditarik.
  const keAwal = useCallback(() => {
    const m = utama.current;
    const jawapan = m && [...m.querySelectorAll("article")].at(-1);
    if (!jawapan || !diHujung.current) return;
    const soalan = jawapan.previousElementSibling;
    const mula = soalan && soalan.offsetHeight < 160 ? soalan : jawapan;
    const hujung = m.scrollHeight - m.clientHeight;
    const y = m.scrollTop + mula.getBoundingClientRect().top - m.getBoundingClientRect().top - parseFloat(getComputedStyle(m).paddingTop);
    if (y >= hujung - HAMPIR_BAWAH) return keBawah();
    m.scrollTop = Math.max(0, y);
    dahulu.current = m.scrollTop;
    diHujung.current = false;
    setJauh(true);
  }, [keBawah]);
  return { utama, bawah, tinggi, sorok, jauh, onScroll, keBawah, keAwal, ikut };
}

export function Bilik({ id, bukaMenu, akaun, setAkaun }) {
  const [bilik, setBilik] = useState(null);
  const [ralatMuat, setRalatMuat] = useState("");
  const [teks, setTeks] = useState("");
  const [tunggu, setTunggu] = useState(null); // soalan yang sedang dihantar atau gagal: {teks, ralat}
  const [balasan, setBalasan] = useState(""); // balasan yang tidak disimpan, contoh penolakan peraturan
  const [nota, setNota] = useState(""); // catatan yang dibuat tetapi tidak disebut dalam jawapan
  const [had, setHad] = useState(false);
  const [dialog, setDialog] = useState("");
  const [makluman, setMakluman] = useState("");
  const [{ soalan: soalanPertama = "", cara: caraPertama = "", gambar: gambarPertama = null }] = useState(() => ambilKeadaan() || {});
  const [caraBaharu, setCara] = useState(caraPertama); // kosong: ikut pilihan terakhir ruangan ini
  const cara = caraBaharu || bilik?.answer_mode || "auto";
  const [gambar, setGambar] = useState(null);
  const [ubah, setUbah] = useState(null); // {id, tiadaGambar} bagi soalan terakhir yang sedang diubah
  const [baharu, setBaharu] = useState(""); // id jawapan yang baru sampai: hanya ia yang bergerak
  const [album, setAlbum] = useState({}); // gambar bagi mesej lama, daripada telefon ini
  const sudahMula = useRef(false);
  const hidup = useRef(true);
  useEffect(() => { hidup.current = true; return () => { hidup.current = false; }; }, []);

  const turun = useRef(() => {}); // ke hujung perbualan; hanya semasa menghantar
  const soalanAkhir = useRef(""); // id soalan terakhir yang sudah disimpan
  const muat = useCallback(async (jawapan = null) => {
    try {
      const b = await api("GET", "/rooms/" + id);
      const peta = await gambarRuangan(id, b.messages);
      soalanAkhir.current = b.messages.filter((m) => m.role === "user").at(-1)?.id || "";
      setAlbum(peta);
      const m = b.messages.at(-1);
      if (typeof jawapan === "string" && m?.role === "assistant" && m.text === jawapan) setBaharu(m.id);
      setBilik(b);
      setRalatMuat("");
      return b;
    } catch (x) {
      setRalatMuat(x.message);
    }
  }, [id]);

  // `sambung` benar: jawapan sudah disiapkan di belakang (halaman dimuat semula), jadi hanya menunggu.
  const hantar = useCallback(async (soalan, sambung = false, foto = null, ganti = null) => {
    setTeks("");
    setUbah(null);
    setGambar(null);
    setBalasan("");
    setNota("");
    setMakluman("");
    setTunggu({ teks: soalan, gambar: foto, ganti, ralat: "" });
    turun.current();
    if (!sambung) await (foto ? simpanGambar(id, foto.url, soalanAkhir.current) : buangMenunggu(id));
    try {
      let r = sambung ? { pending: true } : await api("POST", `/rooms/${id}/messages`, { text: soalan, ...(akaun.power ? { mode: cara } : {}), ...(foto ? { image: foto.data } : {}), ...(ganti ? { replace: ganti } : {}) });
      if (r?.pending) setTunggu({ teks: soalan, gambar: foto, ganti, ralat: "", langkah: "Agent sedang berfikir" });
      if (r?.pending) r = await tungguJawapan(id, hidup, (r) => setTunggu({ teks: soalan, gambar: foto, ganti, ralat: "", langkah: r.step, siap: r.done, saat: r.seconds }));
      if (!hidup.current) return;
      setNota(r?.notice || "");
      if (r?.ok === false) {
        setBalasan(r.text || r.message || "");
        setTunggu({ teks: soalan, gambar: foto, ganti, ralat: "", selesai: true });
      } else {
        const b = await muat(r?.text);
        // Sesetengah balasan (contoh agent bertanya balik) tidak disimpan; kekalkan pada skrin.
        const disimpan = b?.messages.at(-1)?.text === r?.text;
        setBalasan(disimpan ? "" : r?.text || "");
        setTunggu(disimpan ? null : { teks: soalan, gambar: foto, ganti, ralat: "", selesai: true });
      }
    } catch (x) {
      setNota(x.data.notice || "");
      if (x.data.code === "busy") {
        setTeks(soalan);
        setGambar(foto);
        setTunggu(null);
        setHad(true);
      } else {
        setTunggu({ teks: soalan, gambar: foto, ganti, ralat: x.message });
        if (x.status === 409) muat();
      }
    }
  }, [id, muat, cara, akaun.power]);

  useEffect(() => {
    if (sudahMula.current) return;
    sudahMula.current = true;
    if (soalanPertama) hantar(soalanPertama, false, gambarPertama);
    muat().then((b) => { if (b?.pending && !soalanPertama) hantar(b.pending, true, null, b.pending_replace); });
  }, [muat, hantar, soalanPertama, gambarPertama]);

  const bilangan = bilik?.messages.length || 0;
  const { utama, bawah, tinggi, sorok, jauh, onScroll, keBawah, keAwal, ikut } = useBacaPanjang(Boolean(teks.trim() || gambar), had);
  useEffect(() => { turun.current = keBawah; }, [keBawah]);
  const sudahDibuka = useRef("");
  useEffect(() => { // jawapan baharu tidak menarik pengguna yang sedang membaca di atas
    if (baharu && baharu !== sudahDibuka.current) { sudahDibuka.current = baharu; keAwal(); } else ikut();
  }, [bilangan, tunggu, balasan, baharu, keAwal, ikut]);
  useEffect(() => {
    if (!makluman) return;
    const t = setTimeout(() => setMakluman(""), 6000);
    return () => clearTimeout(t);
  }, [makluman]);
  const siap = (pesan) => { setDialog(""); setMakluman(pesan); muat(); };

  if (had) return <Sibuk undur={() => setHad(false)} />;
  const menunggu = Boolean(tunggu && !tunggu.ralat && !tunggu.selesai);
  const semua = bilik?.messages || [];
  const papar = menunggu && tunggu.ganti ? semua.slice(0, -2) : semua; // giliran lama disorok sementara penggantinya disiapkan; ia kembali jika gagal
  const bolehUbah = akaun.power && !tunggu && !ubah && !balasan && semua.at(-1)?.role === "assistant" && semua.at(-2)?.role === "user" ? semua.at(-2) : null;
  const akhir = !menunggu && semua.at(-1)?.role === "assistant" ? semua.at(-1) : null; // hanya jawapan terakhir boleh disimpan ke Hasil (Faz 2026-12-27)
  const mulaUbah = () => {
    const m = bolehUbah;
    const foto = album[m.id];
    setTeks(m.text.endsWith(TANDA) ? m.text.slice(0, -TANDA.length).trimEnd() : m.text);
    setGambar(foto ? { url: foto.url, data: foto.url.split(",")[1] } : null);
    setUbah({ id: m.id, tiadaGambar: m.text.endsWith(TANDA) && !foto, batal: () => { setUbah(null); setTeks(""); setGambar(null); } });
  };
  const peratus = bilik?.usage_percent ?? 0;
  const tutup = bilik && (bilik.status === "closed" || peratus >= 100);
  return (
    <Rangka className="h-dvh">
      {/* tajuk, kotak taip dan bar berada di atas kawasan skrol, jadi menyoroknya tidak menggerakkan teks yang sedang dibaca */}
      <div className="relative cahaya min-h-0 flex-1 overflow-hidden bg-latar">
      <div inert={sorok} className={"absolute inset-x-0 top-0 z-10 bg-latar transition duration-200 " + (sorok ? "invisible -translate-y-full" : "")}>
      <header className="flex h-14 items-center px-3 pt-2">
        <ButangMenu onClick={bukaMenu} />
        <h1 className="min-w-0 flex-1 truncate font-tajuk text-base font-semibold">{bilik?.title || T("Ruangan")}</h1>
        <ButangIkon nama="lagi" label={T("Pilihan ruangan")} className="text-ungu disabled:opacity-60" disabled={!bilik} onClick={() => setDialog("pilihan")} />
      </header>
      {bilik && (
        <div className="flex h-8 items-center gap-3 px-5 pb-1">
          <progress aria-label={T("Penggunaan ruangan")} value={peratus} max={100}
            className="h-1.5 flex-1 appearance-none overflow-hidden rounded-full bg-lilac [&::-moz-progress-bar]:bg-magenta-lembut [&::-webkit-progress-bar]:bg-lilac [&::-webkit-progress-value]:bg-magenta-lembut" />
          <span className="text-xs text-tinta2">{T("Ruangan {0}% penuh", peratus)}</span>
        </div>
      )}
      </div>
      <main ref={utama} onScroll={onScroll} style={{ paddingBottom: tinggi + 32 }} className="flex h-full flex-col gap-4 overflow-y-auto overscroll-contain px-5 pt-24">
        {ralatMuat && (
          <div className="flex flex-col gap-3 pt-6">
            <Ralat>{ralatMuat}</Ralat>
            <Butang jenis="kedua" onClick={() => muat()}>{T("Cuba lagi")}</Butang>
            <Butang jenis="teks" ke="/">{T("Kembali ke Sembang")}</Butang>
          </div>
        )}
        {!bilik && !ralatMuat && <p role="status" className="pt-6 text-sm text-tinta2">{T("Memuatkan ruangan")}</p>}
        {bilik && bilangan === 0 && !tunggu && <p className="pt-6 text-[0.9375rem] leading-[1.375rem] text-tinta2">{T("Ruangan ini masih kosong. Tanya soalan pertama anda.")}</p>}
        {papar.map((m) => <Mesej key={m.id} m={m} gambar={album[m.id]} bilaMuat={ikut} ubah={!tutup && m === bolehUbah ? mulaUbah : null} terakhir={m === akhir} gerak={m.id === baharu} />)}
        {tunggu && <SoalanSaya teks={tunggu.teks} gambar={tunggu.gambar} bilaMuat={ikut} />}
        {menunggu && <Kemajuan langkah={tunggu.langkah} siap={tunggu.siap} saat={tunggu.saat} />}
        {balasan && <TeksJawapan key={balasan} role="status" teks={balasan} gerak />}
        <Makluman>{nota}</Makluman>
        {tunggu?.ralat && (
          <div className="flex animate-muncul flex-col gap-2">
            <Ralat>{tunggu.ralat}</Ralat>
            {!tutup && <Butang jenis="kedua" className="min-h-11! w-fit! text-sm!" onClick={() => hantar(tunggu.teks, false, tunggu.gambar, tunggu.ganti)}>{T("Hantar semula")}</Butang>}
          </div>
        )}
        {bilik && !tutup && peratus >= 80 && <p className="rounded-2xl bg-jambu px-4 py-3 text-sm">{T("Ruangan ini hampir penuh. Mulakan ruangan baharu untuk topik seterusnya.")}</p>}
      </main>
      <div ref={bawah} inert={sorok} className={"absolute inset-x-0 bottom-0 z-10 bg-latar pudar transition duration-200 " + (sorok ? "invisible translate-y-full" : "")}>
      <div className="shrink-0 px-4"><Makluman>{makluman}</Makluman></div>
      {tutup ? (
        <div className="flex shrink-0 flex-col gap-2 px-4 py-2">
          <p className="text-center text-sm text-tinta2">{T("Ruangan ini sudah ditutup dan hanya boleh dibaca.")}</p>
          <Butang ke="/">{T("Ruangan baharu")}</Butang>
        </div>
      ) : (
        <KotakTaip nilai={teks} setNilai={setTeks} hantar={(q, s, foto) => hantar(q, s, foto, ubah?.id)} ubah={ubah} sibuk={menunggu || !bilik} petunjuk={T("Jawab atau tanya soalan lain")} gambar={gambar} setGambar={akaun.power ? setGambar : null} pilihan={akaun.power ? <span className="flex min-w-0 items-center"><PilihCara cara={cara} setCara={setCara} /><PilihModel akaun={akaun} setAkaun={setAkaun} /></span> : null} />
      )}
      <BarBawah aktif="sembang" pudar={false} />
      </div>
      {jauh && (
        <button type="button" aria-label={T("Ke mesej terkini")} onClick={keBawah} style={{ bottom: sorok ? "max(16px, env(safe-area-inset-bottom))" : tinggi - 6 }}
          className="absolute right-3 z-10 flex size-11 animate-muncul items-center justify-center rounded-full">
          <span className="flex size-8 items-center justify-center rounded-full border border-nude bg-latar text-ungu shadow-md"><Ikon nama="kanan" saiz={16} className="rotate-90" /></span>
        </button>
      )}
      </div>
      {dialog === "pilihan" && (
        <Dialog tajuk={T("Pilihan ruangan")} tutup={() => setDialog((d) => (d === "pilihan" ? "" : d))}>
          {akhir && <Butang jenis="kedua" onClick={() => setDialog("hasil")}><Ikon nama={akhir.saved ? "tanda" : "tambah"} saiz={20} />{akhir.saved ? T("Jawapan terakhir dalam Hasil") : T("Simpan jawapan terakhir")}</Butang>}
          <Semat bilik={bilik} siap={siap} />
          <Butang jenis="kedua" onClick={() => setDialog("projek")}><Ikon nama="projek" saiz={20} />{bilik.project_id ? T("Tukar projek") : T("Masukkan ke projek")}</Butang>
          {bilangan > 0 && <Butang jenis="kedua" ke={"/ruangan/" + id + "/muat-turun"}><Ikon nama="turun" saiz={20} />{T("Muat turun sembang")}</Butang>}
          <Butang jenis="kedua" onClick={() => setDialog("tajuk")}><Ikon nama="pensel" saiz={20} />{T("Tukar tajuk")}</Butang>
          <Butang jenis="kedua" className="border-bahaya! text-bahaya!" onClick={() => setDialog("padam")}><Ikon nama="tong" saiz={20} />{T("Padam ruangan")}</Butang>
        </Dialog>
      )}
      {dialog === "projek" && <PilihProjek tajuk={T("Masukkan ke projek")} semasa={bilik.project_id} tutup={() => setDialog("")}
        pilih={async (p) => { await api("PATCH", "/rooms/" + id, { project_id: p?.id || null }); siap(p ? T("Ruangan ini kini dalam projek {0}.", p.name) : T("Ruangan ini dikeluarkan daripada projek.")); }} />}
      {dialog === "hasil" && akhir && <PilihProjek tajuk={T("Simpan ke Hasil")} ayat={T("Jawapan disimpan bersama soalan, sumber dan tarikhnya.")} tutup={() => setDialog("")}
        pilih={async (p) => { await api("POST", "/results", { project_id: p.id, message_id: akhir.id }); siap(T("Jawapan disimpan dalam Hasil projek {0}.", p.name)); }} />}
      {dialog === "tajuk" && <TukarTajuk bilik={bilik} tutup={() => setDialog("")} siap={(title) => { setBilik({ ...bilik, title }); setDialog(""); }} />}
      {dialog === "padam" && <PadamRuangan id={id} tutup={() => setDialog("")} />}
    </Rangka>
  );
}

function Semat({ bilik, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async () => {
    await api("PATCH", "/rooms/" + bilik.id, { pinned: !bilik.pinned });
    siap(bilik.pinned ? T("Ruangan ini tidak lagi disemat.") : T("Ruangan ini disemat di atas dalam menu."));
  });
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-2">
      <Butang type="submit" jenis="kedua" sibuk={sibuk}><Ikon nama="semat" saiz={20} />{bilik.pinned ? T("Buang semat") : T("Semat ruangan")}</Butang>
      <Ralat>{ralat}</Ralat>
    </form>
  );
}

function TukarTajuk({ bilik, tutup, siap }) {
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    await api("PATCH", "/rooms/" + bilik.id, { title: b.tajuk });
    siap(b.tajuk.trim());
  });
  return (
    <Dialog tajuk={T("Tukar tajuk")} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Medan label={T("Tajuk ruangan")} name="tajuk" semak defaultValue={bilik.title} maxLength={80} autoComplete="off" required data-fokus />
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Simpan")}</Butang>
        <Butang jenis="teks" onClick={tutup}>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}

export function PadamRuangan({ id, tutup, siap = () => pergi("/", { ganti: true }) }) {
  const { ralat, sibuk, onSubmit } = useBorang(async () => {
    await api("DELETE", "/rooms/" + id);
    buangGambar(id);
    siap();
  });
  return (
    <Dialog tajuk={T("Padam ruangan ini?")} tutup={tutup}>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <p className="text-[0.9375rem] leading-[1.375rem]">{T("Semua mesej dan memori ruangan ini dipadam dan tidak boleh dikembalikan. Jawapan yang disimpan dalam Hasil kekal bersama soalannya. Kuota bulan ini tidak bertambah.")}</p>
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Padam ruangan")}</Butang>
        <Butang jenis="teks" onClick={tutup} data-fokus>{T("Batal")}</Butang>
      </form>
    </Dialog>
  );
}
