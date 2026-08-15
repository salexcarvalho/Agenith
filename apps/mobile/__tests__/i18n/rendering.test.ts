import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import { PreferencesHarness } from '../testUtils/Harness';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-secure-store');

describe('pt-BR account preference renders pt-BR UI text (FR-008, SC-005)', () => {
  it('applies the server-side locale preference once signed in', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ locale: 'pt-BR', theme: 'light' }), { status: 200 }));

    await renderWithProviders(React.createElement(PreferencesHarness, { signedIn: true }));

    await waitFor(() => expect(screen.getByTestId('login-title').props.children).toBe('Entrar'));
  });
});
