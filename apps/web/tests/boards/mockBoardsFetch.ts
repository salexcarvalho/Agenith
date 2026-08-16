import type { BoardDto, TaskDto } from '../../src/features/boards/api/boardsClient';

interface MockBoardsState {
  boards: { id: string; name: string; created_at: string }[];
  boardsById: Record<string, BoardDto>;
  tasksByBoard: Record<string, TaskDto[]>;
}

/** Mocks `/projects/switcher` plus every Boards/Tasks endpoint this feature's screens use. */
export function mockBoardsFetch(projectId = 'p1'): MockBoardsState {
  const state: MockBoardsState = { boards: [], boardsById: {}, tasksByBoard: {} };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: projectId, name: 'P1', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
        { status: 200 },
      );
    }

    if (url.includes(`/projects/${projectId}/boards`) && method === 'GET') {
      return new Response(JSON.stringify({ boards: state.boards }), { status: 200 });
    }

    if (url.includes(`/projects/${projectId}/boards`) && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const id = `b${state.boards.length + 1}`;
      const board = { id, name: body.name, columns: [] };
      state.boards.push({ id, name: body.name, created_at: new Date(0).toISOString() });
      state.boardsById[id] = board;
      state.tasksByBoard[id] = [];
      return new Response(JSON.stringify(board), { status: 201 });
    }

    const boardMatch = url.match(/\/boards\/([^/]+)$/);
    if (boardMatch && method === 'GET') {
      return new Response(JSON.stringify(state.boardsById[boardMatch[1]]), { status: 200 });
    }

    const tasksMatch = url.match(/\/boards\/([^/]+)\/tasks$/);
    if (tasksMatch && method === 'GET') {
      return new Response(JSON.stringify(state.tasksByBoard[tasksMatch[1]] ?? []), { status: 200 });
    }

    if (tasksMatch && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const id = `t${(state.tasksByBoard[tasksMatch[1]] ?? []).length + 1}`;
      const now = new Date(0).toISOString();
      const task: TaskDto = {
        id, project_id: projectId, board_id: tasksMatch[1], column_id: body.column_id,
        title: body.title, description: body.description ?? null, priority: null, due_date: null,
        labels: [], task_type: 'TASK', idea_id: null, position: 'a', reporter_id: 'u1',
        assignee_ids: [], created_at: now, updated_at: now,
      };
      (state.tasksByBoard[tasksMatch[1]] ??= []).push(task);
      return new Response(JSON.stringify(task), { status: 201 });
    }

    const columnsMatch = url.match(/\/boards\/([^/]+)\/columns$/);
    if (columnsMatch && method === 'PATCH') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const board = state.boardsById[columnsMatch[1]];
      board.columns = body.columns.map((column: Partial<BoardDto['columns'][number]>, index: number) => ({
        id: column.id ?? `col-${index + 1}`,
        name: column.name,
        position: column.position ?? String.fromCharCode(97 + index),
        wip_limit: column.wip_limit ?? null,
      }));
      return new Response(JSON.stringify({ columns: board.columns }), { status: 200 });
    }

    const moveMatch = url.match(/\/tasks\/([^/]+)\/move$/);
    if (moveMatch && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      for (const boardId of Object.keys(state.tasksByBoard)) {
        const task = state.tasksByBoard[boardId].find((t) => t.id === moveMatch[1]);
        if (task) {
          task.column_id = body.column_id;
          task.position = body.position;
        }
      }
      return new Response(JSON.stringify({ id: moveMatch[1], column_id: body.column_id, position: body.position }), {
        status: 200,
      });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
