import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import NewIdeaScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/new';
import IdeaDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/[ideaId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('create/edit submitted through the existing 006 API (FR-003, SC-001, CHK001)', () => {
  it('create posts to /projects/{id}/ideas with the entered title', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    const fetchMock = jest.fn().mockImplementation((url: string, init: RequestInit) => {
      expect(url).toContain('/projects/proj-1/ideas');
      expect(init.method).toBe('POST');
      const body = JSON.parse(init.body as string);
      expect(body.title).toBe('New feature idea');
      return jsonResponse({ id: 'idea-9', project_id: 'proj-1', title: body.title, description: null, tags: [], state: 'DRAFT', created_by: 'u1', created_at: '', updated_at: '' }, 201);
    });
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(NewIdeaScreen));

    await fireEvent.changeText(screen.getByTestId('idea-title-input'), 'New feature idea');
    await fireEvent.press(screen.getByTestId('idea-create-submit'));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
  });

  it('edit patches /ideas/{id} with the updated description', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', ideaId: 'idea-1' });
    const fetchMock = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'PATCH') {
        expect(url).toContain('/ideas/idea-1');
        const body = JSON.parse(init.body as string);
        expect(body.description).toBe('Updated text');
        return jsonResponse({ id: 'idea-1', project_id: 'proj-1', title: 'T', description: 'Updated text', tags: [], state: 'DRAFT', created_by: 'u1', created_at: '', updated_at: '' });
      }
      if (url.includes('/activity')) return jsonResponse({ events: [] });
      return jsonResponse({ id: 'idea-1', project_id: 'proj-1', title: 'T', description: 'Original', tags: [], state: 'DRAFT', created_by: 'u1', created_at: '', updated_at: '' });
    });
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(IdeaDetailScreen));

    await waitFor(() => expect(screen.getByTestId('idea-edit-toggle')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('idea-edit-toggle'));
    await fireEvent.changeText(screen.getByTestId('idea-edit-description'), 'Updated text');
    await fireEvent.press(screen.getByTestId('idea-edit-save'));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/ideas/idea-1'), expect.objectContaining({ method: 'PATCH' })));
  });
});
