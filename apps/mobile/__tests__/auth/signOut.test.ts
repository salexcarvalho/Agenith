import { renderHook, waitFor, act } from '@testing-library/react-native';
import React from 'react';
import { AuthProvider, useAuth } from '../../src/auth/AuthProvider';
import { __resetSecureStore, __secureStoreSnapshot, setItemAsync } from '../../__mocks__/expo-secure-store';

jest.mock('expo-secure-store');

function wrapper({ children }: { children: React.ReactNode }) {
  return React.createElement(AuthProvider, null, children);
}

describe('sign out', () => {
  beforeEach(async () => {
    __resetSecureStore();
    await setItemAsync('agenith_session_token', 'tok-123');
    await setItemAsync('agenith_csrf_token', 'csrf-123');
  });

  it('clears the stored token and invalidates the server session via 002s existing logout call (FR-003)', async () => {
    const fetchMock = jest.fn().mockResolvedValue(new Response(JSON.stringify({ status: 'ok' }), { status: 200 }));
    global.fetch = fetchMock;

    const { result } = await renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.status).toBe('signedIn'));

    await act(async () => {
      await result.current.signOut();
    });

    expect(result.current.status).toBe('signedOut');
    expect(__secureStoreSnapshot()).toEqual({});
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/auth/logout'), expect.objectContaining({ method: 'POST' }));
  });

  it('clears the stored token even if the server logout call fails', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({}), { status: 500 }));

    const { result } = await renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.status).toBe('signedIn'));

    await act(async () => {
      await result.current.signOut();
    });

    expect(result.current.status).toBe('signedOut');
    expect(__secureStoreSnapshot()).toEqual({});
  });
});
