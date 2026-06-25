/** @type {import('tailwindcss').Config} */

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    container: {
      center: true,
    },
    extend: {
      colors: {
        sand: {
          50: "#FAF7F2",
          100: "#F5F0E8",
          200: "#E8DFD0",
          300: "#D6C9B0",
          400: "#C0AE8E",
        },
        forest: {
          50: "#E8EDEB",
          100: "#C5D0CC",
          200: "#7D9B8A",
          300: "#4A6B5B",
          400: "#2D4A3E",
          500: "#1F352B",
        },
        clay: {
          100: "#F0D5CC",
          200: "#E5B39F",
          300: "#D4765C",
          400: "#B85C42",
        },
        sage: {
          100: "#DCE5D9",
          200: "#B8CCA6",
          300: "#7D9B76",
          400: "#5A7A54",
        },
        mist: {
          100: "#D6DFE4",
          200: "#ADBFCB",
          300: "#8BA4B3",
          400: "#6A8999",
        },
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        body: ["Manrope", "system-ui", "sans-serif"],
      },
      boxShadow: {
        "soft": "0 2px 8px rgba(45, 74, 62, 0.06)",
        "soft-lg": "0 8px 24px rgba(45, 74, 62, 0.08)",
        "soft-xl": "0 12px 32px rgba(45, 74, 62, 0.1)",
      },
      borderRadius: {
        "xl": "16px",
        "2xl": "20px",
        "3xl": "28px",
      },
      animation: {
        "fade-in": "fadeIn 0.4s ease-out",
        "slide-up": "slideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1)",
        "scale-in": "scaleIn 0.3s cubic-bezier(0.16, 1, 0.3, 1)",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        scaleIn: {
          "0%": { opacity: "0", transform: "scale(0.95)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
      },
    },
  },
  plugins: [],
};
