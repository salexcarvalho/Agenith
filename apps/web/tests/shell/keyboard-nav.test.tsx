import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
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

  it('offers the skip link as the very first tab stop (WCAG 2.4.1)', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    await user.tab();

    const active = document.activeElement as HTMLElement;
    expect(active.tagName).toBe('A');
    expect(active.getAttribute('href')).toBe('#app-shell-main');
    expect(active.textContent).toBe('Skip to main content');
  });

  it('moves focus to the content without leaving its fragment in the URL', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    const before = window.location.hash;
    await user.tab();
    await user.keyboard('{Enter}');

    expect(document.activeElement?.id).toBe('app-shell-main');
    // A written fragment rides along into every later route and into shared links.
    expect(window.location.hash).toBe(before);
  });

  it('tabs through the skip link, language switcher, theme switcher, then every sidebar nav item in order', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    // A native radio group (shared `name`) is a single tab stop — Tab lands on the checked
    // radio, and arrow keys (not Tab) move between its siblings. So the sequence is: the skip
    // link, the language <select>, one <input type="radio">, then every sidebar nav <a>.
    const expectedTags = ['A', 'SELECT', 'INPUT', ...NAV_ITEMS.map(() => 'A')];

    for (const tag of expectedTags) {
      await user.tab();
      const active = document.activeElement as HTMLElement;
      expect(active.tagName).toBe(tag);
    }
  });

  it('names every sidebar section group so the nav is not one flat list of 17 destinations', () => {
    renderWithProviders(<AppShell>content</AppShell>);

    // The group names live on <ul aria-labelledby>, not inside role="separator" (whose text is
    // never exposed as an accessible name).
    for (const name of ['Plan & build', 'Automate', 'Team & connections']) {
      expect(screen.getByRole('list', { name })).toBeTruthy();
    }
  });

  it('keeps the nav out of the heading outline, so the page h1 comes first', () => {
    renderWithProviders(
      <AppShell>
        <h1>Approvals</h1>
      </AppShell>,
    );

    // The group labels name their lists via aria-labelledby, which resolves from any element.
    // As headings they preceded the page title and inverted every screen's outline.
    const headings = screen.getAllByRole('heading');
    expect(headings).toHaveLength(1);
    expect(headings[0].tagName).toBe('H1');
    expect(headings[0].textContent).toBe('Approvals');
  });
});
