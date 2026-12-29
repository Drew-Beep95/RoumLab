// Hiasan jatuh pada skrin utama (Faz 2026-12-27). Dilukis sendiri dengan SVG. Perlahan, pudar sebelum sampai ke teks, dan tidak boleh disentuh.
import { Kilauan } from "./ikon.jsx";
import { bentuk, musim } from "./musim.js";
import { usePaparan } from "./paparan.js";
import { Salji } from "./salji.jsx";

const petal = (n, d) => Array.from({ length: n }, (_, i) => <path key={i} d={d} transform={`rotate(${(360 / n) * i} 6 6)`} />);
// [lukisan, warna]. Warna berselang-seli antara zarah.
const LUKIS = {
  bintang: [<path d="M6 0l1.2 4.8L12 6 7.2 7.2 6 12 4.8 7.2 0 6l4.8-1.2z" />, ["magenta-lembut", "nude", "jambu", "logo-a"]],
  percik: [petal(8, "M5.6 0.4h0.8l-0.15 3h-0.5z"), ["magenta-lembut", "hias-kuning", "logo-a"]],
  sakura: [<>{petal(5, "M6 6C4 4.4 4 2 5.3 0.8L6 1.5l0.7-0.7C8 2 8 4.4 6 6z")}<circle cx="6" cy="6" r="0.9" fill="var(--color-hias-kuning)" /></>, ["magenta-lembut", "jambu"]],
  sabit: [<path d="M7.5 1.2A5 5 0 1 0 10.8 7.5 4 4 0 1 1 7.5 1.2z" />, ["hias-kuning", "logo-a"]],
  pelita: [<><path d="M6 0.3C7.6 2.4 7.4 4.2 6 4.6 4.6 4.2 4.4 2.4 6 0.3z" /><path d="M3.4 5.4h5.2l0.9 5.2c0 0.7-0.6 1.1-1.2 1.1H3.7c-0.6 0-1.2-0.4-1.2-1.1z" opacity="0.65" /></>, ["hias-kuning", "magenta-lembut"]],
  diya: [<><path d="M6 0.4C7.8 2.8 7.6 5 6 5.6 4.4 5 4.2 2.8 6 0.4z" /><path d="M0.8 6.4h10.4c-0.5 3.2-2.6 5-5.2 5S1.3 9.6 0.8 6.4z" opacity="0.65" /></>, ["hias-kuning", "magenta-lembut"]],
  merdeka: [<path d="M6 0.5l1.7 3.7 4 0.4-3 2.7 0.9 4L6 9.2l-3.6 2.1 0.9-4-3-2.7 4-0.4z" />, ["hias-biru", "hias-merah", "hias-kuning"]],
  kelopak: [<path d="M6 0.6C9.6 3 9.8 8 6 11.4 2.2 8 2.4 3 6 0.6z" />, ["magenta-lembut", "jambu"]],
  daun: [<path d="M1 11C0.6 5 4.4 1 11 1c0.4 6.4-3.4 10.2-8.4 9.4L1 12z" />, ["hias-hijau", "logo-a"]],
};
const TEGAK = new Set(["sabit", "pelita", "diya"]); // bergoyang sahaja, tidak terbalik
// kedudukan (% dari kiri), saiz (rem), tempoh dan tundaan (saat), hanyutan ke sisi (rem)
const ZARAH = [[86, 1.4, 11, -1, -2.5], [70, 1, 13, -3, -1.5], [93, 1.1, 12, -6, -3], [57, 0.9, 15, -8, -1], [78, 1.2, 14, -10, -2], [42, 0.8, 16, -5, 1.5], [90, 0.8, 10, -8.5, -4], [64, 1.3, 17, -13, 1]];

// Skrin utama membuang latar kotak taip semasa salji, supaya salji nampak mendarat di atasnya.
export const useBersalji = () => usePaparan().hiasan !== "mati" && bentuk(musim())[0] === "salji";

export function Hiasan({ berhenti }) {
  const { hiasan, salji } = usePaparan();
  if (hiasan === "mati") return null;
  const jenis = bentuk(musim());
  if (jenis[0] === "salji") return <Salji key={salji} sentiasa={salji === "sentiasa"} berhenti={berhenti} />;
  return (
    <>
      <div aria-hidden="true" data-hiasan={jenis[0]} className={"hiasan motion-reduce:hidden pointer-events-none absolute inset-x-0 top-12 h-[30dvh] overflow-hidden transition-opacity duration-700 " + (berhenti ? "berhenti opacity-0" : "")}>
        {ZARAH.map(([kiri, saiz, tempoh, tunda, hanyut], i) => {
          const nama = jenis[i % jenis.length];
          const [isi, warna] = LUKIS[nama];
          return (
            <svg key={i} viewBox="0 0 12 12" fill="currentColor" className="absolute top-0 animate-jatuh"
              style={{ left: `${kiri}%`, width: `${saiz}rem`, height: `${saiz}rem`, color: `var(--color-${warna[Math.floor(i / jenis.length) % warna.length]})`, "--pusing": TEGAK.has(nama) ? "16deg" : "200deg", "--hanyut": `${hanyut}rem`, animationDuration: `${tempoh}s`, animationDelay: `${tunda}s` }}>{isi}</svg>
          );
        })}
      </div>
      {/* telefon yang meminta kurang gerakan: tiga bintang diam seperti dahulu */}
      <div className="hidden motion-reduce:block"><Kilauan letak={["top-16 left-[84%]", "top-22 left-[92%]", "top-25 left-[86%]"]} /></div>
    </>
  );
}
