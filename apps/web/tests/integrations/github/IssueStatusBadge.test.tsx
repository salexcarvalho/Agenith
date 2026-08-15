import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { IssueStatusBadge } from '../../../src/features/integrations/github/IssueStatusBadge';
import { renderWithProviders } from '../../test-utils';
import { mockGithubFetch } from './mockGithubFetch';

describe('IssueStatusBadge', () => {
  it('shows no-linked-issue message when none exists', async () => {
    mockGithubFetch();
    renderWithProviders(<IssueStatusBadge taskId="task1" />);
    expect(await screen.findByText('No linked GitHub issue yet.')).toBeTruthy();
  });

  it('shows the issue link and source-of-truth note when one exists', async () => {
    const state = mockGithubFetch();
    state.existingIssueStatus = {
      external_id: '42', external_url: 'https://github.com/x/y/issues/42', status: 'created', repository_link_id: 'link-1',
    };
    renderWithProviders(<IssueStatusBadge taskId="task1" />);
    expect(await screen.findByText(/#42/)).toBeTruthy();
    expect(screen.getByText(/source of truth/)).toBeTruthy();
  });
});
