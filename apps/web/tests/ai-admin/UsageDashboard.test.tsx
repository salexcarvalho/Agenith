import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { UsageDashboard } from '../../src/features/ai-admin/UsageDashboard';
import { renderWithProviders } from '../test-utils';
import { mockAiAdminFetch } from './mockAiAdminFetch';

describe('UsageDashboard', () => {
  it('always labels cost as an estimate (FR-010)', async () => {
    mockAiAdminFetch();
    renderWithProviders(<UsageDashboard organizationId="org1" />);
    expect(await screen.findByText('All costs shown are estimates.')).toBeTruthy();
  });

  it('renders aggregated rows by provider/model/user', async () => {
    const state = mockAiAdminFetch();
    state.dashboard = {
      total_by_provider: [{ provider: 'openai', estimated_cost: 0.03 }],
      total_by_model: [{ model_id: 'gpt-4.1', estimated_cost: 0.03 }],
      total_by_user: [{ user_id: 'u1', estimated_cost: 0.03 }],
      total_estimated_cost: 0.03,
      cost_is_estimate: true,
    };

    renderWithProviders(<UsageDashboard organizationId="org1" />);

    expect(await screen.findByText(/openai/)).toBeTruthy();
    expect(await screen.findByText(/gpt-4.1/)).toBeTruthy();
  });
});
