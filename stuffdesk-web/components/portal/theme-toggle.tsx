'use client';

import { useEffect, useState } from 'react';
import { t } from '@/lib/i18n/en';

type Theme = 'light' | 'dark';

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>('light');

  // On mount, pick the initial theme: stored choice > OS preference.
  // Applied to <html> so Tailwind's .dark variant rules fire.
  useEffect(() => {
    const stored = localStorage.getItem('theme') as Theme | null;
    const preferred: Theme = window.matchMedia(
      '(prefers-color-scheme: dark)'
    ).matches
      ? 'dark'
      : 'light';
    const initial = stored ?? preferred;
    setTheme(initial);
    document.documentElement.classList.toggle('dark', initial === 'dark');
  }, []);

  function toggle() {
    const next: Theme = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    document.documentElement.classList.toggle('dark', next === 'dark');
    localStorage.setItem('theme', next);
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={
        theme === 'dark' ? t('nav.theme.light') : t('nav.theme.dark')
      }
      className="rounded border px-3 py-1.5 text-sm hover:bg-muted"
    >
      {theme === 'dark' ? '☀' : '☾'}
    </button>
  );
}