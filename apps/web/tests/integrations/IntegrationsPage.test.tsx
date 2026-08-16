import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { IntegrationsPage } from '../../src/features/integrations/IntegrationsPage';
import { renderWithProviders } from '../test-utils';
import { mockGithubFetch } from './github/mockGithubFetch';

function mockIntegrationsPageFetch() {
  const github = mockGithubFetch();
  const originalFetch = global.fetch;
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: 'p1', name: 'P1', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
        { status: 200 },
      );
    }
    return originalFetch(input, init);
  }) as typeof fetch;
  return github;
}

describe('IntegrationsPage (feature 023 — components existed, were never wired into navigation)', () => {
  it('renders the repository link selector for the current project', async () => {
    mockIntegrationsPageFetch();
    const user = userEvent.setup();
    renderWithProviders(<IntegrationsPage />);

    await screen.findByText('No repositories linked yet.');
    await user.type(screen.getByLabelText('Repository owner'), 'octocat');
    await user.type(screen.getByLabelText('Repository name'), 'hello-world');
    await user.click(screen.getByRole('button', { name: 'Link repository' }));

    expect(await screen.findByText('octocat/hello-world')).toBeTruthy();
  });
});
