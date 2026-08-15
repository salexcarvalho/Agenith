import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import OrganizationsScreen from '../../app/(tabs)/organizations/index';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('simulated offline shows a clear connectivity-error indicator (FR-011, SC-004)', () => {
  it('a fetch that throws (network failure) renders the offline state, not a crash or blank screen', async () => {
    global.fetch = jest.fn().mockRejectedValue(new TypeError('Network request failed'));

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByTestId('resource-error-network_error')).toBeTruthy());
    expect(screen.getByText('You appear to be offline.')).toBeTruthy();
  });
});
