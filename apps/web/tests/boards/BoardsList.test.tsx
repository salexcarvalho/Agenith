import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { BoardsList } from '../../src/features/boards/BoardsList';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from './mockBoardsFetch';

describe('BoardsList (feature 023 — was previously unreachable)', () => {
  it('renders an empty state when the project has no boards', async () => {
    mockBoardsFetch();
    renderWithProviders(<BoardsList />);
    expect(await screen.findByText('No boards yet.')).toBeTruthy();
  });

  it('lists the project boards', async () => {
    const state = mockBoardsFetch();
    state.boards.push({ id: 'b1', name: 'Sprint Board', created_at: new Date(0).toISOString() });
    renderWithProviders(<BoardsList />);
    expect(await screen.findByText('Sprint Board')).toBeTruthy();
  });

  it('creates a board from an empty project', async () => {
    const user = userEvent.setup();
    mockBoardsFetch();
    renderWithProviders(<BoardsList />);
    await user.type(await screen.findByLabelText('Board name'), 'Delivery');
    await user.click(screen.getByRole('button', { name: 'Create board' }));
    expect(await screen.findByText('Delivery')).toBeTruthy();
  });
});
