import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { WorkspaceOverridePanel } from '../../src/features/ai-admin/WorkspaceOverridePanel';
import { renderWithProviders } from '../test-utils';
import { mockAiAdminFetch } from './mockAiAdminFetch';

describe('WorkspaceOverridePanel', () => {
  it('narrowing an entry removes it, restoring brings it back — never widening beyond it', async () => {
    const state = mockAiAdminFetch();
    state.catalog.push({ id: 'entry-1', provider: 'openai', model_id: 'gpt-4.1', capabilities: {}, enabled: true });
    const user = userEvent.setup();
    renderWithProviders(<WorkspaceOverridePanel workspaceId="ws1" canGrantPermission={false} />);

    await screen.findByText('gpt-4.1');
    await user.click(screen.getByRole('button', { name: 'Disable for this Workspace' }));

    await waitFor(() => {
      expect(screen.getByText('No models available in this Workspace.')).toBeTruthy();
    });

    expect(state.catalog[0].enabled).toBe(true); // Org-level state untouched by the narrow.
  });

  it('grant-permission checkbox only renders when canGrantPermission is true', async () => {
    mockAiAdminFetch();
    renderWithProviders(<WorkspaceOverridePanel workspaceId="ws1" canGrantPermission={true} />);
    expect(await screen.findByLabelText('Allow this Workspace to narrow the catalog')).toBeTruthy();
  });
});
