import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import postcssAutoprefixer from "autoprefixer";
import tailwindcss from "tailwindcss";

export default defineConfig({
  plugins: [react()],
  css: {
    postcss: {
      plugins: [postcssAutoprefixer, tailwindcss],
    },
  },
});