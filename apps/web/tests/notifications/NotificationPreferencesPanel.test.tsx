import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { NotificationPreferencesPanel } from '../../src/features/notifications/NotificationPreferencesPanel';
import { renderWithProviders } from '../test-utils';
import { mockNotificationsFetch } from './mockNotificationsFetch';

describe('NotificationPreferencesPanel', () => {
  it('toggles a category email preference', async () => {
    const state = mockNotificationsFetch();
    state.preferences.push({ category: 'invitation_pending_approval', email_enabled: true });
    const user = userEvent.setup();
    renderWithProviders(<NotificationPreferencesPanel />);

    await screen.findByText('invitation_pending_approval');
    await user.click(screen.getByRole('button', { name: 'Disable email' }));

    expect(state.preferences[0].email_enabled).toBe(false);
  });
});
