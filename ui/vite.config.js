import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const backend = process.env.BACKEND_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/api": backend,
      "/images": backend,
      "/docs": backend,
      "/openapi.json": backend,
    },
  },
  test: { environment: "jsdom", setupFiles: "./src/test-setup.js" },
});
