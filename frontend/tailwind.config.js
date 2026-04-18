export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        afri: '#111827',
        gold: '#fbbf24',
        emerald: '#10b981',
        sunset: '#f97316',
        maroon: '#7c2d12',
        coral: '#f43f5e',
        // African-inspired palette
        'sahara-gold': '#d4af37',
        'savanna-green': '#2d5016',
        'nile-blue': '#1e40af',
        'desert-sand': '#f4e4bc',
        'ebony': '#2c1810',
        'kente-red': '#dc2626',
        'ashanti-gold': '#ffd700',
        'zulu-blue': '#1e3a8a',
        'masai-orange': '#ea580c',
        'congo-purple': '#7c3aed',
      },
      boxShadow: {
        glass: '0 24px 80px rgba(15, 23, 42, 0.18)',
        'glass-hover': '0 32px 100px rgba(15, 23, 42, 0.25)',
        'glow-gold': '0 0 20px rgba(251, 191, 36, 0.3)',
        'glow-emerald': '0 0 20px rgba(16, 185, 129, 0.3)',
      },
      backgroundImage: {
        'afri-gradient': 'radial-gradient(circle at top left, rgba(251, 191, 36, 0.16), transparent 25%), radial-gradient(circle at bottom right, rgba(16, 185, 129, 0.12), transparent 25%)',
        'kente-pattern': 'repeating-linear-gradient(45deg, rgba(251, 191, 36, 0.1) 0px, rgba(251, 191, 36, 0.1) 10px, rgba(16, 185, 129, 0.1) 10px, rgba(16, 185, 129, 0.1) 20px)',
        'african-texture': 'radial-gradient(circle at 25% 25%, rgba(251, 191, 36, 0.08) 2px, transparent 2px), radial-gradient(circle at 75% 75%, rgba(16, 185, 129, 0.08) 2px, transparent 2px)',
      },
      animation: {
        'fade-in-up': 'fadeInUp 0.6s ease-out',
        'pulse-glow': 'pulse-glow 2s infinite',
        'shimmer': 'shimmer 2s infinite',
        'spin-slow': 'spin 3s linear infinite',
      },
      keyframes: {
        fadeInUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'pulse-glow': {
          '0%, 100%': { boxShadow: '0 0 20px rgba(251, 191, 36, 0.3)' },
          '50%': { boxShadow: '0 0 30px rgba(251, 191, 36, 0.5)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
      fontFamily: {
        'inter': ['Inter', 'sans-serif'],
        'display': ['Inter', 'system-ui', 'sans-serif'],
      },
      spacing: {
        '18': '4.5rem',
        '88': '22rem',
        '112': '28rem',
        '128': '32rem',
      },
      borderRadius: {
        '4xl': '2rem',
        '5xl': '2.5rem',
      },
    },
  },
  plugins: [],
};
