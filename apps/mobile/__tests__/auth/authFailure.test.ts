import { renderHook, waitFor, act } from '@testing-library/react-native';
import React from 'react';
import { AuthProvider, useAuth } from '../../src/auth/AuthProvider';
import { listOrganizations } from '../../src/api/client';
import { __resetSecureStore, __secureStoreSnapshot, setItemAsync } from '../../__mocks__/expo-secure-store';

jest.mock('expo-secure-store');

function wrapper({ children }: { children: React.ReactNode }) {
  return React.createElement(AuthProvider, null, children);
}

describe('auth failure on any API call', () => {
  beforeEach(async () => {
    __resetSecureStore();
    await setItemAsync('agenith_session_token', 'tok-123');
    await setItemAsync('agenith_csrf_token', 'csrf-123');
  });

  it('a mocked 401 on a non-auth call clears the stored token and drops status to signedOut (FR-004, CHK005)', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'session_expired' }), { status: 401 }));

    const { result } = await renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.status).toBe('signedIn'));

    await act(async () => {
      await expect(listOrganizations()).rejects.toThrow();
    });

    await waitFor(() => expect(result.current.status).toBe('signedOut'));
    expect(__secureStoreSnapshot()).toEqual({});
  });
});
