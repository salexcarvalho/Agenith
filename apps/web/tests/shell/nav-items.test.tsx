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

  it('has the 10 project entries plus reachable Approvals and Notifications (feature 024)', () => {
    expect(NAV_ITEMS).toHaveLength(17);
  });

  it('has no AI entry and marks Boards/Tasks/Files/Integrations available (feature 023)', () => {
    expect(NAV_ITEMS.find((item) => item.path === '/ai')).toBeUndefined();
    // `/ai-admin` was configuration wearing a report's name. The configuration moved to
    // Settings and Integrations; what is left is a report, so the entry says so.
    expect(NAV_ITEMS.find((item) => item.path === '/ai-admin')).toBeUndefined();
    expect(NAV_ITEMS.find((item) => item.path === '/ai-usage')?.available).toBe(true);
    for (const path of ['/boards', '/tasks', '/files', '/integrations']) {
      expect(NAV_ITEMS.find((item) => item.path === path)?.available).toBe(true);
    }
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
