import * as SecureStore from 'expo-secure-store';

const SESSION_TOKEN_KEY = 'agenith_session_token';
const CSRF_TOKEN_KEY = 'agenith_csrf_token';
const DEVICE_REGISTRATION_ID_KEY = 'agenith_device_registration_id';

export interface StoredSession {
  sessionToken: string;
  csrfToken: string;
}

export async function saveSession(session: StoredSession): Promise<void> {
  await SecureStore.setItemAsync(SESSION_TOKEN_KEY, session.sessionToken);
  await SecureStore.setItemAsync(CSRF_TOKEN_KEY, session.csrfToken);
}

export async function getSession(): Promise<StoredSession | null> {
  const [sessionToken, csrfToken] = await Promise.all([
    SecureStore.getItemAsync(SESSION_TOKEN_KEY),
    SecureStore.getItemAsync(CSRF_TOKEN_KEY),
  ]);
  if (!sessionToken || !csrfToken) return null;
  return { sessionToken, csrfToken };
}

export async function clearSession(): Promise<void> {
  await SecureStore.deleteItemAsync(SESSION_TOKEN_KEY);
  await SecureStore.deleteItemAsync(CSRF_TOKEN_KEY);
}

// The device's own DeviceRegistration id (020) — needed at sign-out time to revoke the right
// registration (FR-002). Not itself a secret, but kept in the same storage path as the session
// (secureStore.ts stays the sole module touching expo-secure-store, 018's structural test).
export async function saveDeviceRegistrationId(id: string): Promise<void> {
  await SecureStore.setItemAsync(DEVICE_REGISTRATION_ID_KEY, id);
}

export async function getDeviceRegistrationId(): Promise<string | null> {
  return SecureStore.getItemAsync(DEVICE_REGISTRATION_ID_KEY);
}

export async function clearDeviceRegistrationId(): Promise<void> {
  await SecureStore.deleteItemAsync(DEVICE_REGISTRATION_ID_KEY);
}
