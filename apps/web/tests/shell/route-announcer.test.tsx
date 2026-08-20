import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, beforeEach } from 'vitest';
import { AppShell } from '../../src/shell/AppShell';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { resetMediaQueries, setMediaQueryMatches } from '../setup';

/** A full page load makes a screen reader read the new document; a SPA route change replaces
 *  the content silently. These cover the announcement that stands in for it. */
describe('Client-side navigation is announced (WCAG 2.4.2 / SPA silence)', () => {
  beforeEach(() => {
    resetMediaQueries();
    setMediaQueryMatches('(max-width: 767px)', false);
    mockUnauthenticatedFetch();
    document.title = 'Agenith';
  });

  it('names the destination in a polite live region after navigating', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    await user.click(screen.getByRole('link', { name: 'Boards' }));

    await waitFor(() => {
      const live = document.querySelector('[aria-live="polite"]');
      expect(live?.textContent).toBe('Boards');
    });
  });

  it('distinguishes a record from its section, so a detail page is not announced as the list', async () => {
    renderWithProviders(<AppShell>content</AppShell>, { route: '/tasks/abc-123' });

    await waitFor(() =>
      expect(document.querySelector('[aria-live="polite"]')?.textContent).toBe('Tasks — details'),
    );
    expect(document.title).toBe('Tasks — details · Agenith');
  });

  it('announces the bare section when the route is the section itself', async () => {
    renderWithProviders(<AppShell>content</AppShell>, { route: '/tasks' });

    await waitFor(() => expect(document.querySelector('[aria-live="polite"]')?.textContent).toBe('Tasks'));
  });

  it('matches the longest route, so /ai-usage is not announced as another section', async () => {
    renderWithProviders(<AppShell>content</AppShell>, { route: '/ai-usage' });

    await waitFor(() => expect(document.querySelector('[aria-live="polite"]')?.textContent).toBe('AI usage & cost'));
  });

  it('keeps the document title in step with the route, not stuck on the app name', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppShell>content</AppShell>);

    await user.click(screen.getByRole('link', { name: 'Approvals' }));

    await waitFor(() => expect(document.title).toBe('Approvals · Agenith'));
  });
});
