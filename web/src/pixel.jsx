// Ikon pixel robot (Faz 2026-12-27): dilukis sendiri, satu aksara satu petak. Warnanya pemboleh ubah --px-* dalam styles.css, jadi ia ikut tema.
// Untuk folder projek, fail PDF dan teks, serta robot profil. Butang kecil kekal ikon garis (ikon.jsx).
const LUKISAN = {
  folder: [
    "................",
    ".aaaaa..........",
    ".aaaaaa.........",
    ".bbbbbbbbbbbbbb.",
    ".aaaaaaaaaaaaaa.",
    ".aaaaaaaaaaaaaa.",
    ".aavvvvvvvvvvaa.",
    ".aavveevveevvaa.",
    ".aavveevveevvaa.",
    ".aavvvvvvvvvvaa.",
    ".aaaaaaaaaaaaaa.",
    ".aaaaaaaaaaaaaa.",
    ".aaaaaaaaaaaaaa.",
    ".bbbbbbbbbbbbbb.",
    "................",
    "................"],
  pdf: [
    "..wwwwwwwws.....",
    "..wwwwwwwwws....",
    "..wwwwwwwwwws...",
    "..wwwwwwwwssss..",
    "..wwkkkkkkkkww..",
    "..wwknnkknnkww..",
    "..wwknnkknnkww..",
    "..wwkkkkkkkkww..",
    "..wwkkkkkkkkww..",
    "..wwwwwwwwwwww..",
    ".mmmmmmmmmmmmmm.",
    ".mlllmllmmlllmm.",
    ".mlmlmlmlmlmmmm.",
    ".mlllmlmlmllmmm.",
    ".mlmmmlmlmlmmmm.",
    ".mlmmmllmmlmmmm.",
    ".mmmmmmmmmmmmmm."],
  teks: [
    "..wwwwwwwws.....",
    "..wwwwwwwwws....",
    "..wwwwwwwwwws...",
    "..wwwwwwwwssss..",
    "..wwkkkkkkkkww..",
    "..wwknnkknnkww..",
    "..wwknnkknnkww..",
    "..wwkkkkkkkkww..",
    "..wwkkkkkkkkww..",
    "..wwwwwwwwwwww..",
    ".aaaaaaaaaaaaaa.",
    ".alllalalalllaa.",
    ".aalaalalaalaaa.",
    ".aalaaalaaalaaa.",
    ".aalaalalaalaaa.",
    ".aalaalalaalaaa.",
    ".aaaaaaaaaaaaaa."],
  robot: [
    ".......pp.......",
    ".......aa.......",
    "...aaaaaaaaaa...",
    "..aaaaaaaaaaaa..",
    "..avvvvvvvvvva..",
    "b.avveevveevva.b",
    "baavveevveevvaab",
    "baavvvvvvvvvvaab",
    "b.avvveeeevvva.b",
    "..avvvvvvvvvva..",
    "..aaaaaaaaaaaa..",
    "...bbbbbbbbbb...",
    ".....aaaaaa.....",
    "...aaaaaaaaaa...",
    "..aaaaappaaaaa..",
    "..bbbbbbbbbbbb.."],
};
const WARNA = { a: "--px-a", b: "--px-b", v: "--px-v", e: "--px-e", p: "--px-e", w: "--px-w", s: "--px-s", k: "--px-k", n: "--px-m", m: "--px-e", l: "--px-v" };

// Petak sewarna yang bersebelahan dicantum menjadi satu, supaya tiada garis halus di antaranya.
const jalur = (baris, y) => [...baris.matchAll(/([a-z])\1*/g)].map((m) => <rect key={y + "-" + m.index} x={m.index} y={y} width={m[0].length} height="1" style={{ fill: `var(${WARNA[m[1]]})` }} />);

export function Pixel({ nama, saiz = 32, warna }) {
  const l = LUKISAN[nama];
  return (
    <svg width={saiz} height={(saiz * l.length) / 16} viewBox={`0 0 16 ${l.length}`} shapeRendering="crispEdges" aria-hidden="true" data-robot={warna} className="shrink-0">
      {l.flatMap(jalur)}
    </svg>
  );
}
