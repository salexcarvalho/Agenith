import { describe, it, expect, beforeEach } from 'vitest';
import userEvent from '@testing-library/user-event';
import { AppShell } from '../../src/shell/AppShell';
import { NAV_ITEMS } from '../../src/shell/routes';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { resetMediaQueries, setMediaQueryMatches } from '../setup';

describe('AppShell is fully keyboard-navigable in visual order (US3, FR-012)', () => {
  beforeEach(() => {
    resetMediaQueries();
    setMediaQueryMatches('(max-width: 767px)', false);
    mockUnauthenticatedFetch();
  });

  it('tabs through the language switcher, theme switcher, then every sidebar nav item in order', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    // A native radio group (shared `name`) is a single tab stop — Tab lands on the checked
    // radio, and arrow keys (not Tab) move between its siblings. So the sequence is: the
    // language <select>, one <input type="radio">, then every sidebar nav <a> in order.
    const expectedTags = ['SELECT', 'INPUT', ...NAV_ITEMS.map(() => 'A')];

    for (const tag of expectedTags) {
      await user.tab();
      const active = document.activeElement as HTMLElement;
      expect(active.tagName).toBe(tag);
    }
  });
});
