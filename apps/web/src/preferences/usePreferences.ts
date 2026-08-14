import { useEffect, useRef } from 'react';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useThemeContext } from '../theme/ThemeProvider';
import { updatePreferences } from './api/preferencesClient';

/**
 * Hook that combines locale and theme preference persistence.
 * Automatically persists changes to the backend when authenticated.
 * For unauthenticated users, changes are session-scoped only.
 */
export function usePreferences() {
  const { locale, setLocale } = useLocaleContext();
  const { mode, setMode } = useThemeContext();
  const isAuthenticatedRef = useRef(false);

  // Detect if user is authenticated (simple check - could be extended)
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const response = await fetch('/users/me/preferences', {
          credentials: 'include',
        });
        isAuthenticatedRef.current = response.ok;
      } catch {
        isAuthenticatedRef.current = false;
      }
    };

    checkAuth();
  }, []);

  // Persist locale changes
  const persistLocale = (newLocale: typeof locale) => {
    setLocale(newLocale);

    if (isAuthenticatedRef.current) {
      // Fire-and-forget background persistence
      updatePreferences({ locale: newLocale }).catch((error) => {
        console.error('Failed to persist locale preference:', error);
      });
    }
  };

  // Persist theme mode changes
  const persistTheme = (newMode: typeof mode) => {
    setMode(newMode);

    if (isAuthenticatedRef.current) {
      // Fire-and-forget background persistence
      updatePreferences({ theme: newMode }).catch((error) => {
        console.error('Failed to persist theme preference:', error);
      });
    }
  };

  return {
    locale,
    setLocale: persistLocale,
    mode,
    setMode: persistTheme,
    isAuthenticated: isAuthenticatedRef.current,
  };
}
