import { describe, it, expect } from 'vitest';
import { screen, waitFor, fireEvent, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Canvas } from '../../src/features/brainstorm/Canvas';
import { renderWithProviders } from '../test-utils';
import { mockCanvasFetch } from './mockCanvasFetch';

function makeCard(id: string, title: string, laneId: string | null = null) {
  return {
    id,
    idea_id: `idea-${id}`,
    idea_title: title,
    idea_state: 'DRAFT',
    position_x: 0,
    position_y: 0,
    lane_id: laneId,
    ai_validation_ref: null,
    updated_at: new Date(0).toISOString(),
  };
}

describe('Brainstorm lanes (028, US1/US2)', () => {
  it('creates a lane and shows the unassigned group by default', async () => {
    mockCanvasFetch();
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await user.click(await screen.findByRole('button', { name: 'Create lane' }));
    await user.type(screen.getByLabelText('Create lane'), 'Backlog');
    await user.click(screen.getByRole('button', { name: 'Save' }));

    await screen.findByRole('heading', { name: 'Backlog' });
    expect(screen.getByRole('heading', { name: 'Unassigned' })).toBeTruthy();
  });

  it('assigns a card to a lane via the card select', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    state.cards.push(makeCard('card-1', 'Assignable'));
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await screen.findByRole('heading', { name: 'Backlog' });
    await user.selectOptions(screen.getByLabelText('Assign to lane'), 'lane-1');

    await waitFor(() => {
      expect(state.cards.find((c) => c.id === 'card-1')?.lane_id).toBe('lane-1');
    });
  });

  it('renames a lane', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await user.click(await screen.findByRole('button', { name: 'Rename lane' }));
    const input = screen.getByLabelText('Rename lane');
    await user.clear(input);
    await user.type(input, 'Todo');
    await user.click(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => {
      expect(state.lanes[0].name).toBe('Todo');
    });
    expect(screen.getByRole('heading', { name: 'Todo' })).toBeTruthy();
  });

  it('reorders a lane left', async () => {
    const state = mockCanvasFetch();
    state.lanes.push(
      { id: 'lane-1', canvas_id: 'canvas-1', name: 'First', position: '1' },
      { id: 'lane-2', canvas_id: 'canvas-1', name: 'Second', position: '2' },
    );
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    const secondLane = await screen.findByTestId('brainstorm-lane-lane-2');
    const moveLeft = within(secondLane).getByRole('button', { name: 'Move lane left' });
    await user.click(moveLeft);

    await waitFor(() => {
      const second = state.lanes.find((l) => l.id === 'lane-2');
      const first = state.lanes.find((l) => l.id === 'lane-1');
      expect(second!.position < first!.position).toBe(true);
    });
  });

  it('deletes an empty lane', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await user.click(await screen.findByRole('button', { name: 'Delete lane' }));

    await waitFor(() => {
      expect(state.lanes.length).toBe(0);
    });
    expect(screen.queryByRole('heading', { name: 'Backlog' })).toBeNull();
  });

  it('renders cards grouped under their lane and unassigned separately', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    state.cards.push(
      makeCard('card-lane', 'Laned card', 'lane-1'),
      makeCard('card-free', 'Free card'),
    );
    renderWithProviders(<Canvas />);

    await screen.findByRole('heading', { name: 'Backlog' });

    const lane = await screen.findByTestId('brainstorm-lane-lane-1');
    expect(lane.textContent).toContain('Laned card');
    expect(lane.textContent).not.toContain('Free card');

    const unassigned = screen.getByTestId('brainstorm-lane-unassigned');
    expect(unassigned.textContent).toContain('Free card');
    expect(unassigned.textContent).not.toContain('Laned card');
  });

  it('shows a count of cards per lane', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    state.cards.push(makeCard('card-1', 'One', 'lane-1'), makeCard('card-2', 'Two', 'lane-1'));
    renderWithProviders(<Canvas />);

    const lane = await screen.findByTestId('brainstorm-lane-lane-1');
    expect(lane.textContent).toContain('2');
  });

  it('keeps the card in a lane in flow mode with drag disabled', async () => {
    const state = mockCanvasFetch();
    state.lanes.push({ id: 'lane-1', canvas_id: 'canvas-1', name: 'Backlog', position: '1' });
    state.cards.push(makeCard('card-1', 'Static', 'lane-1'));
    renderWithProviders(<Canvas />);

    const lane = await screen.findByTestId('brainstorm-lane-lane-1');
    const cardEl = within(lane).getByTestId('brainstorm-card-card-1');
    fireEvent.mouseDown(cardEl, { clientX: 0, clientY: 0 });
    fireEvent.mouseMove(window, { clientX: 50, clientY: 30 });
    fireEvent.mouseUp(window);

    await waitFor(() => {
      expect(state.cards.find((c) => c.id === 'card-1')?.position_x).toBe(0);
      expect(state.cards.find((c) => c.id === 'card-1')?.position_y).toBe(0);
    });
  });
});