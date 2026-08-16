import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MembersList } from '../../src/features/members/MembersList';
import { renderWithProviders } from '../test-utils';

function mockMembersFetch(members: Array<{ user_id: string; email: string; role: string; approver: boolean }>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: 'p1', name: 'P1', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
        { status: 200 },
      );
    }
    if (url.includes('/projects/p1/members')) {
      if (init?.method === 'PATCH') {
        const userId = url.split('/').at(-1)!;
        const changes = JSON.parse(String(init.body));
        const member = members.find((candidate) => candidate.user_id === userId)!;
        Object.assign(member, changes);
        return new Response(JSON.stringify({ project_id: 'p1', ...member }), { status: 200 });
      }
      if (init?.method === 'POST' && url.endsWith('/revoke')) {
        const userId = url.split('/').at(-2)!;
        members.splice(members.findIndex((candidate) => candidate.user_id === userId), 1);
        return new Response(JSON.stringify({ status: 'revoked' }), { status: 200 });
      }
      return new Response(JSON.stringify({ members }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('MembersList shows the real project roster (fixes the empty-forever Members nav item)', () => {
  it('lists each member with email, role and approver badge', async () => {
    mockMembersFetch([
      { user_id: 'u1', email: 'owner@example.com', role: 'PROJECT_MANAGER', approver: true },
      { user_id: 'u2', email: 'editor@example.com', role: 'EDITOR', approver: false },
    ]);

    renderWithProviders(<MembersList />);

    expect(await screen.findByText('owner@example.com')).toBeTruthy();
    expect(screen.getByText('editor@example.com')).toBeTruthy();
    expect(screen.getByText('PROJECT_MANAGER')).toBeTruthy();
    expect(screen.getAllByText('Approver')).toHaveLength(1);
  });

  it('shows the empty state when the project has no members', async () => {
    mockMembersFetch([]);
    renderWithProviders(<MembersList />);
    expect(await screen.findByText('No members yet.')).toBeTruthy();
  });

  it('edits role/approver and removes project access with confirmation', async () => {
    const members = [{ user_id: 'u2', email: 'editor@example.com', role: 'EDITOR', approver: false }];
    mockMembersFetch(members);
    const user = userEvent.setup();
    renderWithProviders(<MembersList />);

    await user.click(await screen.findByRole('button', { name: 'Edit access' }));
    await user.selectOptions(screen.getByLabelText('Role'), 'VIEWER');
    await user.click(screen.getByLabelText('Can approve governed actions'));
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('VIEWER')).toBeTruthy();
    expect(screen.getByText('Approver')).toBeTruthy();

    await user.click(screen.getByRole('button', { name: 'Remove' }));
    expect(screen.getByRole('dialog')).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Remove access' }));
    expect(await screen.findByText('No members yet.')).toBeTruthy();
  });
});

describe('MembersList Organization/Workspace fallback (feature 027, US4)', () => {
  it('reaches Organization member management with zero Projects', async () => {
    global.fetch = (async (input: RequestInfo | URL) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.includes('/projects/switcher')) return new Response(JSON.stringify([]), { status: 200 });
      if (url === '/organizations') {
        return new Response(JSON.stringify([{ id: 'org1', name: 'Acme' }]), { status: 200 });
      }
      if (url.includes('/workspaces?organization_id=org1')) {
        return new Response(JSON.stringify([{ id: 'ws1', organization_id: 'org1', name: 'WS', is_default: true, archived_at: null }]), { status: 200 });
      }
      if (url === '/organizations/org1/members') {
        return new Response(JSON.stringify({ members: [{ user_id: 'u1', email: 'owner@example.com', role: 'OWNER', lifecycle_state: 'active', lifecycle_changed_at: null }] }), { status: 200 });
      }
      if (url === '/workspaces/ws1/members') {
        return new Response(JSON.stringify({ members: [] }), { status: 200 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;

    renderWithProviders(<MembersList />);

    expect(await screen.findByText('owner@example.com')).toBeTruthy();
  });

  it('shows the empty state when the user has no Organization at all', async () => {
    global.fetch = (async (input: RequestInfo | URL) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.includes('/projects/switcher')) return new Response(JSON.stringify([]), { status: 200 });
      if (url === '/organizations') return new Response(JSON.stringify([]), { status: 200 });
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;

    renderWithProviders(<MembersList />);

    expect(await screen.findByText('No project selected')).toBeTruthy();
  });
});
