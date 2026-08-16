import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ProjectOverview } from '../../src/features/overview/ProjectOverview';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from '../boards/mockBoardsFetch';

describe('ProjectOverview', () => {
  it('renders data-backed board and task counts with real destinations', async () => {
    const state = mockBoardsFetch();
    state.boards.push({ id: 'b1', name: 'Delivery', created_at: new Date(0).toISOString() });
    state.boardsById.b1 = { id: 'b1', name: 'Delivery', columns: [] };
    state.tasksByBoard.b1 = [];
    renderWithProviders(<ProjectOverview />);
    expect(await screen.findByText('Project overview')).toBeTruthy();
    expect((await screen.findByRole('link', { name: /Manage boards and tasks/ })).getAttribute('href')).toBe('/boards');
    expect(screen.getByText('1')).toBeTruthy();
  });
});
