import React from 'react';
import { Text } from 'react-native';
import { useLocale } from '../../src/i18n/LocaleProvider';
import { usePreferencesSync } from '../../src/preferences/usePreferencesSync';
import { useAppTheme } from '../../src/theme/ThemeProvider';

export function PreferencesHarness({ signedIn }: { signedIn: boolean }) {
  usePreferencesSync(signedIn);
  const { t } = useLocale();
  const { mode, effectiveTheme } = useAppTheme();
  return (
    <>
      <Text testID="login-title">{t('loginTitle')}</Text>
      <Text testID="theme-mode">{mode}</Text>
      <Text testID="theme-effective">{effectiveTheme}</Text>
    </>
  );
}
