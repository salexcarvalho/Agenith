import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { WorkspaceMembers } from '../../src/features/members/WorkspaceMembers';
import { renderWithProviders } from '../test-utils';

function mockWorkspaceMembersFetch(members: Array<{ user_id: string; email: string; role: string }>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/workspaces/w1/members' && method === 'GET') {
      return new Response(JSON.stringify({ members }), { status: 200 });
    }
    if (url.startsWith('/workspaces/w1/members/') && method === 'PATCH') {
      const userId = url.split('/').pop()!;
      const body = JSON.parse(String(init?.body));
      const member = members.find((m) => m.user_id === userId)!;
      member.role = body.role;
      return new Response(JSON.stringify({ workspace_id: 'w1', user_id: userId, role: body.role }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('WorkspaceMembers role editing (feature 026)', () => {
  it('changes a member role and reflects it in the list', async () => {
    const members = [{ user_id: 'u1', email: 'member@example.com', role: 'MEMBER' }];
    mockWorkspaceMembersFetch(members);
    const user = userEvent.setup();
    renderWithProviders(<WorkspaceMembers workspaceId="w1" />);

    await screen.findByText('member@example.com');
    await user.click(screen.getByRole('button', { name: 'Edit access' }));
    await user.selectOptions(screen.getByLabelText('Role'), 'ADMIN');
    await user.click(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(members[0].role).toBe('ADMIN'));
  });
});
