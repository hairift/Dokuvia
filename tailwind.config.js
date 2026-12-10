/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templat/**/*.html',
    './aplikasi/**/*.py',
    './aset_statis/js/*.js',
  ],
  theme: {
    extend: {
      colors: {
        latar: 'var(--latar)',
        'latar-lembut': 'var(--latar-lembut)',
        permukaan: 'var(--permukaan)',
        'permukaan-redup': 'var(--permukaan-redup)',
        'permukaan-tinggi': 'var(--permukaan-tinggi)',
        teks: 'var(--teks)',
        'teks-redup': 'var(--teks-redup)',
        'teks-lemah': 'var(--teks-lemah)',
        garis: 'var(--garis)',
        'garis-kuat': 'var(--garis-kuat)',
        aksen: 'var(--aksen)',
        'aksen-kuat': 'var(--aksen-kuat)',
        'aksen-lembut': 'var(--aksen-lembut)',
        ungu: 'var(--ungu)',
        'ungu-lembut': 'var(--ungu-lembut)',
        sukses: 'var(--sukses)',
        'sukses-lembut': 'var(--sukses-lembut)',
        peringatan: 'var(--peringatan)',
        'peringatan-lembut': 'var(--peringatan-lembut)',
        bahaya: 'var(--bahaya)',
        'bahaya-lembut': 'var(--bahaya-lembut)',
      },
      fontFamily: {
        sans: ['var(--font-sans)'],
        mono: ['var(--font-mono)'],
      },
      borderRadius: {
        lg: '0.625rem',
        xl: '0.875rem',
        '2xl': '1.125rem',
        '3xl': '1.5rem',
      },
      boxShadow: {
        halus: '0 1px 2px 0 rgb(15 23 42 / 0.04), 0 1px 3px 0 rgb(15 23 42 / 0.06)',
        kartu: '0 1px 2px 0 rgb(15 23 42 / 0.04), 0 8px 24px -12px rgb(15 23 42 / 0.12)',
        naik: '0 2px 4px -2px rgb(15 23 42 / 0.08), 0 12px 32px -12px rgb(15 23 42 / 0.18)',
        cincin: '0 0 0 1px rgb(15 23 42 / 0.06)',
      },
      maxWidth: {
        baca: '72ch',
        layar: '80rem',
      },
      transitionTimingFunction: {
        lembut: 'cubic-bezier(0.22, 1, 0.36, 1)',
      },
      keyframes: {
        'masuk-atas': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'denyut-halus': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.55' },
        },
      },
      animation: {
        'masuk-atas': 'masuk-atas 0.35s cubic-bezier(0.22, 1, 0.36, 1) both',
        'denyut-halus': 'denyut-halus 1.8s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
