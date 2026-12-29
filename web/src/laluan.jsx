import { useEffect, useState } from "react";

// Penghala kecil: alamat pelayar ialah keadaan. `keadaan` hanya dalam ingatan (contoh soalan pertama), tidak pernah dalam alamat.
let ingatan = null;
const pendengar = new Set();
const siar = () => pendengar.forEach((f) => f());

export function pergi(laluan, { ganti = false, keadaan = null } = {}) {
  ingatan = keadaan;
  window.history[ganti ? "replaceState" : "pushState"]({ dalam: !ganti || Boolean(window.history.state?.dalam) }, "", laluan);
  window.scrollTo(0, 0);
  siar();
}

export function kembali(lalai = "/") {
  if (window.history.state?.dalam) window.history.back();
  else pergi(lalai, { ganti: true });
}

export function ambilKeadaan() {
  const k = ingatan;
  ingatan = null;
  return k;
}

export function useLaluan() {
  const [laluan, setLaluan] = useState(window.location.pathname);
  useEffect(() => {
    const kemas = () => setLaluan(window.location.pathname);
    pendengar.add(kemas);
    window.addEventListener("popstate", kemas);
    return () => {
      pendengar.delete(kemas);
      window.removeEventListener("popstate", kemas);
    };
  }, []);
  return laluan;
}

export function Pautan({ ke, children, ...lain }) {
  return (
    <a
      href={ke}
      onClick={(e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
        e.preventDefault();
        pergi(ke);
      }}
      {...lain}
    >
      {children}
    </a>
  );
}
