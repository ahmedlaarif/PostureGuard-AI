/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
      },
      colors: {
        clinical: {
          blue: '#007AFF',
          green: '#34C759',
          red: '#FF3B30',
          amber: '#FF9500',
          bg: '#F2F2F7',
          surface: '#FFFFFF',
          text: '#1C1C1E',
          muted: '#8E8E93',
          border: '#E5E5EA',
        },
      },
      borderRadius: {
        card: '16px',
      },
      boxShadow: {
        card: '0 2px 8px rgba(0, 0, 0, 0.08)',
      },
    },
  },
  plugins: [],
};
