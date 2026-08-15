import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import OrganizationsScreen from '../../app/(tabs)/organizations/index';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('retry after a transient error succeeds without an app restart (FR-012)', () => {
  it('tapping Retry re-runs the request and renders the recovered data', async () => {
    const fetchMock = jest
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({}), { status: 500 }))
      .mockResolvedValueOnce(new Response(JSON.stringify([{ id: 'org-1', name: 'Acme' }]), { status: 200 }));
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByTestId('resource-error-server_error')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('resource-retry'));

    await waitFor(() => expect(screen.getByText('Acme')).toBeTruthy());
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
