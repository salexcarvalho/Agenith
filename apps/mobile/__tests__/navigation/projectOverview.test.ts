import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import ProjectOverviewScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('opening a Project reaches a minimal overview screen (FR-006)', () => {
  it('renders the project name once the workspace project list resolves', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockResolvedValue(
      new Response(
        JSON.stringify([{ id: 'proj-1', workspace_id: 'ws-1', name: 'Website Revamp', visibility: 'WORKSPACE', is_member: true }]),
        { status: 200 },
      ),
    );

    await renderWithProviders(React.createElement(ProjectOverviewScreen));

    await waitFor(() => expect(screen.getByTestId('project-name')).toBeTruthy());
    expect(screen.getByText('Website Revamp')).toBeTruthy();
  });

  it('shows a not-found state when the project id is not in the workspace list (non-enumeration)', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'missing' });
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }));

    await renderWithProviders(React.createElement(ProjectOverviewScreen));

    await waitFor(() => expect(screen.getByTestId('resource-error-not_found')).toBeTruthy());
  });
});
