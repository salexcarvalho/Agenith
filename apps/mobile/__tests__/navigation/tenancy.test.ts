import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import OrganizationsScreen from '../../app/(tabs)/organizations/index';
import WorkspacesScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/index';
import ProjectsScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe('tenancy-accurate navigation (FR-005, SC-003, CHK004)', () => {
  it('organizations screen lists exactly the memberships the API returns', async () => {
    global.fetch = jest.fn().mockImplementation(() =>
      jsonResponse([
        { id: 'org-1', name: 'Acme' },
        { id: 'org-2', name: 'Globex' },
      ]),
    );

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByText('Acme')).toBeTruthy());
    expect(screen.getByText('Globex')).toBeTruthy();
    expect(screen.queryByText('Initech')).toBeNull();
  });

  it('workspaces screen lists exactly the workspaces of the given organization', async () => {
    __setMockParams({ orgId: 'org-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      expect(url).toContain('organization_id=org-1');
      return jsonResponse([{ id: 'ws-1', organization_id: 'org-1', name: 'Engineering', is_default: true, archived_at: null }]);
    });

    await renderWithProviders(React.createElement(WorkspacesScreen));

    await waitFor(() => expect(screen.getByText('Engineering')).toBeTruthy());
  });

  it('projects screen lists exactly the projects of the given workspace', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      expect(url).toContain('/projects/workspaces/ws-1/projects');
      return jsonResponse([{ id: 'proj-1', workspace_id: 'ws-1', name: 'Website Revamp', visibility: 'WORKSPACE', is_member: true }]);
    });

    await renderWithProviders(React.createElement(ProjectsScreen));

    await waitFor(() => expect(screen.getByText('Website Revamp')).toBeTruthy());
  });
});
