import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { PricingMetadataForm } from '../../src/features/ai-admin/PricingMetadataForm';
import { renderWithProviders } from '../test-utils';
import { mockAiAdminFetch } from './mockAiAdminFetch';

describe('PricingMetadataForm', () => {
  it('shows empty state with no pricing configured', async () => {
    mockAiAdminFetch();
    renderWithProviders(<PricingMetadataForm organizationId="org1" />);
    expect(await screen.findByText('No pricing configured yet.')).toBeTruthy();
  });

  it('saves pricing and lists it', async () => {
    mockAiAdminFetch();
    const user = userEvent.setup();
    renderWithProviders(<PricingMetadataForm organizationId="org1" />);

    await user.type(screen.getByLabelText('Model ID'), 'gpt-4.1');
    await user.type(screen.getByLabelText('Input token rate (per 1K tokens)'), '1');
    await user.type(screen.getByLabelText('Output token rate (per 1K tokens)'), '2');
    await user.click(screen.getByRole('button', { name: 'Save pricing' }));

    expect(await screen.findByText(/gpt-4.1/)).toBeTruthy();
  });
});
