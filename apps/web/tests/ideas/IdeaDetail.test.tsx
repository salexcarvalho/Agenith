import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { IdeaDetail } from '../../src/features/ideas/IdeaDetail';
import { renderWithProviders } from '../test-utils';

function mockIdeaFetch(idea: Record<string, unknown>, events: Array<Record<string, unknown>>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : {};

    if (url === '/users/me') return new Response(JSON.stringify({ id: 'u1', email: 'a@example.com', display_name: null, avatar_url: null }), { status: 200 });
    if (url === '/ideas/i1' && method === 'GET') return new Response(JSON.stringify(idea), { status: 200 });
    if (url === '/ideas/i1' && method === 'PATCH') { Object.assign(idea, body); return new Response(JSON.stringify(idea), { status: 200 }); }
    if (url === '/ideas/i1/transition' && method === 'POST') { idea.state = body.to_state; return new Response(JSON.stringify({ id: 'i1', state: idea.state }), { status: 200 }); }
    if (url === '/ideas/i1/activity') return new Response(JSON.stringify({ events }), { status: 200 });
    if (url.startsWith('/ideas/i1/comments/') && method === 'PATCH') {
      const commentId = url.split('/').pop();
      const event = events.find((e) => (e.data as Record<string, unknown>).comment_id === commentId);
      if (event) (event.data as Record<string, unknown>).body = body.body;
      return new Response(null, { status: 200 });
    }
    if (url.startsWith('/ideas/i1/comments/') && method === 'DELETE') {
      const commentId = url.split('/').pop();
      const idx = events.findIndex((e) => (e.data as Record<string, unknown>).comment_id === commentId);
      if (idx >= 0) events.splice(idx, 1);
      return new Response(null, { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

const BASE_IDEA = {
  id: 'i1', project_id: 'p1', title: 'Idea A', description: 'Desc', tags: ['x'],
  state: 'DRAFT', created_by: 'u1', created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
};

describe('IdeaDetail (feature 026)', () => {
  it('edits the idea title/description/tags', async () => {
    const idea = { ...BASE_IDEA };
    mockIdeaFetch(idea, []);
    const user = userEvent.setup();
    renderWithProviders(<Routes><Route path="/ideas/:ideaId" element={<IdeaDetail />} /></Routes>, { route: '/ideas/i1' });

    await screen.findByRole('heading', { name: 'Idea A' });
    const titleInput = screen.getByLabelText('Title');
    await user.clear(titleInput);
    await user.type(titleInput, 'Idea B');
    await user.click(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(screen.getByRole('heading', { name: 'Idea B' })).toBeTruthy());
  });

  it('only offers valid next states and transitions the idea', async () => {
    const idea = { ...BASE_IDEA };
    mockIdeaFetch(idea, []);
    const user = userEvent.setup();
    renderWithProviders(<Routes><Route path="/ideas/:ideaId" element={<IdeaDetail />} /></Routes>, { route: '/ideas/i1' });

    await screen.findByRole('heading', { name: 'Idea A' });
    const select = screen.getByLabelText('Move to') as HTMLSelectElement;
    const options = Array.from(select.options).map((o) => o.value).filter(Boolean);
    expect(options.sort()).toEqual(['ARCHIVED', 'PROPOSED']);

    await user.selectOptions(select, 'PROPOSED');
    await user.click(screen.getByRole('button', { name: 'Transition' }));

    await waitFor(() => expect(idea.state).toBe('PROPOSED'));
  });

  it('shows edit/delete controls only on the current user\'s own comment', async () => {
    const idea = { ...BASE_IDEA };
    const events = [
      { type: 'comment', actor_user_id: 'u1', timestamp: new Date(0).toISOString(), data: { comment_id: 'c1', body: 'Mine', edited_at: null, deleted_at: null } },
      { type: 'comment', actor_user_id: 'u2', timestamp: new Date(0).toISOString(), data: { comment_id: 'c2', body: 'Not mine', edited_at: null, deleted_at: null } },
    ];
    mockIdeaFetch(idea, events);
    renderWithProviders(<Routes><Route path="/ideas/:ideaId" element={<IdeaDetail />} /></Routes>, { route: '/ideas/i1' });

    await screen.findByRole('heading', { name: 'Idea A' });
    const editButtons = await screen.findAllByRole('button', { name: 'Edit' });
    expect(editButtons).toHaveLength(1);
  });

  it('lets the author delete their own comment', async () => {
    const idea = { ...BASE_IDEA };
    const events = [
      { type: 'comment', actor_user_id: 'u1', timestamp: new Date(0).toISOString(), data: { comment_id: 'c1', body: 'Mine', edited_at: null, deleted_at: null } },
    ];
    mockIdeaFetch(idea, events);
    const user = userEvent.setup();
    renderWithProviders(<Routes><Route path="/ideas/:ideaId" element={<IdeaDetail />} /></Routes>, { route: '/ideas/i1' });

    await screen.findByRole('heading', { name: 'Idea A' });
    await screen.findAllByText('Mine');
    await user.click(screen.getByRole('button', { name: 'Delete' }));

    await waitFor(() => expect(screen.getByText('No comments yet.')).toBeTruthy());
  });
});
