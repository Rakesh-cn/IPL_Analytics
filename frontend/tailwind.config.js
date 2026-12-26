/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: { extend: {
    colors: { pitch: { 50: '#f0fdf4', 500: '#16a34a', 600: '#15803d', 900: '#0b2e1a' }, ink: '#0f172a', gold: '#f59e0b' },
    fontFamily: { sans: ['Inter', 'system-ui', 'Segoe UI', 'sans-serif'], display: ['"Barlow Condensed"', 'Inter', 'sans-serif'] },
  } },
  plugins: [],
}
