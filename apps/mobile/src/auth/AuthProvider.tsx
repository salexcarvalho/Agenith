import React, { createContext, useContext, useEffect, useState } from 'react';
import * as client from '../api/client';
import { revokeDevice } from '../notifications/api';
import { clearDeviceRegistrationId, clearSession, getDeviceRegistrationId, getSession, saveSession } from './secureStore';

export type AuthStatus = 'loading' | 'signedOut' | 'signedIn';

interface AuthContextValue {
  status: AuthStatus;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');

  // Boot check: a stored token (T004) means "signed in" until a 401 says otherwise — this app
  // does not validate the token against the server on every launch, matching Decision 4's scope
  // (no extra network round-trip required beyond what each screen's own data fetch already does).
  useEffect(() => {
    getSession().then((session) => setStatus(session ? 'signedIn' : 'signedOut'));
  }, []);

  // A 401 from any API call (client.ts) means the server-side session is gone — clear local state
  // and drop back to sign-in (FR-004), regardless of which screen triggered it.
  useEffect(() => {
    return client.onUnauthorized(() => setStatus('signedOut'));
  }, []);

  const signIn = async (email: string, password: string) => {
    const result = await client.login(email, password);
    await saveSession({ sessionToken: result.session_token, csrfToken: result.csrf_token });
    setStatus('signedIn');
  };

  const signOut = async () => {
    // Best-effort: a failed server-side logout call (network blip, already-expired session)
    // must not block clearing the local token — the user still expects to be signed out.
    try {
      await client.logout();
    } catch {
      // ignored — local sign-out still proceeds below
    } finally {
      // Revoke this device's push registration on sign-out (020 FR-002) — best-effort, same as
      // logout above: a failed revoke call must not block the user from actually signing out.
      const deviceRegistrationId = await getDeviceRegistrationId();
      if (deviceRegistrationId) {
        try {
          await revokeDevice(deviceRegistrationId);
        } catch {
          // ignored
        }
        await clearDeviceRegistrationId();
      }

      await clearSession();
      setStatus('signedOut');
    }
  };

  return <AuthContext.Provider value={{ status, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within an AuthProvider');
  return context;
}
