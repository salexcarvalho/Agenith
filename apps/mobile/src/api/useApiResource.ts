import { useCallback, useEffect, useState } from 'react';
import { runClassified, type RequestState } from './errorHandling';

/**
 * Fetches `loader()` on mount/dependency change and exposes a `retry` that re-runs it (FR-012) —
 * plain state re-set, no app restart needed.
 */
export function useApiResource<T>(loader: () => Promise<T>, deps: unknown[]): RequestState<T> & { retry: () => void } {
  const [state, setState] = useState<RequestState<T>>({ status: 'loading' });
  const [attempt, setAttempt] = useState(0);

  const run = useCallback(() => {
    setState({ status: 'loading' });
    runClassified(loader).then(setState);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);

  return { ...state, retry: () => setAttempt((a) => a + 1) };
}
