import { resolveDeepLinkPath } from '../../src/notifications/deepLink';

describe('deep link payload resolves to correct entity/screen (FR-010, SC-005)', () => {
  it('resolves an idea deep link to the idea detail screen', () => {
    expect(resolveDeepLinkPath({ entity_type: 'idea', entity_id: 'idea-1', project_id: 'proj-1' })).toBe(
      '/organizations/_/workspaces/_/projects/proj-1/ideas/idea-1',
    );
  });

  it('resolves a task deep link to the task detail screen', () => {
    expect(resolveDeepLinkPath({ entity_type: 'task', entity_id: 'task-1', project_id: 'proj-1' })).toBe(
      '/organizations/_/workspaces/_/projects/proj-1/boards/_/tasks/task-1',
    );
  });

  it('resolves an approval deep link to the approval detail screen', () => {
    expect(resolveDeepLinkPath({ entity_type: 'approval', entity_id: 'req-1', project_id: 'proj-1' })).toBe(
      '/organizations/_/workspaces/_/projects/proj-1/approvals/req-1',
    );
  });

  it('falls back to the project overview for an unknown entity type, not the default landing screen', () => {
    expect(resolveDeepLinkPath({ entity_type: 'unknown', entity_id: 'x', project_id: 'proj-1' })).toBe(
      '/organizations/_/workspaces/_/projects/proj-1',
    );
  });
});
