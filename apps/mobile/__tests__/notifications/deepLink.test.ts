import { resolveDeepLinkPath } from '../../src/notifications/deepLink';

describe('deep link payload resolves to correct entity/screen (FR-010, SC-005)', () => {
  beforeEach(() => {
    global.fetch = jest.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('/projects/switcher')) return new Response(JSON.stringify([{ id: 'proj-1', workspace_id: 'ws-1' }]), { status: 200 });
      if (url.includes('/workspaces/ws-1')) return new Response(JSON.stringify({ id: 'ws-1', organization_id: 'org-1' }), { status: 200 });
      if (url.includes('/tasks/task-1')) return new Response(JSON.stringify({ id: 'task-1', board_id: 'board-1' }), { status: 200 });
      return new Response(null, { status: 404 });
    }) as jest.Mock;
  });
  it('resolves an idea deep link to the idea detail screen', async () => {
    await expect(resolveDeepLinkPath({ entity_type: 'idea', entity_id: 'idea-1', project_id: 'proj-1' })).resolves.toBe(
      '/organizations/org-1/workspaces/ws-1/projects/proj-1/ideas/idea-1',
    );
  });

  it('resolves a task deep link to the task detail screen', async () => {
    await expect(resolveDeepLinkPath({ entity_type: 'task', entity_id: 'task-1', project_id: 'proj-1' })).resolves.toBe(
      '/organizations/org-1/workspaces/ws-1/projects/proj-1/boards/board-1/tasks/task-1',
    );
  });

  it('resolves an approval deep link to the approval detail screen', async () => {
    await expect(resolveDeepLinkPath({ entity_type: 'approval', entity_id: 'req-1', project_id: 'proj-1' })).resolves.toBe(
      '/organizations/org-1/workspaces/ws-1/projects/proj-1/approvals/req-1',
    );
  });

  it('falls back to the project overview for an unknown entity type, not the default landing screen', async () => {
    await expect(resolveDeepLinkPath({ entity_type: 'unknown', entity_id: 'x', project_id: 'proj-1' })).resolves.toBe(
      '/organizations/org-1/workspaces/ws-1/projects/proj-1',
    );
  });
});
