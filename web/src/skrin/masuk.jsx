// Skrin 1 hingga 5: Pintu masuk, Daftar, Semak emel (dan sahkan), Log masuk, Lupa kata laluan (dan set semula).
import { T } from "../bahasa.js";
import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Ikon, Kilauan, Logo } from "../ikon.jsx";
import { Pautan, ambilKeadaan, pergi } from "../laluan.jsx";
import { Butang, KepalaBorang, Kotak, Makluman, Medan, PilihBahasa, penafian, Ralat, Rangka, Tajuk, useBorang } from "../komponen.jsx";
import { SkrinMesej } from "./had.jsx";

export function PintuMasuk() {
  return (
    <Rangka className="px-5">
      <PilihBahasa className="mt-3 self-end" />
      <Kilauan letak={["top-[14%] left-[76%]", "top-[18%] left-[85%]", "top-[20%] left-[69%]"]} />
      <main className="flex flex-1 flex-col items-center justify-center gap-4 py-8 text-center">
        <Logo saiz={96} />
        <Tajuk className="font-nama! text-[2.25rem]! leading-[2.75rem]!">RoumLab</Tajuk>
        <p className="text-[0.9375rem] leading-[1.375rem] text-tinta2">{T("Kajian pasaran Malaysia, dengan sumber dan tarikh.")}</p>
      </main>
      <div className="flex flex-col gap-2">
        <Butang ke="/daftar">{T("Daftar")}</Butang>
        <Butang ke="/log-masuk" jenis="kedua">{T("Log masuk")}</Butang>
      </div>
      <footer className="flex flex-col items-center gap-2 pt-3 pb-5 text-center text-xs text-tinta2">
        <div className="flex flex-wrap justify-center gap-1">
          {[["/terma", T("Terma Penggunaan")], ["/privasi", T("Dasar Privasi")], ["/disclaimer", T("Disclaimer")]].map(([ke, nama]) => (
            <Pautan key={ke} ke={ke} className="flex min-h-11 items-center px-2">{nama}</Pautan>
          ))}
        </div>
        <p className="max-w-80 leading-[1.125rem]">{penafian()}</p>
      </footer>
    </Rangka>
  );
}

export function Daftar() {
  const [perluKod, setPerluKod] = useState(false);
  const [penuh, setPenuh] = useState(false);
  const semakKod = () => api("GET", "/config").then((c) => setPerluKod(c.invite_code_required), () => {});
  useEffect(() => { semakKod(); }, []);
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    if (b.privasi !== "on") throw new Error(T("Tandakan persetujuan Terma Penggunaan dan Dasar Privasi untuk mendaftar."));
    try {
      await api("POST", "/register", {
        email: b.emel, password: b.kata, display_name: b.nama, invite_code: b.kod || "",
        terms_consent: true, privacy_consent: true, saving_consent: true, memory_consent: b.memori === "on",
      });
    } catch (x) {
      if (x.data?.beta_full) return setPenuh(true);
      semakKod(); // suis kod jemputan mungkin baru dihidupkan
      throw x;
    }
    pergi("/semak-emel", { keadaan: { emel: b.emel } });
  });
  if (penuh) return <SkrinMesej ikon="orang" tajuk={T("Beta sudah penuh")} ayat={T("Sudah ada akaun? Log masuk sahaja.")} butang={<Butang ke="/log-masuk">{T("Log masuk")}</Butang>} />;
  return (
    <Rangka className="px-5">
      <KepalaBorang />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-5">
        <Tajuk>{T("Cipta akaun anda")}</Tajuk>
        <div className="flex flex-col gap-4">
          <Medan label={T("Emel")} name="emel" jenis="email" autoComplete="email" inputMode="email" placeholder="nama@contoh.com" required />
          <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="new-password" minLength={15} maxLength={128} required bantuan={T("Sekurang-kurangnya 15 aksara.")} />
          <Medan label={T("Nama pengguna")} name="nama" semak autoComplete="nickname" placeholder={T("Nama yang dipaparkan")} required />
          {perluKod && <Medan label={T("Kod jemputan")} name="kod" autoComplete="off" autoCapitalize="characters" placeholder="XXXX-XXXX" required />}
        </div>
        <div className="flex flex-col gap-1">
          <Kotak name="privasi">{T("Saya berumur 18 tahun ke atas dan setuju dengan")}{" "}<a href="/terma" target="_blank" rel="noopener" className="font-semibold text-ungu underline">{T("Terma Penggunaan")}</a>, <a href="/privasi" target="_blank" rel="noopener" className="font-semibold text-ungu underline">{T("Dasar Privasi")}</a>{" "}{T("dan simpanan perbualan.")}</Kotak>
          <Kotak name="memori">{T("Benarkan agent ingat perkara yang saya kongsi (pilihan).")}</Kotak>
        </div>
        <Ralat>{ralat}</Ralat>
        <div className="mt-auto flex flex-col gap-1 pb-5">
          <Butang type="submit" sibuk={sibuk}>{T("Daftar")}</Butang>
          <Butang ke="/log-masuk" jenis="teks">{T("Sudah ada akaun? Log masuk")}</Butang>
        </div>
      </form>
    </Rangka>
  );
}

