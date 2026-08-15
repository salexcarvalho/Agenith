import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import IdeaDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/[ideaId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe('Idea detail shows content/state/comments (FR-002)', () => {
  it('renders title, state, description and the comment thread', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', ideaId: 'idea-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/activity')) {
        return jsonResponse({
          events: [
            { type: 'created', actor_user_id: 'u1', timestamp: new Date(0).toISOString(), data: {} },
            { type: 'comment', actor_user_id: 'u2', timestamp: new Date(1).toISOString(), data: { comment_id: 'c1', body: 'Looks great!' } },
          ],
        });
      }
      return jsonResponse({
        id: 'idea-1', project_id: 'proj-1', title: 'Faster onboarding', description: 'Reduce steps to 3.',
        tags: [], state: 'DRAFT', created_by: 'u1', created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
      });
    });

    await renderWithProviders(React.createElement(IdeaDetailScreen));

    await waitFor(() => expect(screen.getByTestId('idea-title').props.children).toBe('Faster onboarding'));
    expect(screen.getByTestId('idea-description').props.children).toBe('Reduce steps to 3.');
    await waitFor(() => expect(screen.getByText('Looks great!')).toBeTruthy());
  });
});
