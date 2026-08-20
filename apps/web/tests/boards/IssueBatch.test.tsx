import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { BoardDetail } from '../../src/features/boards/BoardDetail';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from './mockBoardsFetch';

function seedBoard(state: ReturnType<typeof mockBoardsFetch>) {
  state.boardsById.b1 = {
    id: 'b1',
    name: 'Sprint Board',
    columns: [{ id: 'col-todo', name: 'To do', position: 'a', wip_limit: null }],
  };
  const base = {
    project_id: 'p1', board_id: 'b1', column_id: 'col-todo', description: null, priority: null,
    due_date: null, labels: [], task_type: 'TASK', idea_id: null, position: 'a', reporter_id: 'u1',
    assignee_ids: [], created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
  };
  state.tasksByBoard.b1 = [
    { id: 't1', title: 'First task', ...base },
    { id: 't2', title: 'Second task', ...base },
  ];
}

function interceptBatch(handler: (taskIds: string[]) => Response) {
  const previous = global.fetch;
  const calls: string[][] = [];
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.includes('/github/issue-batches')) {
      const body = JSON.parse((init?.body as string) ?? '{}');
      calls.push(body.task_ids);
      return handler(body.task_ids);
    }
    return previous(input, init);
  }) as typeof fetch;
  return calls;
}

function renderBoardDetail() {
  return renderWithProviders(
    React.createElement(Routes, null, React.createElement(Route, { path: '/boards/:boardId', element: <BoardDetail /> })),
    { route: '/boards/b1' },
  );
}

describe('BoardDetail issue batch (feature 032)', () => {
  it('selects tasks and renders per-task outcomes after a completed batch', async () => {
    const state = mockBoardsFetch();
    seedBoard(state);
    const calls = interceptBatch((taskIds) => new Response(JSON.stringify({
      outcomes: [
        { task_id: taskIds[0], status: 'created', issue_url: 'https://github.com/o/r/issues/1', error: null },
        { task_id: taskIds[1], status: 'failed', issue_url: null, error: 'upstream' },
      ],
    }), { status: 200 }));

    renderBoardDetail();
    const user = userEvent.setup();

    await user.click(await screen.findByLabelText(/First task/));
    await user.click(screen.getByLabelText(/Second task/));
    await user.click(screen.getByRole('button', { name: /Create GitHub issues \(2\)/ }));

    await waitFor(() => expect(calls).toHaveLength(1));
    expect(new Set(calls[0])).toEqual(new Set(['t1', 't2']));
    expect(await screen.findByText('GitHub issue batch results')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Created' }).getAttribute('href')).toBe('https://github.com/o/r/issues/1');
    expect(screen.getByText(/Failed — upstream/)).toBeTruthy();
  });

  it('shows the pending-approval state when the batch is blocked (202)', async () => {
    const state = mockBoardsFetch();
    seedBoard(state);
    interceptBatch(() => new Response(JSON.stringify({ approval_request_id: 'req-1' }), { status: 202 }));

    renderBoardDetail();
    const user = userEvent.setup();

    await user.click(await screen.findByLabelText(/First task/));
    await user.click(screen.getByRole('button', { name: /Create GitHub issues \(1\)/ }));

    expect(await screen.findByText('Issue batch requested — pending approval.')).toBeTruthy();
    // selection cleared, action bar gone
    await waitFor(() => expect(screen.queryByRole('button', { name: /Create GitHub issues/ })).toBeNull());
  });

  it('shows an error and keeps the selection when the batch request fails', async () => {
    const state = mockBoardsFetch();
    seedBoard(state);
    interceptBatch(() => new Response(JSON.stringify({ detail: { error: { code: 'no_repository_linked' } } }), { status: 409 }));

    renderBoardDetail();
    const user = userEvent.setup();

    await user.click(await screen.findByLabelText(/First task/));
    await user.click(screen.getByRole('button', { name: /Create GitHub issues \(1\)/ }));

    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.getByText('Could not submit the issue batch.')).toBeTruthy();
    expect(screen.getByRole('button', { name: /Create GitHub issues \(1\)/ })).toBeTruthy();
  });
});
