/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Source Sans 3"', "system-ui", "-apple-system", "sans-serif"],
      },
      colors: {
        canvas: "#F6F7F4",
        surface: "#FFFFFF",
        subtle: "#EEF1EC",
        navy: {
          DEFAULT: "#10233E",
          hover: "#1A355B",
        },
        ink: {
          DEFAULT: "#1A2433",
          secondary: "#526072",
        },
      },
    },
  },
  plugins: [],
};
