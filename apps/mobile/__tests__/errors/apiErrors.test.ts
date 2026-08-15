import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import OrganizationsScreen from '../../app/(tabs)/organizations/index';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('4xx/5xx render distinguishable states (FR-011)', () => {
  it('a mocked 5xx renders the "unexpected error" state', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({}), { status: 500 }));

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByTestId('resource-error-server_error')).toBeTruthy());
    expect(screen.getByText('Unexpected error. Please try again.')).toBeTruthy();
  });

  it('a mocked 404 renders the "no access" state, distinct from the 5xx state', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({}), { status: 404 }));

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByTestId('resource-error-not_found')).toBeTruthy());
    expect(screen.getByText("You don't have access to this.")).toBeTruthy();
    expect(screen.queryByTestId('resource-error-server_error')).toBeNull();
  });
});
