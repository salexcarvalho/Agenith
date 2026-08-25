import { usePreferencesContext } from './PreferencesProvider';

/**
 * Locale and theme preference, persisted to the backend when authenticated.
 * For unauthenticated users, changes are session-scoped only.
 *
 * Hydration and persistence live in `PreferencesProvider`, not here: when this hook owned them,
 * each consumer hydrated independently and their responses raced each other's writes.
 */
export function usePreferences() {
  return usePreferencesContext();
}
