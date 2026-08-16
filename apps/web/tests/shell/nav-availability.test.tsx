import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
import { Sidebar } from '../../src/shell/Sidebar';
import { NAV_ITEMS } from '../../src/shell/routes';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';

describe('unavailable nav items show a not-yet-available indicator (US3, FR-011)', () => {
  beforeEach(() => {
    mockUnauthenticatedFetch();
  });

  it('renders a real link (not a broken link) with a visible indicator for unimplemented features', () => {
    renderWithProviders(<Sidebar />);

    // Feature 023 closed every remaining gap (Boards/Tasks/Files/Integrations/Settings all
    // shipped a real screen) — zero items are currently unavailable. The loop below still
    // guards the rendering mechanism itself: if a future item is ever marked unavailable
    // again, it must render with a real link and a badge, not silently.
    const unavailable = NAV_ITEMS.filter((item) => !item.available);

    for (const item of unavailable) {
      const label = messages['en-US'][item.labelKey];
      const link = screen.getByText(label).closest('a');
      expect(link).toBeTruthy();
      expect(link!.getAttribute('href')).toBe(item.path);

      const badge = link!.querySelector('.shell-nav-badge');
      expect(badge).toBeTruthy();
      expect(badge!.textContent).toBe(messages['en-US'].notYetAvailable);
    }
  });

  it('does not show the not-yet-available badge for shipped items', () => {
    renderWithProviders(<Sidebar />);

    const available = NAV_ITEMS.filter((item) => item.available);
    expect(available.length).toBeGreaterThan(0);

    for (const item of available) {
      const label = messages['en-US'][item.labelKey];
      const link = screen.getByText(label).closest('a');
      expect(link!.querySelector('.shell-nav-badge')).toBeNull();
    }
  });
});
