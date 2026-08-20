import { describe, expect, it } from 'vitest';
import { barGeometry, dayLabels, ganttRange, isMilestonePoint, isScheduled, taskInterval } from '../../src/features/boards/gantt';
import type { TaskDto } from '../../src/features/boards/api/boardsClient';

function task(overrides: Partial<TaskDto>): TaskDto {
  return {
    id: 't', project_id: 'p', board_id: 'b', column_id: 'c', title: 'T', description: null,
    priority: null, due_date: null, labels: [], task_type: 'TASK', idea_id: null, position: 'a',
    reporter_id: 'u', assignee_ids: [], created_at: '', updated_at: '',
    ...overrides,
  } as TaskDto;
}

describe('gantt helpers (feature 035)', () => {
  it('taskInterval handles both, single and no dates', () => {
    expect(taskInterval(task({ start_date: '2026-09-01', due_date: '2026-09-10' }))).toBeTruthy();
    const dueOnly = taskInterval(task({ due_date: '2026-09-10' }))!;
    expect(dueOnly.start.getTime()).toBe(dueOnly.end.getTime());
    const startOnly = taskInterval(task({ start_date: '2026-09-02' }))!;
    expect(startOnly.start.getTime()).toBe(startOnly.end.getTime());
    expect(taskInterval(task({}))).toBeNull();
    expect(isScheduled(task({}))).toBe(false);
  });

  it('ganttRange pads one day each side and counts days', () => {
    const range = ganttRange([
      task({ start_date: '2026-09-01', due_date: '2026-09-03' }),
      task({ start_date: '2026-09-02', due_date: '2026-09-05' }),
    ])!;
    expect(range.start.toISOString().slice(0, 10)).toBe('2026-08-31');
    expect(range.end.toISOString().slice(0, 10)).toBe('2026-09-06');
    expect(range.days).toBe(7);
    expect(ganttRange([task({})])).toBeNull();
  });

  it('barGeometry maps to 1-based grid columns', () => {
    const range = ganttRange([task({ start_date: '2026-09-01', due_date: '2026-09-05' })])!;
    const geometry = barGeometry(task({ start_date: '2026-09-01', due_date: '2026-09-03' }), range)!;
    expect(geometry).toEqual({ column: 2, span: 3 });
  });

  it('milestone point requires flag + single-day interval', () => {
    expect(isMilestonePoint(task({ milestone: true, start_date: '2026-09-01', due_date: '2026-09-01' }))).toBe(true);
    expect(isMilestonePoint(task({ milestone: true, due_date: '2026-09-01' }))).toBe(true);
    expect(isMilestonePoint(task({ milestone: true, start_date: '2026-09-01', due_date: '2026-09-02' }))).toBe(false);
    expect(isMilestonePoint(task({ milestone: false, due_date: '2026-09-01' }))).toBe(false);
  });

  it('dayLabels renders dd/mm for each day', () => {
    const range = ganttRange([task({ start_date: '2026-09-01', due_date: '2026-09-01' })])!;
    expect(dayLabels(range)).toEqual(['31/08', '01/09', '02/09']);
  });
});
