/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f9f8f5",
        ink: "#1c1917",
        hydro: {
          50: "#f4f6f9",
          100: "#e6ebf2",
          200: "#cbd5e1",
          300: "#9fb1c6",
          400: "#6d86a3",
          500: "#476484",
          600: "#2e4b6c",
          700: "#1f3a56",
          800: "#172c42",
          900: "#101f30",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
        serif: [
          "Charter",
          "Bitstream Charter",
          "Iowan Old Style",
          "Georgia",
          "Cambria",
          "Times New Roman",
          "serif",
        ],
        mono: [
          "IBM Plex Mono",
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};
