import { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import type { Messages } from '../i18n/messages';
import { Button } from './Button';

interface ScreenErrorBoundaryProps {
  children: ReactNode;
  /** Changes when the route changes, so a failed screen does not stay failed after leaving it. */
  resetKey: string;
  t: Messages;
}

interface ScreenErrorBoundaryState {
  error: Error | null;
}

/** A dynamic import fails when the chunk it asks for is no longer on the server — the usual
 *  cause is a deploy landing while this tab stayed open, since chunk filenames are hashed.
 *  Retrying the import cannot help there; only a fresh document can. */
function isStaleChunkError(error: Error): boolean {
  const message = `${error.name} ${error.message}`;
  return (
    /dynamically imported module/i.test(message) ||
    /Importing a module script failed/i.test(message) ||
    /ChunkLoadError/i.test(message)
  );
}

/** Catches render-time failures of a lazily loaded screen.
 *
 *  Route-level code splitting means a screen can now fail to *arrive*, not just to render.
 *  Without a boundary React unmounts the whole tree on that throw and the user is left with a
 *  blank document and no way back — the shell, the navigation and the sign-out control all go
 *  with it. This keeps the shell standing and scopes the failure to the content column. */
export class ScreenErrorBoundary extends Component<ScreenErrorBoundaryProps, ScreenErrorBoundaryState> {
  state: ScreenErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ScreenErrorBoundaryState {
    return { error };
  }

  componentDidUpdate(previous: ScreenErrorBoundaryProps) {
    if (previous.resetKey !== this.props.resetKey && this.state.error) {
      this.setState({ error: null });
    }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Kept as console output rather than swallowed: this is the only trace an operator of a
    // self-hosted install gets when a screen fails to load.
    console.error('[agenith] screen failed to render', error, info.componentStack);
  }

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;

    const { t } = this.props;
    const stale = isStaleChunkError(error);

    return (
      <section className="screen-error" role="alert">
        <h1>{t.screenErrorTitle}</h1>
        <p>{stale ? t.screenErrorStale : t.screenErrorGeneric}</p>
        {stale ? (
          <Button onClick={() => window.location.reload()}>{t.screenErrorReload}</Button>
        ) : (
          <Button onClick={() => this.setState({ error: null })}>{t.screenErrorRetry}</Button>
        )}
      </section>
    );
  }
}
