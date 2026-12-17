/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: { extend: { colors: { ink: '#17262f', mist: '#f4f7f8', teal: '#0d8278' }, boxShadow: { card: '0 8px 30px rgba(25, 52, 65, .06)' } } },
  plugins: [],
}
