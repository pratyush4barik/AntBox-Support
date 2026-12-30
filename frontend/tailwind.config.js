/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Semantic surface tokens — values come from CSS variables (index.css)
        base:    'var(--color-base)',
        surface: 'var(--color-surface)',
        overlay: 'var(--color-overlay)',
        border:  'var(--color-border)',
        'text-primary':   'var(--color-text-1)',
        'text-secondary': 'var(--color-text-2)',
        'text-muted':     'var(--color-text-3)',
        // Accent — orange, stays the same in both themes
        accent: {
          DEFAULT: '#f97316',
          dim:     'var(--color-accent-dim)',
          subtle:  'var(--color-accent-subtle)',
        },
        // Status
        ok:   '#22c55e',
        warn: '#eab308',
        err:  '#ef4444',
        info: '#3b82f6',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      fontSize: {
        '2xs': ['0.65rem', { lineHeight: '1rem' }],
      },
    },
  },
  plugins: [],
}
