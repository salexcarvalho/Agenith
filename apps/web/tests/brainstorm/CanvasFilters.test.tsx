import { describe, it, expect } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Canvas } from '../../src/features/brainstorm/Canvas';
import { renderWithProviders } from '../test-utils';
import { mockCanvasFetch } from './mockCanvasFetch';

describe('Canvas filter shows/hides cards without data loss (US3, FR-010)', () => {
  it('applying and clearing a filter hides then restores non-matching cards', async () => {
    const state = mockCanvasFetch();
    state.cards.push(
      {
        id: 'card-draft',
        idea_id: 'idea-draft',
        idea_title: 'Draft idea',
        idea_state: 'DRAFT',
        position_x: 0,
        position_y: 0,
        ai_validation_ref: null,
        updated_at: new Date(0).toISOString(),
      },
      {
        id: 'card-approved',
        idea_id: 'idea-approved',
        idea_title: 'Approved idea',
        idea_state: 'APPROVED',
        position_x: 0,
        position_y: 0,
        ai_validation_ref: null,
        updated_at: new Date(0).toISOString(),
      },
    );

    const user = userEvent.setup();
    renderWithProviders(<Canvas />);

    await screen.findByRole('button', { name: 'Draft idea' });
    await screen.findByRole('button', { name: 'Approved idea' });

    await user.selectOptions(screen.getByLabelText('Filter by state'), 'APPROVED');

    await waitFor(() => {
      expect(screen.queryByRole('button', { name: 'Draft idea' })).toBeNull();
      expect(screen.getByRole('button', { name: 'Approved idea' })).toBeTruthy();
    });

    await user.selectOptions(screen.getByLabelText('Filter by state'), '');

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Draft idea' })).toBeTruthy();
      expect(screen.getByRole('button', { name: 'Approved idea' })).toBeTruthy();
    });
  });
});
