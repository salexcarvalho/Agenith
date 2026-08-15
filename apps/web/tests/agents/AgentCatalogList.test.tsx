import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AgentCatalogList } from '../../src/features/agents/AgentCatalogList';
import { renderWithProviders } from '../test-utils';
import { mockAgentsFetch } from './mockAgentsFetch';

describe('AgentCatalogList', () => {
  it('lists the fixed built-in catalog', async () => {
    mockAgentsFetch();
    renderWithProviders(<AgentCatalogList projectId="proj1" />);
    expect(await screen.findByText('Idea Analyst')).toBeTruthy();
    expect(await screen.findByText('Security Reviewer')).toBeTruthy();
  });

  it('enables an agent and shows it as enabled', async () => {
    mockAgentsFetch();
    const user = userEvent.setup();
    renderWithProviders(<AgentCatalogList projectId="proj1" />);

    await screen.findByText('Idea Analyst');
    const enableButtons = await screen.findAllByRole('button', { name: 'Enable' });
    await user.click(enableButtons[0]);

    expect(await screen.findAllByRole('button', { name: 'Disable' })).toHaveLength(1);
  });
});
