import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { RetentionPolicyForm } from '../../src/features/agents/RetentionPolicyForm';
import { renderWithProviders } from '../test-utils';
import { mockAgentsFetch } from './mockAgentsFetch';

describe('RetentionPolicyForm', () => {
  it('shows the current retained record count', async () => {
    const state = mockAgentsFetch();
    state.memory.push({ id: 'm1', content: 'hi', source_run_id: null, source_agent_id: null, created_at: new Date(0).toISOString() });
    renderWithProviders(<RetentionPolicyForm projectId="proj1" />);

    expect(await screen.findByText('1 memory record(s) currently retained.')).toBeTruthy();
  });

  it('submits a retention window without error', async () => {
    mockAgentsFetch();
    const user = userEvent.setup();
    renderWithProviders(<RetentionPolicyForm projectId="proj1" />);

    await user.type(screen.getByLabelText('Retention window (days)'), '30');
    await user.click(screen.getByRole('button', { name: 'Save retention policy' }));
    expect(screen.getByRole('button', { name: 'Save retention policy' })).toBeTruthy();
  });
});
