import { fireEvent, screen } from '@testing-library/react';
import { Route, Routes } from 'react-router';
import { describe, expect, it, vi } from 'vitest';
import { TaskDetail } from '../../src/features/tasks/TaskDetail';
import { renderWithProviders } from '../test-utils';

function mockTaskFetch(branchSuggestion?: string) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    if (url === '/tasks/t1' && method === 'GET') {
      return new Response(JSON.stringify({
        id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'c1', title: 'Exportar CSV',
        description: null, priority: null, due_date: null, labels: [], task_type: 'TASK',
        idea_id: null, position: 'a', reporter_id: 'u1', assignee_ids: [],
        created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
        ...(branchSuggestion ? { branch_suggestion: branchSuggestion } : {}),
      }), { status: 200 });
    }
    if (url.endsWith('/checklist')) return new Response(JSON.stringify({ items: [] }), { status: 200 });
    if (url.endsWith('/comments')) return new Response(JSON.stringify({ comments: [] }), { status: 200 });
    if (url.endsWith('/dependencies')) return new Response(JSON.stringify({ dependencies: [] }), { status: 200 });
    if (url.endsWith('/activity')) return new Response(JSON.stringify({ events: [] }), { status: 200 });
    if (url.endsWith('/integrations/github/issue')) return new Response(null, { status: 404 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('TaskDetail branch suggestion (feature 032)', () => {
  it('shows the suggested branch and copies it to the clipboard', async () => {
    mockTaskFetch('feature/abcd1234-exportar-csv');
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });

    expect(await screen.findByText('feature/abcd1234-exportar-csv')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Copy' }));
    expect(writeText).toHaveBeenCalledWith('feature/abcd1234-exportar-csv');
  });

  it('renders no suggestion block when the field is absent', async () => {
    mockTaskFetch();
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });
    expect(await screen.findByRole('heading', { name: 'Exportar CSV' })).toBeTruthy();
    expect(screen.queryByText('Suggested branch', { exact: false })).toBeNull();
  });
});
