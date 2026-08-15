import { describe, it, expect, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { LocaleProvider, useLocaleContext } from '../../src/i18n/LocaleProvider';

function Probe() {
  const { locale } = useLocaleContext();
  return <p data-testid="locale">{locale}</p>;
}

describe('locale default detection (US1, FR-003)', () => {
  const originalLanguage = window.navigator.language;

  afterEach(() => {
    Object.defineProperty(window.navigator, 'language', {
      value: originalLanguage,
      configurable: true,
    });
  });

  it('detects a supported browser locale on first load', () => {
    Object.defineProperty(window.navigator, 'language', { value: 'pt-BR', configurable: true });

    render(
      <LocaleProvider>
        <Probe />
      </LocaleProvider>,
    );

    expect(screen.getByTestId('locale').textContent).toBe('pt-BR');
  });

  it('falls back to the default locale when the browser language is unsupported', () => {
    Object.defineProperty(window.navigator, 'language', { value: 'fr-FR', configurable: true });

    render(
      <LocaleProvider>
        <Probe />
      </LocaleProvider>,
    );

    expect(screen.getByTestId('locale').textContent).toBe('en-US');
  });
});
