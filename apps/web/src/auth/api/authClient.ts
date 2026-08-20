export type AuthErrorCode =
  | 'invalid_credentials'
  | 'invalid_current_password'
  | 'email_not_verified'
  | 'account_deactivated'
  | 'last_active_owner'
  | 'confirmation_mismatch'
  | 'token_invalid'
  | 'password_policy_violation'
  | 'rate_limited'
  | 'social_login_unavailable'
  | 'invalid_state'
  | 'provider_error'
  | 'unknown_error';

export class AuthApiError extends Error {
  constructor(
    public readonly code: AuthErrorCode,
    public readonly status: number,
    public readonly organizationIds?: string[],
  ) {
    super(code);
  }
}

function readCsrfCookie(): string | undefined {
  return document.cookie
    .split('; ')
    .find((row) => row.startsWith('agenith_csrf='))
    ?.split('=')[1];
}

async function authFetch(path: string, body: unknown, method = 'POST'): Promise<unknown> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  const csrfToken = readCsrfCookie();
  if (method !== 'GET' && csrfToken) {
    headers['X-CSRF-Token'] = csrfToken;
  }

  const response = await fetch(`/auth${path}`, {
    method,
    credentials: 'include',
    headers,
    body: method === 'GET' ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    let code: AuthErrorCode = 'unknown_error';
    let organizationIds: string[] | undefined;
    try {
      const errorBody = await response.json();
      code = errorBody?.detail?.error?.code ?? 'unknown_error';
      organizationIds = errorBody?.detail?.error?.organization_ids;
    } catch {
      // response had no JSON body
    }
    throw new AuthApiError(code, response.status, organizationIds);
  }

  return response.status === 204 ? undefined : response.json();
}

export function register(email: string, password: string) {
  return authFetch('/register', { email, password }) as Promise<{
    status: string;
    verification_required: boolean;
  }>;
}

export function verifyEmail(token: string) {
  return authFetch('/verify-email', { token }) as Promise<{ status: string }>;
}

export function login(email: string, password: string) {
  return authFetch('/login', { email, password }) as Promise<{
    status: string;
    session_token: string;
    csrf_token: string;
  }>;
}

/** Feature 036 — Google social login. */
export function googleLoginStart() {
  return authFetch('/google/start', undefined) as Promise<{ authorization_url: string }>;
}

export function googleLoginCallback(state: string, code: string) {
  return authFetch('/google/callback', { state, code }) as Promise<{
    status: string;
    outcome: string;
    session_token: string;
    csrf_token: string;
  }>;
}

export function logout() {
  return authFetch('/logout', undefined) as Promise<{ status: string }>;
}

export function logoutAll() {
  return authFetch('/logout-all', undefined) as Promise<{ status: string }>;
}

export function requestPasswordReset(email: string) {
  return authFetch('/password-reset/request', { email }) as Promise<{ status: string }>;
}

export function confirmPasswordReset(token: string, newPassword: string) {
  return authFetch('/password-reset/confirm', {
    token,
    new_password: newPassword,
  }) as Promise<{ status: string }>;
}

export interface SessionInfo {
  id: string;
  created_at: string;
  last_used_at: string;
  client_descriptor: string | null;
  is_current: boolean;
}

export async function listSessions(): Promise<SessionInfo[]> {
  const response = await fetch('/auth/sessions', { credentials: 'include' });
  if (!response.ok) {
    throw new AuthApiError('unknown_error', response.status);
  }
  const body = await response.json();
  return body.sessions;
}

export function revokeSession(sessionId: string) {
  return authFetch(`/sessions/${sessionId}`, undefined, 'DELETE') as Promise<{ status: string }>;
}

export function changePassword(currentPassword: string, newPassword: string) {
  return authFetch('/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  }) as Promise<{ status: string }>;
}

export function deactivateAccount() {
  return authFetch('/account/deactivate', undefined) as Promise<void>;
}

export function reactivateAccount(email: string) {
  return authFetch('/account/reactivate', { email }) as Promise<void>;
}

export function deleteAccount(confirmation: string) {
  return authFetch('/account/delete', { confirmation }) as Promise<void>;
}
