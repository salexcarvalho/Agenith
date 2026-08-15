import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { MemoryGrantPanel } from '../../src/features/agents/MemoryGrantPanel';
import { renderWithProviders } from '../test-utils';
import { mockAgentsFetch } from './mockAgentsFetch';

describe('MemoryGrantPanel', () => {
  it('creates a grant and lists it', async () => {
    mockAgentsFetch();
    const user = userEvent.setup();
    renderWithProviders(<MemoryGrantPanel projectId="proj1" />);

    await screen.findByText('No cross-project memory grants yet.');
    await user.type(screen.getByLabelText('Target project ID'), 'proj2');
    await user.type(screen.getByLabelText('Reason'), 'collab');
    await user.click(screen.getByRole('button', { name: 'Create grant' }));

    expect(await screen.findByText('collab', { exact: false })).toBeTruthy();
  });

  it('revoking a grant shows it as revoked', async () => {
    const state = mockAgentsFetch();
    state.grants.push({
      id: 'grant-1',
      source_project_id: 'proj1',
      target_project_id: 'proj2',
      granted_by: 'u1',
      reason: 'collab',
      created_at: new Date(0).toISOString(),
      revoked_at: null,
    });
    const user = userEvent.setup();
    renderWithProviders(<MemoryGrantPanel projectId="proj1" />);

    await user.click(await screen.findByRole('button', { name: 'Revoke' }));
    expect(await screen.findByText('Revoked')).toBeTruthy();
  });
});
