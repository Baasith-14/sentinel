/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        obsidian: {
          950: "#070B14",
          900: "#0B1120",
          850: "#0F172A",
          800: "#131C31",
        },
      },
    },
  },
  plugins: [],
};
