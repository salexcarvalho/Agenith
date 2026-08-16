import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Topbar } from '../../src/shell/Topbar';
import { renderWithProviders } from '../test-utils';

function mockTopbarFetch(profile: { display_name: string | null; email: string; avatar_url: string | null }) {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.includes('/projects/switcher')) {
      return new Response(JSON.stringify([]), { status: 200 });
    }
    if (url.includes('/users/me')) {
      return new Response(JSON.stringify({ id: 'u1', ...profile }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('Topbar shows the signed-in user next to Log out (feature 023 — was previously absent)', () => {
  it('shows the display name and links to Settings', async () => {
    mockTopbarFetch({ display_name: 'Ada Lovelace', email: 'ada@example.com', avatar_url: null });
    renderWithProviders(<Topbar onLogout={() => {}} />);

    const link = await screen.findByRole('link', { name: /Ada Lovelace/ });
    expect(link.getAttribute('href')).toBe('/settings');
  });

  it('falls back to email when no display name is set', async () => {
    mockTopbarFetch({ display_name: null, email: 'no-name@example.com', avatar_url: null });
    renderWithProviders(<Topbar onLogout={() => {}} />);

    expect(await screen.findByText('no-name@example.com')).toBeTruthy();
  });

  it('shows an initial fallback (not a broken image) when there is no avatar', async () => {
    mockTopbarFetch({ display_name: 'Ada Lovelace', email: 'ada@example.com', avatar_url: null });
    renderWithProviders(<Topbar onLogout={() => {}} />);

    await screen.findByText('Ada Lovelace');
    expect(screen.getByText('A')).toBeTruthy();
    expect(screen.queryByRole('img')).toBeNull();
  });
});
