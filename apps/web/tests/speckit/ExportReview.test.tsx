import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ExportReview } from '../../src/features/speckit/ExportReview';
import { renderWithProviders } from '../test-utils';
import { mockSpeckitFetch } from './mockSpeckitFetch';

const CONTEXT = {
  id: 'ctx-1',
  content_snapshot: 'Some content',
  assembled_by: 'u1',
  created_at: new Date(0).toISOString(),
  submitted_for_export: false,
};

describe('ExportReview', () => {
  it('shows pending-approval status after requesting export', async () => {
    mockSpeckitFetch();
    const user = userEvent.setup();
    renderWithProviders(<ExportReview projectId="proj1" context={CONTEXT} />);

    await user.click(screen.getByRole('button', { name: 'Request export' }));
    expect(await screen.findByText('Export requested — pending approval.')).toBeTruthy();
  });
});
