import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { IssueDraftReview } from '../../../src/features/integrations/github/IssueDraftReview';
import { renderWithProviders } from '../../test-utils';
import { mockGithubFetch } from './mockGithubFetch';

describe('IssueDraftReview', () => {
  it('requests assistance, fills editable fields, and submits', async () => {
    mockGithubFetch();
    const onSubmitted = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(<IssueDraftReview taskId="task1" onSubmitted={onSubmitted} />);

    await user.click(screen.getByRole('button', { name: 'Request AI assistance' }));
    const titleInput = await screen.findByDisplayValue('Suggested Title');
    await user.clear(titleInput);
    await user.type(titleInput, 'Edited Title');

    await user.click(screen.getByRole('button', { name: 'Create issue' }));
    expect(onSubmitted).toHaveBeenCalled();
    expect(await screen.findByText('Issue creation requested — pending approval.')).toBeTruthy();
  });

  it('shows unavailable message and still allows manual submission', async () => {
    const state = mockGithubFetch();
    state.nextDraftAvailable = false;
    const user = userEvent.setup();
    renderWithProviders(<IssueDraftReview taskId="task1" onSubmitted={vi.fn()} />);

    await user.click(screen.getByRole('button', { name: 'Request AI assistance' }));
    expect(await screen.findByText(/unavailable right now/)).toBeTruthy();

    const titleInput = screen.getByLabelText('Title') as HTMLInputElement;
    await user.type(titleInput, 'Manual Title');
    await user.click(screen.getByRole('button', { name: 'Create issue' }));
    expect(titleInput.value).toBe('Manual Title');
  });
});
