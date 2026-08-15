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

describe('member without edit permission gets the same denial as Web (User Story 1 scenario 5)', () => {
  it('a 404 from the PATCH endpoint (006 non-enumeration denial) surfaces as a denial, never a silent success', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', ideaId: 'idea-1' });
    global.fetch = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'PATCH') {
        return jsonResponse({ error: { code: 'not_found' } }, 404);
      }
      if (url.includes('/activity')) return jsonResponse({ events: [] });
      return jsonResponse({ id: 'idea-1', project_id: 'proj-1', title: 'T', description: 'Original', tags: [], state: 'DRAFT', created_by: 'u1', created_at: '', updated_at: '' });
    });

    await renderWithProviders(React.createElement(IdeaDetailScreen));

    await waitFor(() => expect(screen.getByTestId('idea-edit-toggle')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('idea-edit-toggle'));
    await fireEvent.changeText(screen.getByTestId('idea-edit-description'), 'Attempted change');
    await fireEvent.press(screen.getByTestId('idea-edit-save'));

    await waitFor(() => expect(screen.getByTestId('idea-edit-denied')).toBeTruthy());
    // Still editing — the denial did not silently apply the change.
    expect(screen.getByTestId('idea-edit-description')).toBeTruthy();
  });
});
