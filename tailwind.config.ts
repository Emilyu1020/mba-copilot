import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        columbia: {
          50: '#f4f1ff',
          100: '#ebe5ff',
          200: '#d8ccff',
          300: '#bda7fa',
          400: '#a083ee',
          500: '#8964df',
          600: '#7047cc',
          700: '#5935aa',
          800: '#482c89',
          900: '#3b266d',
        },
      },
    },
  },
  plugins: [],
};

export default config;
