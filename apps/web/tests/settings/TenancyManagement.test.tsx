import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { OrganizationsPage } from '../../src/features/tenancy/OrganizationsPage';
import { WorkspacesPage } from '../../src/features/tenancy/WorkspacesPage';
import { renderWithProviders } from '../test-utils';

function mockTenancyFetch() {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/organizations' && method === 'POST') {
      return new Response(JSON.stringify({ id: 'org2', name: JSON.parse(init?.body?.toString() ?? '{}').name }), { status: 200 });
    }
    if (url === '/organizations') {
      return new Response(JSON.stringify([{ id: 'org1', name: 'Acme', role: 'OWNER' }]), { status: 200 });
    }
    if (url.includes('/workspaces?organization_id=')) {
      return new Response(JSON.stringify([{ id: 'w1', organization_id: 'org1', name: 'WS', is_default: true, archived_at: null }]), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('Tenancy screens are separate menus (feature 027)', () => {
  it('OrganizationsPage lists organizations with the caller role', async () => {
    mockTenancyFetch();
    renderWithProviders(<OrganizationsPage />);

    expect(await screen.findByText('Acme')).toBeTruthy();
    // The role travels with the listing, so owner-only surfaces can be gated without a
    // follow-up request per organization.
    expect(screen.getByText('OWNER')).toBeTruthy();
  });

  it('OrganizationsPage creates through the header action, like every other listing', async () => {
    mockTenancyFetch();
    const user = userEvent.setup();
    renderWithProviders(<OrganizationsPage />);

    await screen.findByText('Acme');
    expect(screen.queryByLabelText('Name')).toBeNull();

    await user.click(screen.getByRole('button', { name: 'Create organization' }));
    await user.type(await screen.findByLabelText('Name'), 'New Org');
    await user.click(screen.getAllByRole('button', { name: 'Create organization' }).at(-1)!);

    await waitFor(() => expect(screen.getByText('New Org')).toBeTruthy());
  });

  it('WorkspacesPage lists workspaces scoped to the selected organization', async () => {
    mockTenancyFetch();
    renderWithProviders(<WorkspacesPage />);

    expect(await screen.findByText('WS')).toBeTruthy();
    expect(screen.getByRole('combobox', { name: 'Organization' })).toBeTruthy();
  });
});