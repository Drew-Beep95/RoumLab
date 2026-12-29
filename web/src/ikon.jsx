import { useId } from "react";

const LALUAN = {
  menu: "M4 7h16M4 12h16M4 17h10",
  kembali: "M15 5l-7 7 7 7",
  tambah: "M12 5v14M5 12h14",
  hantar: "M12 19V5M6 11l6-6 6 6",
  sembang: "M12 4a8 8 0 1 1-3.7 15.1L4 20l1-4.2A8 8 0 0 1 12 4z",
  projek: "M4 8a2 2 0 0 1 2-2h3.5l2 2.5H18a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z",
  dokumen: "M8 4h5.5L18 8.5V18a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM13.5 4v4.5H18M9.5 13h5M9.5 16.5h3",
  cari: "M11 5a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM20 20l-4-4",
  jam: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4l3 2",
  butiran: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM5 20c0-3.500 3-6 7-6s7 2.500 7 6",
  semat: "M9 4h6l-1 6 3 3v2H7v-2l3-3zM12 15v6",
  tetapan: "M4 7h9M17 7h3M15 5v4M4 17h3M11 17h9M9 15v4",
  keluar: "M10 5H5v14h5M14 8l4 4-4 4M18 12H9",
  emel: "M3 6h18v12H3zM3 7l9 6 9-6",
  turun: "M12 4v11M7 10l5 5 5-5M5 20h14",
  jualan: "M4 20h16M7 20v-6M12 20V9M17 20V5",
  salin: "M9 9h11v11H9zM5 15V4h11",
  tanda: "M5 12l5 5 9-10",
  orang: "M12 8a3 3 0 1 0-6 0 3 3 0 0 0 6 0M3 19c0-3 2.500-5 6-5s6 2 6 5M16 5a3 3 0 0 1 0 6M18 14c2 .6 3 2.300 3 5",
  pasir: "M7 4h10M7 20h10M8 4c0 5 4 5 4 8s-4 3-4 8M16 4c0 5-4 5-4 8s4 3 4 8",
  lagi: "M5 12h.01M12 12h.01M19 12h.01",
  pensel: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  tong: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13",
  langkah: "M5 6h.01M5 12h.01M5 18h.01M10 6h10M10 12h10M10 18h7",
  gambar: "M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15.500 9h.01",
  suka: "M7 11v9H4v-9zM7 11l4-8a2 2 0 0 1 3 2l-1 5h5.500a2 2 0 0 1 2 2.400l-1.200 6a2 2 0 0 1-2 1.600H7",
  dengar: "M4 10v4h4l5 4V6L8 10zM16.500 9a4 4 0 0 1 0 6M19 6.500a8 8 0 0 1 0 11",
  henti: "M7 7h10v10H7z",
  tutup: "M6 6l12 12M18 6L6 18",
  kanan: "M9 5l7 7-7 7",
  kunci: "M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3",
  mata: "M3 12s3-6 9-6 9 6 9 6-3 6-9 6-9-6-9-6zM12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4",
};

export function Ikon({ nama, saiz = 24, tebal = 1.8, className = "" }) {
  return (
    <svg width={saiz} height={saiz} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={nama === "lagi" ? 3 : tebal}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={"shrink-0 " + className}>
      <path d={LALUAN[nama]} />
    </svg>
  );
}

export function Logo({ saiz = 28 }) {
  const id = useId();
  return (
    <svg width={saiz} height={saiz} viewBox="44 56 120 118" aria-hidden="true" className="shrink-0">
      <defs>
        <linearGradient id={id} gradientUnits="userSpaceOnUse" x1="50" y1="170" x2="160" y2="60">
          <stop offset="0" className="[stop-color:var(--color-logo-a)]" />
          <stop offset="1" className="[stop-color:var(--color-logo-b)]" />
        </linearGradient>
      </defs>
      <g fill={`url(#${id})`}>
        <circle cx="61.5" cy="158.5" r="13" />
        <circle cx="89.5" cy="130.5" r="21" />
        <circle cx="130.5" cy="89.5" r="31" />
        <path d="M74.47 159.31A8.99 8.99 0 0 1 85.26 151.07L68.93 134.74A8.99 8.99 0 0 1 60.69 145.53Z" />
        <path d="M110.50 130.31A10.76 10.76 0 0 1 123.64 119.73L100.27 96.36A10.76 10.76 0 0 1 89.69 109.50Z" />
      </g>
    </svg>
  );
}

const WARNA_KILAU = ["text-magenta-lembut", "text-nude", "text-jambu"];
// Hiasan sahaja. `letak` ialah kelas kedudukan Tailwind bagi setiap kilauan.
export function Kilauan({ letak }) {
  return letak.map((kelas, i) => (
    <svg key={kelas} aria-hidden="true" viewBox="0 0 12 12"
      className={`pointer-events-none absolute animate-kelip ${["size-3", "size-2", "size-2.5"][i % 3]} ${WARNA_KILAU[i % 3]} ${["", "[animation-delay:1s]", "[animation-delay:2s]"][i % 3]} ${kelas}`}>
      <path d="M6 0l1.2 4.8L12 6 7.2 7.2 6 12 4.8 7.2 0 6l4.8-1.2z" fill="currentColor" />
    </svg>
  ));
}
