import { createContext, useContext, useEffect, useRef, type ReactNode } from 'react';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useThemeContext } from '../theme/ThemeProvider';
import { updatePreferences } from './api/preferencesClient';
import type { Locale } from '../i18n/messages';
import type { ThemeMode } from '../theme/useTheme';

interface PreferencesContextValue {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  mode: ThemeMode;
  setMode: (mode: ThemeMode) => void;
  isAuthenticated: boolean;
}

const PreferencesContext = createContext<PreferencesContextValue | undefined>(undefined);

/** Owns preference hydration for the whole app.
 *
 *  This used to live in the `usePreferences` hook itself, which meant every consumer ran its
 *  own hydration: `LanguageSwitcher` and `ThemeSwitcher` each issued `GET /users/me/preferences`
 *  and each wrote back into the same shared locale/theme state. Picking a language then raced
 *  the *other* component's in-flight response, which answered with the stored value and silently
 *  reverted the choice. One owner, one request, one writer. */
export function PreferencesProvider({ children }: { children: ReactNode }) {
  const { locale, setLocale } = useLocaleContext();
  const { mode, setMode } = useThemeContext();
  const isAuthenticatedRef = useRef(false);
  /** What the user picked before `GET /users/me/preferences` answered, if anything. The stored
   *  preference must never overwrite an explicit choice — and that choice still has to reach the
   *  server, which `persist*` could not do while `isAuthenticatedRef` was still false. */
  const pendingChoiceRef = useRef<{ locale?: Locale; theme?: ThemeMode } | null>(null);

  // An authenticated user's saved preference takes precedence over the browser/OS default
  // (FR-003, FR-008) — but never over a choice the user has already made.
  useEffect(() => {
    const hydrate = async () => {
      try {
        const response = await fetch('/users/me/preferences', { credentials: 'include' });
        isAuthenticatedRef.current = response.ok;
        if (!response.ok) return;

        const body = await response.json();
        const pending = pendingChoiceRef.current;
        if (pending) {
          updatePreferences(pending).catch((error) => {
            console.error('Failed to persist the preference chosen during hydration:', error);
          });
          return;
        }
        if (body.locale) setLocale(body.locale);
        if (body.theme) setMode(body.theme);
      } catch {
        isAuthenticatedRef.current = false;
      }
    };

    void hydrate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const persistLocale = (newLocale: Locale) => {
    setLocale(newLocale);
    pendingChoiceRef.current = { ...pendingChoiceRef.current, locale: newLocale };
    if (isAuthenticatedRef.current) {
      updatePreferences({ locale: newLocale }).catch((error) => {
        console.error('Failed to persist locale preference:', error);
      });
    }
  };

  const persistTheme = (newMode: ThemeMode) => {
    setMode(newMode);
    pendingChoiceRef.current = { ...pendingChoiceRef.current, theme: newMode };
    if (isAuthenticatedRef.current) {
      updatePreferences({ theme: newMode }).catch((error) => {
        console.error('Failed to persist theme preference:', error);
      });
    }
  };

  return (
    <PreferencesContext.Provider
      value={{
        locale,
        setLocale: persistLocale,
        mode,
        setMode: persistTheme,
        isAuthenticated: isAuthenticatedRef.current,
      }}
    >
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferencesContext(): PreferencesContextValue {
  const context = useContext(PreferencesContext);
  if (!context) {
    throw new Error('usePreferencesContext must be used within a PreferencesProvider');
  }
  return context;
}
