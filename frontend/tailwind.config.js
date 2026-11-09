/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "galala-blue": "#223A6B",
        "galala-green": "#16704B",
        "galala-accent": "#19BE55",
        "galala-grey": "#747982",
        "galala-light": "#F4F6F8",
        "galala-input": "#F7FBF7",
      },
      fontFamily: {
        display: ["'Bree Serif'", "serif"],
        sans: ["'Source Sans 3'", "sans-serif"],
        arabic: ["'Cairo'", "sans-serif"],
      },
      boxShadow: {
        panel: "0 22px 60px rgba(34, 58, 107, 0.10)",
      },
    },
  },
  plugins: [],
};
