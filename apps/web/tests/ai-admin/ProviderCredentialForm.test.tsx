import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ProviderCredentialForm } from '../../src/features/ai-admin/ProviderCredentialForm';
import { renderWithProviders } from '../test-utils';
import { mockAiAdminFetch } from './mockAiAdminFetch';

describe('ProviderCredentialForm', () => {
  it('configures a credential and shows only the masked display, never the raw key', async () => {
    mockAiAdminFetch();
    const user = userEvent.setup();
    renderWithProviders(<ProviderCredentialForm organizationId="org1" />);

    await user.type(screen.getByLabelText('API key'), 'sk-abcdefghijklmnopqrstuvwxyz');
    await user.click(screen.getByRole('button', { name: 'Save credential' }));

    await waitFor(() => {
      expect(screen.getByText('****wxyz')).toBeTruthy();
    });
    expect(screen.queryByText('sk-abcdefghijklmnopqrstuvwxyz')).toBeNull();
    expect((screen.getByLabelText('API key') as HTMLInputElement).value).toBe('');
  });

  it('removing a credential clears it from the list', async () => {
    const state = mockAiAdminFetch();
    state.providers.push({
      provider: 'openai',
      masked_display: '****9999',
      configured_at: new Date(0).toISOString(),
      model_count: 0,
    });
    const user = userEvent.setup();
    renderWithProviders(<ProviderCredentialForm organizationId="org1" />);

    await screen.findByText('****9999');
    await user.click(screen.getByRole('button', { name: 'Remove' }));

    await waitFor(() => {
      expect(screen.queryByText('****9999')).toBeNull();
    });
  });
});
