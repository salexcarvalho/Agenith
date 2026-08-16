import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { TenancyManagement } from '../../src/features/settings/TenancyManagement';
import { renderWithProviders } from '../test-utils';

function mockTenancyFetch() {
  const activeProjects = [{ id: 'p1', workspace_id: 'w1', name: 'Active Project', visibility: 'PRIVATE', is_member: true, archived_at: null }];
  const archivedProjects = [{ id: 'p2', workspace_id: 'w1', name: 'Old Project', visibility: 'PRIVATE', is_member: true, archived_at: new Date(0).toISOString() }];

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) return new Response(JSON.stringify([]), { status: 200 });
    if (url === '/organizations') return new Response(JSON.stringify([{ id: 'org1', name: 'Acme' }]), { status: 200 });
    if (url.includes('/workspaces?organization_id=')) {
      return new Response(JSON.stringify([{ id: 'w1', organization_id: 'org1', name: 'WS', is_default: true, archived_at: null }]), { status: 200 });
    }
    if (url === '/projects/workspaces/w1/projects') {
      return new Response(JSON.stringify(activeProjects), { status: 200 });
    }
    if (url === '/projects/workspaces/w1/projects?include_archived=true') {
      return new Response(JSON.stringify([...activeProjects, ...archivedProjects]), { status: 200 });
    }
    if (url === '/projects/p2/unarchive' && method === 'POST') {
      archivedProjects.length = 0;
      return new Response(JSON.stringify({ id: 'p2', workspace_id: 'w1', name: 'Old Project', visibility: 'PRIVATE', archived_at: null }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('TenancyManagement archived projects (feature 027)', () => {
  it('shows an archived project distinctly and restores it', async () => {
    mockTenancyFetch();
    const user = userEvent.setup();
    renderWithProviders(<TenancyManagement />);

    await screen.findByText('Old Project');
    await user.click(screen.getByRole('button', { name: 'Restore' }));

    await waitFor(() => expect(screen.getByText('No archived projects.')).toBeTruthy());
  });
});
