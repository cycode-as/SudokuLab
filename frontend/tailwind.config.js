/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  safelist: [
    // Ensure all custom color utilities are always generated
    'bg-amber', 'bg-amber-light', 'bg-amber-dark',
    'bg-teal',  'bg-teal-light',  'bg-teal-dark',
    'bg-coral', 'bg-coral-light', 'bg-coral-dark',
    'bg-canvas', 'bg-ink', 'bg-muted',
    'text-amber', 'text-amber-dark',
    'text-teal',  'text-teal-dark',
    'text-coral', 'text-coral-dark',
    'text-ink', 'text-muted',
    'border-amber', 'border-teal', 'border-coral',
    'shadow-card', 'shadow-card-hover',
    // Opacity variants used in STEP_HIGHLIGHT and JSX
    'bg-teal/20', 'bg-teal/30', 'bg-teal/40',
    'bg-amber/10', 'bg-amber/20', 'bg-amber/50', 'bg-amber/60',
    'bg-coral/10', 'bg-coral/50',
    'border-teal/30', 'border-amber/40', 'border-coral/20', 'border-coral/30',
    'text-teal-dark', 'text-coral',
  ],
  theme: {
    extend: {
      colors: {
        amber:         '#F5B800',
        'amber-light': '#FFD84D',
        'amber-dark':  '#D49E00',
        teal:          '#4ECDC4',
        'teal-light':  '#7EDBD4',
        'teal-dark':   '#32B5AC',
        coral:         '#E8503A',
        'coral-light': '#EF7A68',
        'coral-dark':  '#C73D29',
        canvas:        '#B8D8D8',
        ink:           '#1A1A2E',
        muted:         '#6B7280',
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card:        '0 4px 16px rgba(0,0,0,0.08)',
        'card-hover':'0 8px 24px rgba(0,0,0,0.13)',
      },
    },
  },
  plugins: [],
}
