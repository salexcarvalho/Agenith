import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ExportHistory } from '../../src/features/speckit/ExportHistory';
import { renderWithProviders } from '../test-utils';
import { mockSpeckitFetch } from './mockSpeckitFetch';

describe('ExportHistory', () => {
  it('lists finalized exports with version labels', async () => {
    const state = mockSpeckitFetch();
    state.exports.push({ id: 'exp-1', version_label: 'v1', created_at: new Date(0).toISOString(), approval_request_id: 'req-1' });
    renderWithProviders(<ExportHistory projectId="proj1" />);

    expect(await screen.findByText('v1')).toBeTruthy();
  });

  it('shows an empty-state message with no exports', async () => {
    mockSpeckitFetch();
    renderWithProviders(<ExportHistory projectId="proj1" />);
    expect(await screen.findByText('No exports yet.')).toBeTruthy();
  });
});
