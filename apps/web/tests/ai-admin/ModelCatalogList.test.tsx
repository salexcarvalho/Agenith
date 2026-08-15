import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ModelCatalogList } from '../../src/features/ai-admin/ModelCatalogList';
import { renderWithProviders } from '../test-utils';
import { mockAiAdminFetch } from './mockAiAdminFetch';

describe('ModelCatalogList', () => {
  it('registers a model defaulting to disabled, then enables it', async () => {
    mockAiAdminFetch();
    const user = userEvent.setup();
    renderWithProviders(<ModelCatalogList organizationId="org1" />);

    await user.type(screen.getByLabelText('Model ID'), 'gpt-4.1');
    await user.click(screen.getByRole('button', { name: 'Register model' }));

    const enableButton = await screen.findByRole('button', { name: 'Enable' });
    expect(enableButton).toBeTruthy();

    await user.click(enableButton);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Disable' })).toBeTruthy();
    });
  });

  it('shows empty state with no entries', async () => {
    mockAiAdminFetch();
    renderWithProviders(<ModelCatalogList organizationId="org1" />);
    expect(await screen.findByText('No models registered yet.')).toBeTruthy();
  });
});
