import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { StartRunForm } from '../../src/features/agents/StartRunForm';
import { renderWithProviders } from '../test-utils';
import { mockAgentsFetch } from './mockAgentsFetch';

describe('StartRunForm', () => {
  it('rejects starting a run against a non-enabled agent', async () => {
    mockAgentsFetch();
    const user = userEvent.setup();
    renderWithProviders(<StartRunForm projectId="proj1" />);

    await screen.findByText('No runs yet.');
    await user.type(screen.getByLabelText('Request'), 'Analyze this idea');
    await user.click(screen.getByRole('button', { name: 'Start run' }));

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('not enabled');
  });

  it('starts a run and shows its timeline advisory output', async () => {
    const state = mockAgentsFetch();
    state.enablements.push({ agent_id: 'idea-analyst', enabled: true, enabled_by: 'u1', updated_at: new Date(0).toISOString() });
    const user = userEvent.setup();
    renderWithProviders(<StartRunForm projectId="proj1" />);

    await screen.findByText('No runs yet.');
    await user.type(screen.getByLabelText('Request'), 'Analyze this idea');
    await user.click(screen.getByRole('button', { name: 'Start run' }));

    expect(await screen.findByText(/Advisory output only/)).toBeTruthy();
    expect(await screen.findByText('Advisory output')).toBeTruthy();
  });
});
