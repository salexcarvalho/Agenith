import { expect, test } from '@playwright/test';
import { apiGet, apiPost, signUpThroughUi } from './fixtures';

/** Feature 024 T011 found that a browser navigation to `/boards/:id` and `/tasks/:id` was served
 *  the proxied API JSON instead of the SPA, because those paths are both a client route and an API
 *  resource. It was fixed by hand and verified by hand — `validation-matrix.md` records the whole
 *  browser journey as manual. Nothing automated could see it: the component suite never reloads a
 *  real page. These are the assertions that would have caught it. */
test.describe('project → board → task, and every detail route survives a hard reload', () => {
  test('renders a seeded board and task, and re-renders them after a full page load', async ({ page }) => {
    await signUpThroughUi(page, 'journey');
    await expect(page.getByRole('navigation')).toBeVisible();

    const stamp = Date.now();
    const organization = await apiPost(page, '/organizations', { name: `E2E Org ${stamp}` });
    const workspaces = await apiGet(page, `/workspaces?organization_id=${organization.id}`);
    const project = await apiPost(page, '/projects', {
      workspace_id: workspaces[0].id,
      name: `E2E Project ${stamp}`,
      visibility: 'PRIVATE',
    });
    const boardName = `E2E Board ${stamp}`;
    const board = await apiPost(page, `/projects/${project.id}/boards`, { name: boardName });
    const taskTitle = `E2E Task ${stamp}`;
    const task = await apiPost(page, `/boards/${board.id}/tasks`, {
      title: taskTitle,
      column_id: board.columns[0].id,
    });

    // Client-side navigation first.
    await page.goto(`/boards/${board.id}`);
    await expect(page.getByText(boardName)).toBeVisible();

    // Then the document navigation that used to return raw API JSON.
    await page.reload();
    await expect(page.getByText(boardName)).toBeVisible();
    await expect(page.locator('body')).not.toContainText('"columns"');

    await page.goto(`/tasks/${task.id}`);
    await expect(page.getByRole('heading', { name: taskTitle })).toBeVisible();

    await page.reload();
    await expect(page.getByRole('heading', { name: taskTitle })).toBeVisible();
    await expect(page.locator('body')).not.toContainText('"board_id"');
  });
});
