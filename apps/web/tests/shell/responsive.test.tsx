import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
import { AppShell } from '../../src/shell/AppShell';
import { NAV_ITEMS } from '../../src/shell/routes';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { setMediaQueryMatches, resetMediaQueries } from '../setup';

describe('AppShell adapts to tablet viewport widths (US3, FR-010)', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
  });

  it('marks the layout compact at tablet width, with every nav item still reachable', async () => {
    setMediaQueryMatches('(max-width: 767px)', true);

    const { container } = renderWithProviders(<AppShell>content</AppShell>);

    expect(container.querySelector('.app-shell')!.getAttribute('data-layout')).toBe('compact');
    expect(await screen.findAllByRole('link')).toHaveLength(NAV_ITEMS.length);
  });

  it('marks the layout expanded at desktop width, with every nav item still reachable', async () => {
    setMediaQueryMatches('(max-width: 767px)', false);

    const { container } = renderWithProviders(<AppShell>content</AppShell>);

    expect(container.querySelector('.app-shell')!.getAttribute('data-layout')).toBe('expanded');
    expect(await screen.findAllByRole('link')).toHaveLength(NAV_ITEMS.length);
  });
});
