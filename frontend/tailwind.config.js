/**
 * Tailwind CSS configuration for WinterSafe AI.
 *
 * Custom winter-inspired color palette and responsive breakpoints.
 */

export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        winter: {
          50: "#f0f9ff",
          100: "#e0f4ff",
          200: "#c0e7ff",
          300: "#9ec4ff",
          400: "#70a8ff",
          500: "#4a8cff",
          600: "#2e75d9",
          700: "#1e5ba5",
          800: "#104580",
          900: "#043059",
        },
        aurora: {
          pink: "#ff6b6b",
          orange: "#ff8c42",
          gold: "#ffd93d",
          teal: "#6c5ce7",
          sky: "#11d9bc",
        },
        ice: {
          50: "#f8fcff",
          100: "#e2f4ff",
          200: "#c5e8ff",
          300: "#a8d4ff",
          400: "#8bc0ff",
          500: "#6ebeff",
          600: "#51a8ff",
          700: "#3494ff",
          800: "#1c77e8",
          900: "#0059b3",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      borderRadius: {
        lg: "var(--radius, 0.5rem)",
        md: "var(--radius, 0.375rem)",
        sm: "var(--radius, 0.25rem)",
      },
    },
  },
  plugins: [],
};