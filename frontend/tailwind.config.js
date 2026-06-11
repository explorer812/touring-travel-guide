/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        "meituan-yellow": "#FFC400",
        "meituan-yellow-dark": "#E6BC00",
        "cream-gray": "#F7F6F3",
        "navy": "#0A1128",
      },
      borderRadius: {
        "4xl": "2rem",
      },
      fontFamily: {
        sans: [
          '"PingFang SC"',
          '"SF Pro Display"',
          '"Helvetica Neue"',
          "system-ui",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};
