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

  // Hydrate from the server on first load: an authenticated user's saved preference
  // (once loaded) takes precedence over the browser/OS default (FR-003, FR-008).
  useEffect(() => {
    const hydrate = async () => {
      try {
        const response = await fetch('/users/me/preferences', {
          credentials: 'include',
        });
        isAuthenticatedRef.current = response.ok;

        if (response.ok) {
          const body = await response.json();
          if (body.locale) setLocale(body.locale);
          if (body.theme) setMode(body.theme);
        }
      } catch {
        isAuthenticatedRef.current = false;
      }
    };

    hydrate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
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
