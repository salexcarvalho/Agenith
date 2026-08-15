import { ApiError, type ApiErrorKind } from './client';

export type RequestState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; kind: ApiErrorKind };

/**
 * Classifies any error thrown by client.ts's apiFetch into a distinguishable state
 * (FR-011): connectivity loss ('network_error'), "no access" ('not_found'), "unexpected error"
 * ('server_error'), or 'unauthorized'. Non-ApiError throws fall back to 'unknown' rather than
 * crashing the UI.
 */
export function classifyError(error: unknown): ApiErrorKind {
  if (error instanceof ApiError) return error.kind;
  return 'unknown';
}

/**
 * Runs an API call and resolves to a classified RequestState instead of throwing. Calling this
 * again (e.g. from a "Retry" button) is the retry mechanism (FR-012) — no app restart needed,
 * since it is a plain re-invocation with no persisted failure state.
 */
export async function runClassified<T>(operation: () => Promise<T>): Promise<RequestState<T>> {
  try {
    return { status: 'success', data: await operation() };
  } catch (error) {
    return { status: 'error', kind: classifyError(error) };
  }
}