function Bulatan({ ikon }) {
  return (
    <div className="relative flex size-22 items-center justify-center rounded-full bg-lilac text-ungu">
      <Ikon nama={ikon} saiz={40} tebal={1.6} />
      <Kilauan letak={["top-0.5 left-18", "top-15 -left-1.5"]} />
    </div>
  );
}

export function SemakEmel() {
  const [emel] = useState(() => ambilKeadaan()?.emel || "");
  const [pesan, setPesan] = useState("");
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    setPesan("");
    setPesan((await api("POST", "/verify/resend", { email: emel || b.emel })).message);
  });
  return (
    <Rangka className="px-5">
      <KepalaBorang lalai="/daftar" jenama={false} />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-6 pt-12">
        <Bulatan ikon="emel" />
        <div className="flex flex-col gap-3 text-[0.9375rem] leading-[1.375rem] text-tinta2">
          <Tajuk className="text-tinta">{T("Semak emel anda")}</Tajuk>
          {emel && <p className="break-words">{T("Dihantar ke")} <strong className="text-tinta">{emel}</strong>.</p>}
          <p>{T("Klik pautan dalam emel, sah 24 jam.")}</p>
          <p>{T("Tiada emel? Semak folder spam.")}</p>
        </div>
        {!emel && <Medan label={T("Emel")} name="emel" jenis="email" autoComplete="email" required />}
        <Ralat>{ralat}</Ralat>
        <Makluman>{pesan}</Makluman>
        <div className="flex flex-col gap-2">
          <Butang type="submit" jenis="kedua" sibuk={sibuk}>{T("Hantar semula pautan")}</Butang>
          <Butang ke="/daftar" jenis="teks">{T("Tukar emel")}</Butang>
        </div>
        <div className="mt-auto pb-5"><Butang ke="/log-masuk">{T("Log masuk")}</Butang></div>
      </form>
    </Rangka>
  );
}

// Token diambil sekali daripada pautan emel, kemudian dibuang daripada alamat supaya tidak tinggal dalam sejarah pelayar.
function useTokenPautan() {
  const [token] = useState(() => new URLSearchParams(window.location.search).get("t") || "");
  useEffect(() => { if (window.location.search) window.history.replaceState(window.history.state, "", window.location.pathname); }, []);
  return token;
}

export function SahkanEmel() {
  const token = useTokenPautan();
  const [rosak, setRosak] = useState(!token);
  const { ralat, sibuk, onSubmit } = useBorang(async () => {
    const r = await api("POST", "/verify", { token }).catch((x) => {
      if (x.data?.error?.startsWith("Pautan")) setRosak(true); // ralat lain (talian, beta penuh) tidak menghanguskan pautan
      throw x;
    });
    pergi("/log-masuk", { ganti: true, keadaan: { pesan: r.message } });
  });
  return (
    <Rangka className="px-5">
      <KepalaBorang lalai="/" />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-6 pt-12">
        <Bulatan ikon="tanda" />
        <Tajuk>{T("Sahkan emel anda")}</Tajuk>
        <Ralat>{ralat || (!token && T("Pautan ini tidak lengkap. Buka semula pautan daripada emel anda."))}</Ralat>
        <div className="mt-auto flex flex-col gap-1 pb-5">
          {!rosak && <Butang type="submit" sibuk={sibuk}>{T("Sahkan emel")}</Butang>}
          {rosak && <Butang ke="/semak-emel">{T("Minta pautan baharu")}</Butang>}
        </div>
      </form>
    </Rangka>
  );
}

