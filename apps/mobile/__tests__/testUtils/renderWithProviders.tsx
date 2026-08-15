import { render } from '@testing-library/react-native';
import React from 'react';
import { AuthProvider } from '../../src/auth/AuthProvider';
import { LocaleProvider } from '../../src/i18n/LocaleProvider';
import { ThemeProvider } from '../../src/theme/ThemeProvider';

export function renderWithProviders(ui: React.ReactElement) {
  return render(
    <LocaleProvider>
      <ThemeProvider>
        <AuthProvider>{ui}</AuthProvider>
      </ThemeProvider>
    </LocaleProvider>,
  );
}
