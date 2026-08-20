import { describe, it, expect, beforeEach } from 'vitest';
import { fireEvent, screen, within } from '@testing-library/react';
import { AppShell } from '../../src/shell/AppShell';
import { NAV_ITEMS } from '../../src/shell/routes';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { setMediaQueryMatches, resetMediaQueries } from '../setup';

describe('AppShell adapts to tablet viewport widths (US3, FR-010)', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
    window.localStorage.clear();
  });

  it('keeps every nav item reachable at tablet width (mobile stacking is CSS-only, no JS layout mode)', async () => {
    setMediaQueryMatches('(max-width: 767px)', true);

    renderWithProviders(<AppShell>content</AppShell>);

    // Scoped to the nav landmark: the shell also renders a skip link, which is a link too.
    const nav = await screen.findByRole('navigation', { name: 'Project navigation' });
    expect(within(nav).getAllByRole('link')).toHaveLength(NAV_ITEMS.length);
  });

  it('keeps every nav item reachable at desktop width', async () => {
    setMediaQueryMatches('(max-width: 767px)', false);

    renderWithProviders(<AppShell>content</AppShell>);

    const nav = await screen.findByRole('navigation', { name: 'Project navigation' });
    expect(within(nav).getAllByRole('link')).toHaveLength(NAV_ITEMS.length);
  });
});

describe('Sidebar collapse (redesign phase 5) is a manual, persisted user choice', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
    window.localStorage.clear();
  });

  it('starts expanded and toggles to collapsed on click, persisting the choice', async () => {
    const { container } = renderWithProviders(<AppShell>content</AppShell>);

    const sidebar = container.querySelector('.shell-sidebar')!;
    expect(sidebar.getAttribute('data-collapsed')).toBe('false');

    const toggle = await screen.findByRole('button', { name: 'Collapse sidebar' });
    fireEvent.click(toggle);

    expect(sidebar.getAttribute('data-collapsed')).toBe('true');
    expect(window.localStorage.getItem('agenith.sidebar_collapsed')).toBe('true');
  });
});
