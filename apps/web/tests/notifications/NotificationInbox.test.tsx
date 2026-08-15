import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { NotificationInbox } from '../../src/features/notifications/NotificationInbox';
import { renderWithProviders } from '../test-utils';
import { mockNotificationsFetch } from './mockNotificationsFetch';

describe('NotificationInbox', () => {
  it('lists notifications and marks one read', async () => {
    const state = mockNotificationsFetch();
    state.notifications.push({
      id: 'n1', event_type: 'invitation_pending_approval', content_snapshot: {}, read: false,
      created_at: new Date(0).toISOString(),
    });
    const user = userEvent.setup();
    renderWithProviders(<NotificationInbox />);

    await screen.findByText('invitation_pending_approval');
    await user.click(screen.getByRole('button', { name: 'Mark read' }));

    expect(state.notifications[0].read).toBe(true);
  });

  it('shows empty state with no notifications', async () => {
    mockNotificationsFetch();
    renderWithProviders(<NotificationInbox />);
    expect(await screen.findByText('No notifications yet.')).toBeTruthy();
  });
});
