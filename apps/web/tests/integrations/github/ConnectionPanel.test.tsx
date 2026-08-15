import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ConnectionPanel } from '../../../src/features/integrations/github/ConnectionPanel';
import { renderWithProviders } from '../../test-utils';
import { mockGithubFetch } from './mockGithubFetch';

describe('ConnectionPanel', () => {
  it('connects and shows masked display, never the raw token', async () => {
    mockGithubFetch();
    const user = userEvent.setup();
    renderWithProviders(<ConnectionPanel orgId="org1" />);

    await user.type(screen.getByLabelText('Personal access token'), 'ghp_secretvalue');
    await user.click(screen.getByRole('button', { name: 'Connect' }));

    expect(await screen.findByText(/octocat-org/)).toBeTruthy();
    expect(screen.queryByText('ghp_secretvalue')).toBeNull();
  });

  it('shows an error when the token is rejected', async () => {
    const state = mockGithubFetch();
    state.connectShouldFail = true;
    const user = userEvent.setup();
    renderWithProviders(<ConnectionPanel orgId="org1" />);

    await user.type(screen.getByLabelText('Personal access token'), 'bad-token');
    await user.click(screen.getByRole('button', { name: 'Connect' }));

    expect(await screen.findByText('This token could not be verified with GitHub.')).toBeTruthy();
  });
});
