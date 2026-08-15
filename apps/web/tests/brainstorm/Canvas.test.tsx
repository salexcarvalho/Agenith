import { describe, it, expect } from 'vitest';
import { screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Canvas } from '../../src/features/brainstorm/Canvas';
import { renderWithProviders } from '../test-utils';
import { mockCanvasFetch } from './mockCanvasFetch';

describe('Canvas card creation and drag-to-move round-trip (US1, FR-002, FR-004)', () => {
  it('creates a card via the keyboard-operable add-card form', async () => {
    mockCanvasFetch();
    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await user.click(await screen.findByRole('button', { name: 'Add card' }));
    await user.type(screen.getByLabelText('Idea title'), 'A fresh idea');
    await user.click(screen.getByRole('button', { name: 'Add' }));

    await waitFor(() => {
      expect(screen.getByText('A fresh idea')).toBeTruthy();
    });
  });

  it('drags a card to a new position and persists it', async () => {
    const state = mockCanvasFetch();
    state.cards.push({
      id: 'card-x',
      idea_id: 'idea-x',
      idea_title: 'Draggable',
      idea_state: 'DRAFT',
      position_x: 10,
      position_y: 10,
      ai_validation_ref: null,
      updated_at: new Date(0).toISOString(),
    });

    renderWithProviders(<Canvas />);

    const cardEl = await screen.findByTestId('brainstorm-card-card-x');

    fireEvent.mouseDown(cardEl, { clientX: 0, clientY: 0 });
    fireEvent.mouseMove(window, { clientX: 50, clientY: 30 });
    fireEvent.mouseUp(window);

    await waitFor(() => {
      const updated = state.cards.find((c) => c.id === 'card-x');
      expect(updated?.position_x).toBe(60);
      expect(updated?.position_y).toBe(40);
    });
  });

  it('removes a card', async () => {
    const state = mockCanvasFetch();
    state.cards.push({
      id: 'card-y',
      idea_id: 'idea-y',
      idea_title: 'Removable',
      idea_state: 'DRAFT',
      position_x: 0,
      position_y: 0,
      ai_validation_ref: null,
      updated_at: new Date(0).toISOString(),
    });

    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await screen.findByTestId('brainstorm-card-card-y');
    await user.click(screen.getByRole('button', { name: 'Remove card' }));

    await waitFor(() => {
      expect(screen.queryByTestId('brainstorm-card-card-y')).toBeNull();
    });
  });
});
