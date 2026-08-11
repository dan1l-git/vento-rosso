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
      },
      keyframes: {
        'wind-drift': {
          '0%':   { transform: 'translate(-40%, -12%) scale(1)' },
          '50%':  { transform: 'translate(35%, 12%) scale(1.2)' },
          '100%': { transform: 'translate(-40%, -12%) scale(1)' },
        },
      },
      animation: {
        'wind-drift': 'wind-drift 6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}