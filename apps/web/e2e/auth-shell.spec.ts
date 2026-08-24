import { expect, test } from '@playwright/test';
import { signUpThroughUi } from './fixtures';

test.describe('sign-up through the real UI, then the shell it lands on', () => {
  test('registers, verifies by e-mail, signs in, and keeps the session across a hard reload', async ({ page }) => {
    await signUpThroughUi(page, 'shell');

    // The authenticated shell, not the auth screen.
    await expect(page.getByRole('navigation')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Log in' })).toHaveCount(0);

    // Feature 001, quickstart scenario 3 and feature 002: the session survives a real reload.
    await page.reload();
    await expect(page.getByRole('navigation')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Log in' })).toHaveCount(0);
  });

  test('switches locale and theme, and both survive a reload (feature 005)', async ({ page }) => {
    await signUpThroughUi(page, 'i18n');
    await expect(page.getByRole('navigation')).toBeVisible();

    const root = page.locator('html');
    const projectsLink = page.getByRole('link', { name: 'Projects' });
    await expect(projectsLink).toBeVisible();

    await page.getByLabel('Language').selectOption('pt-BR');
    await expect(page.getByRole('link', { name: 'Projetos' })).toBeVisible();
    await page.reload();
    await expect(page.getByRole('link', { name: 'Projetos' })).toBeVisible();

    // The theme control is a radio group, not a select — and the locale is pt-BR by now.
    await page.getByRole('radio', { name: 'Escuro' }).check();
    await expect(root).toHaveAttribute('data-theme', 'dark');
    await page.reload();
    await expect(root).toHaveAttribute('data-theme', 'dark');
  });
});