export function LogMasuk({ selesai }) {
  const [{ pesan = "", balik = "/" }] = useState(() => ambilKeadaan() || {});
  const [perluKod, setPerluKod] = useState(false);
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    try {
      await api("POST", "/login", { email: b.emel, password: b.kata, code: b.kod || "" }, { senyap: true });
    } catch (x) {
      if (x.data?.needs_code && !perluKod) return setPerluKod(true);
      throw x;
    }
    await selesai(balik);
  });
  return (
    <Rangka className="px-5">
      <Kilauan letak={["top-18 left-[82%]", "top-25 left-[90%]"]} />
      <KepalaBorang />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-6 pt-6">
        <Tajuk>{T("Selamat kembali")}</Tajuk>
        <Makluman>{pesan}</Makluman>
        <div className="flex flex-col gap-4">
          <Medan label={T("Emel")} name="emel" jenis="email" autoComplete="username" inputMode="email" placeholder="nama@contoh.com" required />
          <div>
            <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required />
            <Pautan ke="/lupa-kata-laluan" className="inline-flex min-h-11 items-center text-sm font-semibold text-ungu">{T("Lupa kata laluan?")}</Pautan>
          </div>
          {perluKod && (
            <div className="animate-muncul rounded-2xl kaca p-4">
              <Medan label={T("Kod pengesah 2FA")} name="kod" autoComplete="one-time-code" autoCapitalize="none" placeholder={T("6 digit atau kod pemulihan")} autoFocus required />
            </div>
          )}
        </div>
        <Ralat>{ralat}</Ralat>
        <div className="mt-auto flex flex-col gap-1 pb-5">
          <Butang type="submit" sibuk={sibuk}>{T("Log masuk")}</Butang>
          <Butang ke="/daftar" jenis="teks">{T("Belum ada akaun? Daftar")}</Butang>
        </div>
      </form>
    </Rangka>
  );
}

export function LupaKataLaluan() {
  const [pesan, setPesan] = useState("");
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    setPesan("");
    setPesan((await api("POST", "/password/forgot", { email: b.emel })).message);
  });
  return (
    <Rangka className="px-5">
      <KepalaBorang lalai="/log-masuk" />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-6 pt-6">
        <div className="flex flex-col gap-3">
          <Tajuk>{T("Lupa kata laluan?")}</Tajuk>
          <p className="text-[0.9375rem] leading-[1.375rem] text-tinta2">{T("Kami hantar pautan ke emel anda.")}</p>
        </div>
        <Medan label={T("Emel")} name="emel" jenis="email" autoComplete="email" inputMode="email" placeholder="nama@contoh.com" required />
        <Ralat>{ralat}</Ralat>
        <Makluman>{pesan}</Makluman>
        <div className="mt-auto pb-5"><Butang type="submit" sibuk={sibuk}>{T("Hantar pautan")}</Butang></div>
      </form>
    </Rangka>
  );
}

export function SetSemula({ sesiTamat }) {
  const token = useTokenPautan();
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    const r = await api("POST", "/password/reset", { token, password: b.kata });
    sesiTamat();
    pergi("/log-masuk", { ganti: true, keadaan: { pesan: r.message } });
  });
  return (
    <Rangka className="px-5">
      <KepalaBorang lalai="/log-masuk" />
      <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-6 pt-6">
        <Tajuk>{T("Kata laluan baharu")}</Tajuk>
        {token && <Medan label={T("Kata laluan baharu")} name="kata" jenis="password" autoComplete="new-password" minLength={15} maxLength={128} required bantuan={T("Sekurang-kurangnya 15 aksara.")} />}
        <Ralat>{ralat || (!token && T("Pautan ini tidak lengkap. Buka semula pautan daripada emel anda."))}</Ralat>
        <div className="mt-auto flex flex-col gap-1 pb-5">
          {token && <Butang type="submit" sibuk={sibuk}>{T("Tukar kata laluan")}</Butang>}
          {(ralat || !token) && <Butang ke="/lupa-kata-laluan" jenis="teks">{T("Minta pautan baharu")}</Butang>}
        </div>
      </form>
    </Rangka>
  );
}
