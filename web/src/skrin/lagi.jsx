// Tiga halaman di bawah Tetapan akaun: Penggunaan, Apa yang agent boleh buat, dan Muat turun data saya.
import { T, bahasa } from "../bahasa.js";
import { useState } from "react";
import { api } from "../api.js";
import { Butang, failTeks, Makluman, Medan, Ralat, simpanFail, Skrin, tarikh, useBorang, useMuat } from "../komponen.jsx";

export function Penggunaan() {
  const { data, status } = useMuat("/quota");
  return (
    <Skrin tajuk={T("Penggunaan")} balik="/tetapan">
      {status || (
        <>
          <div className="flex flex-col gap-3 rounded-2xl border border-nude p-4">
            <p className="font-tajuk text-xl font-bold">{T("Baki: {0} daripada {1} ruangan bulan ini", data.rooms_remaining, data.rooms_total)}</p>
            <progress aria-label={T("Baki ruangan")} value={data.rooms_remaining} max={data.rooms_total}
              className="h-2 w-full appearance-none overflow-hidden rounded-full bg-lilac [&::-moz-progress-bar]:bg-magenta-lembut [&::-webkit-progress-bar]:bg-lilac [&::-webkit-progress-value]:bg-magenta-lembut" />
            <p className="text-sm">{T("Kuota baharu pada {0}.", tarikh(data.resets_at))}</p>
          </div>
          <ul className="flex list-disc flex-col gap-2 pl-5 text-[0.9375rem] leading-[1.375rem]">
            <li>{T("Satu ruangan baharu mengurangkan baki sebanyak satu.")}</li>
            <li>{T("Setiap ruangan ada had sendiri. Bar di atas perbualan menunjukkan berapa penuh ruangan itu.")}</li>
            <li>{T("Membaca ruangan lama, menyimpan Hasil dan membuat laporan tidak mengurangkan baki.")}</li>
            <li>{T("Memadam ruangan tidak menambah baki.")}</li>
          </ul>
        </>
      )}
    </Skrin>
  );
}

const Senarai = ({ tajuk, isi }) => (
  <section className="flex flex-col gap-2">
    <h2 className="font-tajuk text-lg font-bold">{tajuk}</h2>
    <ul className="flex list-disc flex-col gap-2 pl-5 text-[0.9375rem] leading-[1.375rem]">{isi.map((x) => <li key={x}>{x}</li>)}</ul>
  </section>
);

export function Keupayaan() {
  const { data, status } = useMuat("/coverage");
  return (
    <Skrin tajuk={T("Apa yang agent boleh buat")} balik="/tetapan">
      <Senarai tajuk={T("Boleh")} isi={[
        T("Jawab soalan pasaran Malaysia: modal, kos, harga, persaingan, risiko dan lesen am, dengan sumber dan tarikh."),
        T("Tulis caption, poster, nama dan slogan, cadangkan warna, dan rancang promosi, dilabel sebagai cadangan."),
        T("Bandingkan dua industri."),
        T("Kira margin, untung, titik pulang modal dan unjuran daripada angka yang anda beri."),
        T("Ingat bisnes anda dan cara jawapan yang anda suka, jika anda benarkan."),
      ]} />
      <Senarai tajuk={T("Belum boleh")} isi={[
        T("Harga pesaing hari ini, produk laris atau jualan sebenar pesaing."),
        T("Trend media sosial."),
        T("Data peringkat taman perumahan."),
        T("Nasihat kewangan, pelaburan, undang-undang atau cukai, dan jaminan untung."),
      ]} />
      {status || (
        <>
          <Senarai tajuk={T("Industri dengan data kos")} isi={data.industries.filter((i) => i.costs).map((i) => T(i.name))} />
          <Senarai tajuk={T("Industri dengan maklumat am sahaja")} isi={data.industries.filter((i) => !i.costs).map((i) => T(i.name))} />
        </>
      )}
      <p className="text-sm text-tinta2">{T("Jika sesuatu tiada data, agent akan menyatakannya dan tidak meneka.")}</p>
    </Skrin>
  );
}

export function MuatTurunData() {
  const [siap, setSiap] = useState(false);
  const { ralat, sibuk, onSubmit } = useBorang(async (b) => {
    setSiap(false);
    simpanFail(bahasa() === "en" ? "roumlab-my-data.txt" : "roumlab-data-saya.txt", failTeks(T("Data saya"), await api("POST", "/account/export", { password: b.kata })));
    setSiap(true);
  });
  return (
    <Skrin tajuk={T("Muat turun data saya")} balik="/tetapan">
      <p className="text-[0.9375rem] leading-[1.375rem]">{T("Satu fail teks dengan semua yang RoumLab simpan tentang anda: akaun, persetujuan, Titik mula saya, memori, projek, Hasil, laporan, catatan jualan dan ruangan.")}</p>
      <p className="text-sm text-tinta2">{T("Kata laluan dan kunci 2FA tidak disertakan. Simpan fail ini di tempat selamat.")}</p>
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <Medan label={T("Kata laluan")} name="kata" jenis="password" autoComplete="current-password" required />
        <Ralat>{ralat}</Ralat>
        <Butang type="submit" sibuk={sibuk}>{T("Muat turun")}</Butang>
        <Makluman>{siap && T("Fail sudah dimuat turun.")}</Makluman>
      </form>
    </Skrin>
  );
}
