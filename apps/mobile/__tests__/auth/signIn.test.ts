import { renderHook, waitFor, act } from '@testing-library/react-native';
import React from 'react';
import { AuthProvider, useAuth } from '../../src/auth/AuthProvider';
import { __resetSecureStore, __secureStoreSnapshot } from '../../__mocks__/expo-secure-store';

jest.mock('expo-secure-store');

function wrapper({ children }: { children: React.ReactNode }) {
  return React.createElement(AuthProvider, null, children);
}

describe('sign in', () => {
  beforeEach(() => {
    __resetSecureStore();
  });

  it('valid credentials: transitions to signedIn and persists the token via secureStore only (FR-001)', async () => {
    global.fetch = jest.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok', session_token: 'tok-123', csrf_token: 'csrf-123' }), { status: 200 }),
    );

    const { result } = await renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.status).toBe('signedOut'));

    await act(async () => {
      await result.current.signIn('user@example.com', 'password123');
    });

    expect(result.current.status).toBe('signedIn');
    expect(__secureStoreSnapshot()).toEqual({
      agenith_session_token: 'tok-123',
      agenith_csrf_token: 'csrf-123',
    });
  });

  it('invalid credentials: generic error, no email-existence distinction, stays signedOut (User Story 1 scenario 4)', async () => {
    global.fetch = jest.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: { error: { code: 'invalid_credentials' } } }), { status: 401 }),
    );

    const { result } = await renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.status).toBe('signedOut'));

    await expect(
      act(async () => {
        await result.current.signIn('user@example.com', 'wrong-password');
      }),
    ).rejects.toThrow();

    expect(result.current.status).toBe('signedOut');
    expect(__secureStoreSnapshot()).toEqual({});
  });
});
