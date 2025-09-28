import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#fff7f3',
          100: '#ffe7de',
          200: '#ffd0bf',
          300: '#ffb199',
          400: '#ff8a66',
          500: '#ff7043',
          600: '#f95a2c',
          700: '#db4114',
          800: '#a9330f',
          900: '#7a260b',
        },
      },
      borderRadius: {
        'xl': '1rem',
        '2xl': '1.25rem',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'soft': '0 2px 15px -3px rgba(0, 0, 0, 0.07), 0 10px 20px -2px rgba(0, 0, 0, 0.04)',
        'warm': '0 4px 20px -2px rgba(255, 112, 67, 0.15)',
      },
    },
  },
  plugins: [],
};
export default config;
