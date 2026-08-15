import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DraftAssistancePanel } from '../../src/features/speckit/DraftAssistancePanel';
import { renderWithProviders } from '../test-utils';
import { mockSpeckitFetch } from './mockSpeckitFetch';

describe('DraftAssistancePanel', () => {
  it('shows a suggestion requiring explicit accept before calling onDecided', async () => {
    mockSpeckitFetch();
    const onDecided = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(<DraftAssistancePanel projectId="proj1" contextId="ctx-1" onDecided={onDecided} />);

    await user.click(screen.getByRole('button', { name: 'Request assistance' }));
    expect(await screen.findByText('Suggested prose')).toBeTruthy();
    expect(onDecided).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'Accept' }));
    expect(onDecided).toHaveBeenCalled();
  });

  it('shows an unavailable message when assistance cannot be produced', async () => {
    const state = mockSpeckitFetch();
    state.nextSuggestionAvailable = false;
    const user = userEvent.setup();
    renderWithProviders(<DraftAssistancePanel projectId="proj1" contextId="ctx-1" onDecided={vi.fn()} />);

    await user.click(screen.getByRole('button', { name: 'Request assistance' }));
    expect(await screen.findByText(/unavailable right now/)).toBeTruthy();
  });
});
