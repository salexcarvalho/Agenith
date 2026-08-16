import { describe, it, expect } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { Canvas } from '../../src/features/brainstorm/Canvas';
import { IdeaDetail } from '../../src/features/ideas/IdeaDetail';
import { LocaleProvider } from '../../src/i18n/LocaleProvider';
import { ThemeProvider } from '../../src/theme/ThemeProvider';
import { mockCanvasFetch } from './mockCanvasFetch';

function renderApp() {
  return render(
    <MemoryRouter initialEntries={['/brainstorm']}>
      <LocaleProvider>
        <ThemeProvider>
          <Routes>
            <Route path="/brainstorm" element={<Canvas />} />
            <Route path="/ideas/:ideaId" element={<IdeaDetail />} />
          </Routes>
        </ThemeProvider>
      </LocaleProvider>
    </MemoryRouter>,
  );
}

describe('Opening a card navigates to its Idea detail view (US3, FR-011, FR-013)', () => {
  it('navigates from a card to the Idea detail route showing 006 comment/history data', async () => {
    const state = mockCanvasFetch();
    state.cards.push({
      id: 'card-nav',
      idea_id: 'idea-nav',
      idea_title: 'Navigable idea',
      idea_state: 'DRAFT',
      position_x: 0,
      position_y: 0,
      ai_validation_ref: null,
      updated_at: new Date(0).toISOString(),
    });

    const originalFetch = global.fetch;
    global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.includes('/ideas/idea-nav/activity')) {
        return new Response(
          JSON.stringify({
            events: [
              {
                type: 'comment',
                actor_user_id: 'u1',
                timestamp: new Date(0).toISOString(),
                data: { body: 'A prior comment' },
              },
            ],
          }),
          { status: 200 },
        );
      }
      if (url.includes('/ideas/idea-nav')) {
        return new Response(
          JSON.stringify({
            id: 'idea-nav',
            project_id: 'p1',
            title: 'Navigable idea',
            description: 'Some description',
            tags: [],
            state: 'DRAFT',
            created_by: 'u1',
            created_at: new Date(0).toISOString(),
            updated_at: new Date(0).toISOString(),
          }),
          { status: 200 },
        );
      }
      return originalFetch(input, init);
    }) as typeof fetch;

    const user = userEvent.setup();
    renderApp();

    await user.click(await screen.findByRole('button', { name: 'Navigable idea' }));

    await waitFor(() => {
      expect(screen.getByText('Some description')).toBeTruthy();
    });
    // Feature 026 added a dedicated, editable Comments section alongside the historical
    // Activity feed — the comment body is now legitimately reachable in both.
    expect(screen.getAllByText(/A prior comment/).length).toBeGreaterThan(0);
  });
});
