import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, beforeEach } from 'vitest';
import { SettingsPage } from '../../src/features/settings/SettingsPage';
import { mockAiFetch } from '../ai/mockAiFetch';
import { renderWithProviders } from '../test-utils';

/**
 * Settings is scoped configuration, not a leftovers drawer. Organization-level AI credentials,
 * the model catalog and pricing used to live on the AI screen; they are settings and now sit
 * under the Organization tab, with workspace-scoped overrides under Workspace & project.
 */
function mockSettingsFetch(options: { organizationOk?: boolean } = {}) {
  const { organizationOk = true } = options;
  // The AI panels moved here from the AI screen, so this screen now needs that screen's mock.
  mockAiFetch();
  const aiFetch = global.fetch;

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: 'p1', name: 'Proj', workspace_id: 'w1', visibility: 'PRIVATE' }]),
        { status: 200 },
      );
    }
    if (url === '/workspaces/w1') {
      return organizationOk
        ? new Response(JSON.stringify({ id: 'w1', organization_id: 'org1' }), { status: 200 })
        : new Response(JSON.stringify({}), { status: 403 });
    }
    if (url.startsWith('/users/me')) {
      return new Response(JSON.stringify({ id: 'u1', email: 'a@b.c', display_name: null, avatar_url: null }), {
        status: 200,
      });
    }
    return aiFetch(input, init);
  }) as typeof fetch;
}

function renderSettings(route = '/settings') {
  return renderWithProviders(<SettingsPage />, { route });
}

describe('SettingsPage', () => {
  beforeEach(() => mockSettingsFetch());

  it('groups settings by the scope they apply to', () => {
    renderSettings();

    const tablist = screen.getByRole('tablist', { name: 'Settings sections' });
    expect(within(tablist).getByRole('tab', { name: 'Account' })).toBeTruthy();
    expect(within(tablist).getByRole('tab', { name: 'Organization' })).toBeTruthy();
    expect(within(tablist).getByRole('tab', { name: 'Workspace & project' })).toBeTruthy();
  });

  it('opens on the Account section by default', () => {
    renderSettings();
    expect(screen.getByRole('tab', { name: 'Account' }).getAttribute('aria-selected')).toBe('true');
  });

  it('deep-links to a section through the query string', () => {
    renderSettings('/settings?tab=organization');
    expect(screen.getByRole('tab', { name: 'Organization' }).getAttribute('aria-selected')).toBe('true');
  });

  it('falls back to Account for an unknown section', () => {
    renderSettings('/settings?tab=nonsense');
    expect(screen.getByRole('tab', { name: 'Account' }).getAttribute('aria-selected')).toBe('true');
  });

  it('shows the organization AI settings that used to live on the AI screen', async () => {
    const user = userEvent.setup();
    renderSettings();

    await user.click(screen.getByRole('tab', { name: 'Organization' }));

    expect(await screen.findByText('AI Providers')).toBeTruthy();
    expect(screen.getByText('Model Catalog')).toBeTruthy();
  });

  it('explains who to ask instead of failing when the organization is out of reach', async () => {
    mockSettingsFetch({ organizationOk: false });
    const user = userEvent.setup();
    renderSettings();

    await user.click(screen.getByRole('tab', { name: 'Organization' }));

    expect(
      await screen.findByText(
        'Only an organization owner or admin can change these settings. Ask one of them for access.',
      ),
    ).toBeTruthy();
  });
});
