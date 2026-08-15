import { useEffect } from 'react';
import { getPreferences } from '../api/client';
import { isSupportedLocale } from '../i18n/messages';
import { useLocale } from '../i18n/LocaleProvider';
import { useAppTheme, type ThemeMode } from '../theme/ThemeProvider';

function isThemeMode(value: string): value is ThemeMode {
  return value === 'light' || value === 'dark' || value === 'system';
}

/**
 * Loads the account's server-side language/theme preference once signed in (FR-008/FR-009),
 * overriding the device-fallback LocaleProvider/ThemeProvider defaulted to pre-auth. Left
 * untouched pre-auth so sign-in screens keep following the device's own settings (FR-010).
 */
export function usePreferencesSync(signedIn: boolean) {
  const { setLocale } = useLocale();
  const { setMode } = useAppTheme();

  useEffect(() => {
    if (!signedIn) return;
    getPreferences().then((preferences) => {
      if (isSupportedLocale(preferences.locale)) setLocale(preferences.locale);
      if (isThemeMode(preferences.theme)) setMode(preferences.theme);
    });
  }, [signedIn, setLocale, setMode]);
}
