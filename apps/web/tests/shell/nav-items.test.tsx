import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
import { fireEvent } from '@testing-library/react';
import { Sidebar } from '../../src/shell/Sidebar';
import { LanguageSwitcher } from '../../src/i18n/LanguageSwitcher';
import { NAV_ITEMS } from '../../src/shell/routes';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';

describe('AppShell navigation renders all PRD §5 items (US3, FR-010)', () => {
  beforeEach(() => {
    mockUnauthenticatedFetch();
  });

  it('has exactly the 11 PRD §5 navigation entries', () => {
    expect(NAV_ITEMS).toHaveLength(11);
  });

  it('renders every item with its translation-catalog label, not a hardcoded string', () => {
    renderWithProviders(<Sidebar />);

    for (const item of NAV_ITEMS) {
      const label = messages['en-US'][item.labelKey];
      expect(screen.getByText(label)).toBeTruthy();
    }
  });

  it('re-renders nav labels from the catalog when the locale switches', () => {
    renderWithProviders(
      <>
        <LanguageSwitcher />
        <Sidebar />
      </>,
    );

    expect(screen.getByText(messages['en-US'].navSettings)).toBeTruthy();

    fireEvent.change(screen.getByRole('combobox', { name: 'Language' }), {
      target: { value: 'pt-BR' },
    });

    expect(screen.getByText(messages['pt-BR'].navSettings)).toBeTruthy();
  });
});
