import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  optimizeDeps: { include: ["vosk-browser"] },
  clearScreen: false,
  build: { rollupOptions: { input: ["index.html", "orb.html"] } },
  server: {
    port: 1420,
    strictPort: true,
  },
});
