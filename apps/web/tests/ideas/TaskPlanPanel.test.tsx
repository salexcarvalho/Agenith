import { describe, it, expect } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { TaskPlanPanel } from '../../src/features/ideas/TaskPlanPanel';
import type { TaskPlanDto } from '../../src/features/ideas/api/taskPlanClient';
import { renderWithProviders } from '../test-utils';

function plan(overrides: Partial<TaskPlanDto> = {}): TaskPlanDto {
  return {
    id: 'pl1', specification_id: 'sp1', run_id: 'r1', status: 'proposed',
    generated_by: 'u1', applied_by: null, board_id: null, column_id: null,
    approval_request_id: null, created_at: '2026-08-20T00:00:00Z',
    entries: [
      { id: 'e1', position: 1, title: 'Criar migração', description: 'Tabela X', priority: 'HIGH', removed: false, created_task_id: null },
      { id: 'e2', position: 2, title: 'Endpoint', description: 'GET /x', priority: 'MEDIUM', removed: false, created_task_id: null },
    ],
    ...overrides,
  };
}

const BOARDS = [{ id: 'b1', name: 'Main board' }];
const BOARD_DETAIL = { id: 'b1', name: 'Main board', columns: [{ id: 'c1', name: 'Backlog' }, { id: 'c2', name: 'To Do' }] };

function mockFetch(plans: TaskPlanDto[], onApply?: () => Response) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith('/apply') && init?.method === 'POST' && onApply) return onApply();
    if (url.includes('/task-plans')) return new Response(JSON.stringify(plans), { status: 200 });
    if (url.includes('/boards/b1') || url.endsWith('/boards/b1')) {
      return new Response(JSON.stringify(BOARD_DETAIL), { status: 200 });
    }
    if (url.includes('/boards')) {
      // fetchProjectBoards unwraps a { boards } envelope
      return new Response(JSON.stringify({ boards: BOARDS }), { status: 200 });
    }
    return new Response(JSON.stringify([]), { status: 200 });
  }) as typeof fetch;
}

describe('TaskPlanPanel keeps the plan inert until a human applies it (feature 031)', () => {
  it('renders proposed entries with edit/remove and requires a target before applying', async () => {
    mockFetch([plan()]);
    renderWithProviders(
      <TaskPlanPanel projectId="p1" ideaId="i1" hasCurrentSpecification={true} />,
    );

    expect(await screen.findByText('Criar migração')).toBeTruthy();
    expect(screen.getAllByRole('button', { name: 'Edit' }).length).toBe(2);
    // apply disabled until a board+column are picked
    const apply = screen.getByRole('button', { name: 'Create tasks' }) as HTMLButtonElement;
    expect(apply.disabled).toBe(true);
  });

  it('shows the approval-pending state on 202 without claiming tasks were created', async () => {
    mockFetch([plan()], () =>
      new Response(JSON.stringify({ approval_request_id: 'req-7' }), { status: 202 }),
    );
    const user = userEvent.setup();
    renderWithProviders(
      <TaskPlanPanel projectId="p1" ideaId="i1" hasCurrentSpecification={true} />,
    );

    await screen.findByText('Criar migração');
    await waitFor(() =>
      expect(screen.getByLabelText('Board').querySelectorAll('option').length).toBeGreaterThan(1),
    );
    await user.selectOptions(screen.getByLabelText('Board'), 'b1');
    await waitFor(() => expect(screen.getByLabelText('Column')).toBeTruthy());
    await user.click(screen.getByRole('button', { name: 'Create tasks' }));

    await waitFor(() =>
      expect(screen.getByRole('status').textContent).toContain('waiting on an approval'),
    );
  });

  it('renders applied plans read-only with created badges', async () => {
    mockFetch([
      plan({
        status: 'applied',
        entries: [
          { id: 'e1', position: 1, title: 'Criar migração', description: 'Tabela X', priority: 'HIGH', removed: false, created_task_id: 't1' },
        ],
      }),
    ]);
    renderWithProviders(
      <TaskPlanPanel projectId="p1" ideaId="i1" hasCurrentSpecification={true} />,
    );

    expect(await screen.findByText('Task created')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Create tasks' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
  });

  it('disables generation without a current specification', async () => {
    mockFetch([]);
    renderWithProviders(
      <TaskPlanPanel projectId="p1" ideaId="i1" hasCurrentSpecification={false} />,
    );

    const generate = await screen.findByRole('button', { name: 'Generate tasks with AI' });
    expect((generate as HTMLButtonElement).disabled).toBe(true);
  });
});
