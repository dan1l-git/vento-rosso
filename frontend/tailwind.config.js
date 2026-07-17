/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        rosso: {
          500: '#dc3545', // Головний червоний
          600: '#b02a37', // Темніший для hover-ефектів
          900: '#4a0b12', // Глибокий темний
        },
        dark: '#121212', // Основний темний фон
      }
    },
  },
  plugins: [],
}