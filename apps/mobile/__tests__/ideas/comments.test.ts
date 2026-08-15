import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import IdeaDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/[ideaId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('adding a comment appears in the thread (FR-004)', () => {
  it('posts the comment and refreshes the activity feed', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', ideaId: 'idea-1' });
    let commentPosted = false;

    global.fetch = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'POST' && url.includes('/comments')) {
        commentPosted = true;
        return jsonResponse({ id: 'c1', idea_id: 'idea-1', author_user_id: 'u1', body: 'Nice work', created_at: '' }, 201);
      }
      if (url.includes('/activity')) {
        return jsonResponse({
          events: commentPosted
            ? [{ type: 'comment', actor_user_id: 'u1', timestamp: new Date(1).toISOString(), data: { comment_id: 'c1', body: 'Nice work' } }]
            : [],
        });
      }
      return jsonResponse({ id: 'idea-1', project_id: 'proj-1', title: 'T', description: 'D', tags: [], state: 'DRAFT', created_by: 'u1', created_at: '', updated_at: '' });
    });

    await renderWithProviders(React.createElement(IdeaDetailScreen));

    await waitFor(() => expect(screen.getByTestId('idea-comment-input')).toBeTruthy());
    await fireEvent.changeText(screen.getByTestId('idea-comment-input'), 'Nice work');
    await fireEvent.press(screen.getByTestId('idea-comment-submit'));

    await waitFor(() => expect(screen.getByText('Nice work')).toBeTruthy());
  });
});
