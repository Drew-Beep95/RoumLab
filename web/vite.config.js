import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Pelayar yang disokong (Faz 2026-12-24): iPhone 8 ke atas dengan iOS 16.4, dan Android dengan Chrome 111 ke atas.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    target: ["safari16.4", "ios16.4", "chrome111", "firefox128"],
    assetsInlineLimit: 0, // CSP pelayan tidak membenarkan fon dalam data:
    modulePreload: { polyfill: false },
  },
});
