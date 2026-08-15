import { clearSession, getSession } from '../auth/secureStore';
import { API_BASE_URL } from './config';

export type ApiErrorKind = 'unauthorized' | 'not_found' | 'server_error' | 'network_error' | 'conflict' | 'unknown';

export class ApiError extends Error {
  constructor(
    public readonly kind: ApiErrorKind,
    public readonly status?: number,
    /** The backend's `detail.error.code` (e.g. "wip_limit_exceeded"), when the response body carries one. */
    public readonly code?: string,
  ) {
    super(kind);
  }
}

type UnauthorizedListener = () => void;
const unauthorizedListeners: UnauthorizedListener[] = [];

export function onUnauthorized(listener: UnauthorizedListener): () => void {
  unauthorizedListeners.push(listener);
  return () => {
    const index = unauthorizedListeners.indexOf(listener);
    if (index !== -1) unauthorizedListeners.splice(index, 1);
  };
}

function classifyStatus(status: number): ApiErrorKind {
  if (status === 401) return 'unauthorized';
  if (status === 404) return 'not_found';
  if (status === 409) return 'conflict';
  if (status >= 500) return 'server_error';
  return 'unknown';
}

export interface ApiRequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  body?: unknown;
  /** Skip attaching the stored session — used only for the login call itself. */
  skipAuth?: boolean;
}

/**
 * The shared API client. Calls only 002/003's existing endpoints (contracts/mobile-consumed-api.md)
 * — no mobile-specific backend routes. Since `get_current_session()`/`verify_csrf()` on the backend
 * read only cookies (no bearer-token fallback), the session/csrf tokens stored by secureStore.ts are
 * replayed here as a manually-built `Cookie` header plus `X-CSRF-Token`.
 */
export async function apiFetch<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { method = 'GET', body, skipAuth = false } = options;
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };

  if (!skipAuth) {
    const session = await getSession();
    if (session) {
      headers.Cookie = `agenith_session=${session.sessionToken}; agenith_csrf=${session.csrfToken}`;
      if (method !== 'GET') {
        headers['X-CSRF-Token'] = session.csrfToken;
      }
    }
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError('network_error');
  }

  if (!response.ok) {
    const kind = classifyStatus(response.status);
    if (kind === 'unauthorized' && !skipAuth) {
      await clearSession();
      unauthorizedListeners.forEach((listener) => listener());
    }
    let code: string | undefined;
    try {
      const body = await response.clone().json();
      code = body?.error?.code ?? body?.detail?.error?.code;
    } catch {
      // response had no JSON body
    }
    throw new ApiError(kind, response.status, code);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export interface LoginResponse {
  status: string;
  session_token: string;
  csrf_token: string;
}

export function login(email: string, password: string): Promise<LoginResponse> {
  return apiFetch<LoginResponse>('/auth/login', {
    method: 'POST',
    body: { email, password },
    skipAuth: true,
  });
}

export function logout(): Promise<{ status: string }> {
  return apiFetch('/auth/logout', { method: 'POST' });
}

export interface PreferencesResponse {
  locale: string;
  theme: string;
}

export function getPreferences(): Promise<PreferencesResponse> {
  return apiFetch('/users/me/preferences');
}

export interface OrganizationResponse {
  id: string;
  name: string;
}

export function listOrganizations(): Promise<OrganizationResponse[]> {
  return apiFetch('/organizations');
}

export interface WorkspaceResponse {
  id: string;
  organization_id: string;
  name: string;
  is_default: boolean;
  archived_at: string | null;
}

export function listWorkspaces(organizationId: string): Promise<WorkspaceResponse[]> {
  return apiFetch(`/workspaces?organization_id=${organizationId}`);
}

export interface ProjectResponse {
  id: string;
  workspace_id: string;
  name: string;
  visibility: string;
  is_member?: boolean;
}

export function listWorkspaceProjects(workspaceId: string): Promise<ProjectResponse[]> {
  return apiFetch(`/projects/workspaces/${workspaceId}/projects`);
}

export async function getProject(workspaceId: string, projectId: string): Promise<ProjectResponse | undefined> {
  const projects = await listWorkspaceProjects(workspaceId);
  return projects.find((p) => p.id === projectId);
}
