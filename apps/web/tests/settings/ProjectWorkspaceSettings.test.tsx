import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ProjectWorkspaceSettings } from '../../src/features/settings/ProjectWorkspaceSettings';
import { renderWithProviders } from '../test-utils';

function mockProjectSettingsFetch() {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: 'p1', name: 'Old Name', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
        { status: 200 },
      );
    }

    if (url === '/projects/p1' && method === 'PATCH') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      return new Response(JSON.stringify({ id: 'p1', workspace_id: 'w1', name: body.name, visibility: 'WORKSPACE' }), {
        status: 200,
      });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('ProjectWorkspaceSettings renames a project through the pre-existing PATCH /projects/{id} endpoint (feature 023)', () => {
  it('renames the project and shows a saved confirmation', async () => {
    mockProjectSettingsFetch();
    const user = userEvent.setup();
    renderWithProviders(<ProjectWorkspaceSettings />);

    const input = await screen.findByLabelText('Project name');
    await user.clear(input);
    await user.type(input, 'New Name');
    await user.click(screen.getAllByRole('button', { name: 'Save' })[0]);

    await waitFor(() => expect(screen.getByText('Saved.')).toBeTruthy());
  });

  it('shows a forbidden message when the rename is rejected', async () => {
    global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.includes('/projects/switcher')) {
        return new Response(
          JSON.stringify([{ id: 'p1', name: 'Old Name', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
          { status: 200 },
        );
      }
      if (url === '/projects/p1' && (init?.method ?? 'GET') === 'PATCH') {
        return new Response(JSON.stringify({ detail: { error: { code: 'forbidden' } } }), { status: 403 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;

    const user = userEvent.setup();
    renderWithProviders(<ProjectWorkspaceSettings />);

    const input = await screen.findByLabelText('Project name');
    await user.clear(input);
    await user.type(input, 'Hacked');
    await user.click(screen.getAllByRole('button', { name: 'Save' })[0]);

    expect(await screen.findByText("You don't have access to this.")).toBeTruthy();
  });
});
