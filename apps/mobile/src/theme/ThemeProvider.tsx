import React, { createContext, useContext, useMemo, useState } from 'react';
import { useColorScheme } from './colorScheme';
import { darkTokens, lightTokens, type ThemeTokens } from './tokens';

export type ThemeMode = 'light' | 'dark' | 'system';

interface ThemeContextValue {
  mode: ThemeMode;
  setMode: (mode: ThemeMode) => void;
  effectiveTheme: 'light' | 'dark';
  tokens: ThemeTokens;
}

const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>('system');
  // react-native's useColorScheme subscribes to OS theme-change events (Appearance API under the
  // hood) — "system" preference reflects an OS change live, with no app restart (Edge Cases).
  const systemScheme = useColorScheme();

  const effectiveTheme: 'light' | 'dark' = mode === 'system' ? (systemScheme === 'dark' ? 'dark' : 'light') : mode;

  const value = useMemo<ThemeContextValue>(
    () => ({
      mode,
      setMode,
      effectiveTheme,
      tokens: effectiveTheme === 'dark' ? darkTokens : lightTokens,
    }),
    [mode, effectiveTheme],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useAppTheme(): ThemeContextValue {
  const context = useContext(ThemeContext);
  if (!context) throw new Error('useAppTheme must be used within a ThemeProvider');
  return context;
}
