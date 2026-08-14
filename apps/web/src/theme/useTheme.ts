import { useEffect, useState } from 'react';

export type ThemeMode = 'light' | 'dark' | 'system';

function getSystemTheme(): 'light' | 'dark' {
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function getEffectiveTheme(mode: ThemeMode): 'light' | 'dark' {
  if (mode === 'system') {
    return getSystemTheme();
  }
  return mode;
}

export function useTheme() {
  const [mode, setMode] = useState<ThemeMode>('system');
  const [effectiveTheme, setEffectiveTheme] = useState<'light' | 'dark'>(getSystemTheme());

  // Track system preference changes
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');

    const handleChange = () => {
      if (mode === 'system') {
        const newTheme = getSystemTheme();
        setEffectiveTheme(newTheme);
      }
    };

    // Modern browsers support addEventListener on MediaQueryList
    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener('change', handleChange);
      return () => mediaQuery.removeEventListener('change', handleChange);
    }

    // Fallback for older browsers
    mediaQuery.addListener(handleChange);
    return () => mediaQuery.removeListener(handleChange);
  }, [mode]);

  // Update effective theme when mode changes
  useEffect(() => {
    setEffectiveTheme(getEffectiveTheme(mode));
  }, [mode]);

  // Apply theme to DOM
  useEffect(() => {
    if (mode === 'system') {
      document.documentElement.removeAttribute('data-theme');
    } else {
      document.documentElement.dataset.theme = mode;
    }
  }, [mode]);

  return {
    mode,
    setMode,
    effectiveTheme,
    // Legacy property for backward compatibility
    get dark() {
      return effectiveTheme === 'dark';
    },
    toggle: () => setMode((v) => (v === 'light' ? 'dark' : 'light')),
  };
}
