import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-nunito)", "system-ui", "sans-serif"],
        display: ["var(--font-fredoka)", "var(--font-nunito)", "system-ui", "sans-serif"],
      },
      colors: {
        cream: "#fff9f5",
        ink: {
          DEFAULT: "#3d3350",
          muted: "#7a6f8f",
        },
        brand: {
          50: "#fff5f3",
          100: "#ffe8e4",
          200: "#ffd4cc",
          300: "#ffb3a6",
          400: "#ff8a78",
          500: "#f56b58",
          600: "#e04f3d",
          700: "#bc3f30",
          800: "#9a372c",
          900: "#803329",
        },
        blossom: {
          50: "#fff5f7",
          100: "#ffe4ea",
          200: "#ffc9d6",
          300: "#ff9eb8",
          400: "#ff6b94",
          500: "#f94d7a",
          600: "#e62e5f",
          700: "#c21f4a",
          800: "#a11d40",
          900: "#881c3b",
        },
        lavender: {
          50: "#f8f6ff",
          100: "#f0ecff",
          200: "#e4dcff",
          300: "#cfc0ff",
          400: "#b49aff",
          500: "#9b75f5",
          600: "#8555e8",
          700: "#7043cc",
          800: "#5c389f",
          900: "#4d327f",
        },
        sky: {
          50: "#f0f9ff",
          100: "#e0f2fe",
          200: "#bae6fd",
          300: "#7dd3fc",
          400: "#38bdf8",
          500: "#0ea5e9",
        },
        mint: {
          50: "#ecfdf5",
          100: "#d1fae5",
          200: "#a7f3d0",
          300: "#6ee7b7",
          400: "#34d399",
          500: "#10b981",
        },
      },
      boxShadow: {
        soft: "0 8px 32px rgba(180, 140, 200, 0.12)",
        chat: "0 4px 20px rgba(200, 120, 140, 0.1)",
        bubble: "0 2px 12px rgba(150, 120, 180, 0.08)",
      },
      borderRadius: {
        "4xl": "2rem",
      },
    },
  },
  plugins: [],
};

export default config;
