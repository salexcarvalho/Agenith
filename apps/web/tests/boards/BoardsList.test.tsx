import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { BoardsList } from '../../src/features/boards/BoardsList';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from './mockBoardsFetch';

describe('BoardsList', () => {
  it('renders an empty state when the project has no boards', async () => {
    mockBoardsFetch();
    renderWithProviders(<BoardsList />);
    expect(await screen.findByText('No boards yet.')).toBeTruthy();
  });

  it('lists the project boards in the shared table', async () => {
    const state = mockBoardsFetch();
    state.boards.push({ id: 'b1', name: 'Sprint Board', created_at: new Date(0).toISOString() });
    renderWithProviders(<BoardsList />);

    expect(await screen.findByText('Sprint Board')).toBeTruthy();
    expect(screen.getByRole('table', { name: 'Boards' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Open board' })).toBeTruthy();
  });

  it('creates a board through the header action and its dialog', async () => {
    const user = userEvent.setup();
    mockBoardsFetch();
    renderWithProviders(<BoardsList />);

    // The create form is behind the primary action, matching the Projects screen — no
    // permanently visible form competing with the listing for attention.
    expect(await screen.findByText('No boards yet.')).toBeTruthy();
    expect(screen.queryByLabelText('Board name')).toBeNull();

    await user.click(screen.getAllByRole('button', { name: 'Create board' })[0]);
    await user.type(await screen.findByLabelText('Board name'), 'Delivery');
    await user.click(screen.getAllByRole('button', { name: 'Create board' }).at(-1)!);

    expect(await screen.findByText('Delivery')).toBeTruthy();
  });

  it('offers the same create action from the empty state', async () => {
    const user = userEvent.setup();
    mockBoardsFetch();
    renderWithProviders(<BoardsList />);

    // Wait for the empty state itself, not just any button: before the fetch resolves only the
    // header action exists, and clicking that would prove nothing about the empty state.
    const emptyState = (await screen.findByText('No boards yet.')).closest('.ds-empty-state')!;
    const action = within(emptyState as HTMLElement).getByRole('button', { name: 'Create board' });

    await user.click(action);

    expect(await screen.findByLabelText('Board name')).toBeTruthy();
  });
});
