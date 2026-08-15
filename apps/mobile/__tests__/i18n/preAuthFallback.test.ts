import { screen } from '@testing-library/react-native';
import React from 'react';
import { PreferencesHarness } from '../testUtils/Harness';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-secure-store');
jest.mock('../../src/i18n/deviceLocale');
const { __setDeviceLocaleTag } = jest.requireMock('../../src/i18n/deviceLocale') as typeof import('../../src/i18n/__mocks__/deviceLocale');

describe('pre-auth screens fall back to device system language (FR-010)', () => {
  it('device locale pt-BR renders pt-BR before any sign-in / preference sync', async () => {
    __setDeviceLocaleTag('pt-BR');

    await renderWithProviders(React.createElement(PreferencesHarness, { signedIn: false }));

    expect(screen.getByTestId('login-title').props.children).toBe('Entrar');
  });

  it('an unsupported device locale falls back to the default (en-US)', async () => {
    __setDeviceLocaleTag('fr-FR');

    await renderWithProviders(React.createElement(PreferencesHarness, { signedIn: false }));

    expect(screen.getByTestId('login-title').props.children).toBe('Log in');
  });
});
