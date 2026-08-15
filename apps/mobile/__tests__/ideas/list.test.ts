import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import IdeasListScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('Ideas list matches the account\'s Web view (FR-001)', () => {
  it('lists exactly the Ideas the API returns for the Project', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          ideas: [
            { id: 'idea-1', title: 'Faster onboarding', state: 'DRAFT', tags: [], created_by: 'u1', created_at: new Date(0).toISOString() },
            { id: 'idea-2', title: 'Dark mode', state: 'REVIEW', tags: [], created_by: 'u1', created_at: new Date(0).toISOString() },
          ],
        }),
        { status: 200 },
      ),
    );

    await renderWithProviders(React.createElement(IdeasListScreen));

    await waitFor(() => expect(screen.getByText('Faster onboarding')).toBeTruthy());
    expect(screen.getByText('Dark mode')).toBeTruthy();
  });
});
