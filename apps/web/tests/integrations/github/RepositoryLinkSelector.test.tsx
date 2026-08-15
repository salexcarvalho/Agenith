import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { RepositoryLinkSelector } from '../../../src/features/integrations/github/RepositoryLinkSelector';
import { renderWithProviders } from '../../test-utils';
import { mockGithubFetch } from './mockGithubFetch';

describe('RepositoryLinkSelector', () => {
  it('links a repository and lists it', async () => {
    mockGithubFetch();
    const user = userEvent.setup();
    renderWithProviders(<RepositoryLinkSelector projectId="proj1" />);

    await screen.findByText('No repositories linked yet.');
    await user.type(screen.getByLabelText('Repository owner'), 'octocat');
    await user.type(screen.getByLabelText('Repository name'), 'hello-world');
    await user.click(screen.getByRole('button', { name: 'Link repository' }));

    expect(await screen.findByText('octocat/hello-world')).toBeTruthy();
  });
});
