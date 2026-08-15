import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import OrganizationsScreen from '../../app/(tabs)/organizations/index';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('zero-Organization account shows a defined empty state, not blank (FR-007)', () => {
  it('renders the empty-state message when the API returns no organizations', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }));

    await renderWithProviders(React.createElement(OrganizationsScreen));

    await waitFor(() => expect(screen.getByTestId('resource-empty')).toBeTruthy());
    expect(screen.getByText("You don't belong to any organization yet.")).toBeTruthy();
  });
});
