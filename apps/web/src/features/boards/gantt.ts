import type { TaskDto } from './api/boardsClient';

/** Feature 035 — pure date/geometry helpers for the read-only Gantt view. */

export interface GanttRange {
  start: Date;
  end: Date;
  days: number;
}

const DAY_MS = 24 * 60 * 60 * 1000;

function parseDay(value: string): Date {
  return new Date(`${value}T00:00:00Z`);
}

/** Effective [start, end] of a task's bar; single-day when only one date is set. */
export function taskInterval(task: TaskDto): { start: Date; end: Date } | null {
  const start = task.start_date ? parseDay(task.start_date) : null;
  const end = task.due_date ? parseDay(task.due_date) : null;
  if (!start && !end) return null;
  return { start: start ?? end!, end: end ?? start! };
}

export function isScheduled(task: TaskDto): boolean {
  return taskInterval(task) !== null;
}

/** Chart range = min(start)..max(end) of scheduled tasks, padded one day each side. */
export function ganttRange(tasks: TaskDto[]): GanttRange | null {
  const intervals = tasks.map(taskInterval).filter((i): i is { start: Date; end: Date } => i !== null);
  if (intervals.length === 0) return null;
  const min = new Date(Math.min(...intervals.map((i) => i.start.getTime())) - DAY_MS);
  const max = new Date(Math.max(...intervals.map((i) => i.end.getTime())) + DAY_MS);
  return { start: min, end: max, days: Math.round((max.getTime() - min.getTime()) / DAY_MS) + 1 };
}

/** 1-based CSS grid column start/span for a task's bar within the range. */
export function barGeometry(task: TaskDto, range: GanttRange): { column: number; span: number } | null {
  const interval = taskInterval(task);
  if (!interval) return null;
  const column = Math.round((interval.start.getTime() - range.start.getTime()) / DAY_MS) + 1;
  const span = Math.round((interval.end.getTime() - interval.start.getTime()) / DAY_MS) + 1;
  return { column, span };
}

/** Milestones render as a diamond on a single day (equal or single-date interval). */
export function isMilestonePoint(task: TaskDto): boolean {
  if (!task.milestone) return false;
  const interval = taskInterval(task);
  return interval !== null && interval.start.getTime() === interval.end.getTime();
}

export function dayLabels(range: GanttRange): string[] {
  const labels: string[] = [];
  for (let i = 0; i < range.days; i += 1) {
    const day = new Date(range.start.getTime() + i * DAY_MS);
    labels.push(`${String(day.getUTCDate()).padStart(2, '0')}/${String(day.getUTCMonth() + 1).padStart(2, '0')}`);
  }
  return labels;
}
