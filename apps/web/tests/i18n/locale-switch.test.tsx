import { describe, it, expect, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { LanguageSwitcher } from '../../src/i18n/LanguageSwitcher';
import { useLocaleContext } from '../../src/i18n/LocaleProvider';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';

function Probe() {
  const { t } = useLocaleContext();
  return <p data-testid="probe">{t.subtitle}</p>;
}

describe('locale switch re-renders without unmounting (US1, FR-002)', () => {
  beforeEach(() => {
    mockUnauthenticatedFetch();
  });

  it('updates all consuming text immediately and preserves the component tree', () => {
    renderWithProviders(
      <>
        <LanguageSwitcher />
        <Probe />
      </>,
    );

    const probeBefore = screen.getByTestId('probe');
    expect(probeBefore.textContent).toBe('Project intelligence with humans in control.');

    fireEvent.change(screen.getByRole('combobox', { name: 'Language' }), {
      target: { value: 'pt-BR' },
    });

    const probeAfter = screen.getByTestId('probe');
    expect(probeAfter).toBe(probeBefore);
    expect(probeAfter.textContent).toBe('Inteligência de projetos com humanos no controle.');
  });
});
