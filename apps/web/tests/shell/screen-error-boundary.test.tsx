import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';
import { ScreenErrorBoundary } from '../../src/ui/ScreenErrorBoundary';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders } from '../test-utils';

const t = messages['en-US'];

function Boom({ error }: { error: Error }): never {
  throw error;
}

/** Route-level code splitting means a screen can fail to *arrive*, not just to render. Without
 *  a boundary that throw unmounts the whole tree — shell, navigation and sign-out included. */
describe('ScreenErrorBoundary keeps the shell standing when a screen fails', () => {
  beforeEach(() => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('offers a reload when the chunk is gone, which is what a mid-session deploy looks like', () => {
    const staleChunk = new Error('Failed to fetch dynamically imported module: /assets/Boards-a1b2.js');

    renderWithProviders(
      <ScreenErrorBoundary resetKey="/boards" t={t}>
        <Boom error={staleChunk} />
      </ScreenErrorBoundary>,
    );

    expect(screen.getByRole('alert')).toBeTruthy();
    expect(screen.getByText(t.screenErrorStale)).toBeTruthy();
    expect(screen.getByRole('button', { name: t.screenErrorReload })).toBeTruthy();
    expect(screen.queryByRole('button', { name: t.screenErrorRetry })).toBeNull();
  });

  it('offers a retry for an ordinary render failure, where a reload would be overkill', () => {
    renderWithProviders(
      <ScreenErrorBoundary resetKey="/boards" t={t}>
        <Boom error={new Error('cannot read property of undefined')} />
      </ScreenErrorBoundary>,
    );

    expect(screen.getByText(t.screenErrorGeneric)).toBeTruthy();
    expect(screen.getByRole('button', { name: t.screenErrorRetry })).toBeTruthy();
  });

  it('clears the failure when the route changes, so a broken screen does not follow the user', () => {
    const { rerender } = renderWithProviders(
      <ScreenErrorBoundary resetKey="/boards" t={t}>
        <Boom error={new Error('boom')} />
      </ScreenErrorBoundary>,
    );

    expect(screen.getByRole('alert')).toBeTruthy();

    rerender(
      <ScreenErrorBoundary resetKey="/tasks" t={t}>
        <p>Tasks screen</p>
      </ScreenErrorBoundary>,
    );

    expect(screen.queryByRole('alert')).toBeNull();
    expect(screen.getByText('Tasks screen')).toBeTruthy();
  });

  it('renders its children untouched when nothing throws', () => {
    renderWithProviders(
      <ScreenErrorBoundary resetKey="/boards" t={t}>
        <p>Boards screen</p>
      </ScreenErrorBoundary>,
    );

    expect(screen.getByText('Boards screen')).toBeTruthy();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('keeps the retry actionable: dismissing the error re-renders the child', async () => {
    const user = userEvent.setup();
    let shouldThrow = true;
    function Flaky() {
      if (shouldThrow) throw new Error('transient');
      return <p>Recovered</p>;
    }

    renderWithProviders(
      <ScreenErrorBoundary resetKey="/boards" t={t}>
        <Flaky />
      </ScreenErrorBoundary>,
    );

    shouldThrow = false;
    await user.click(screen.getByRole('button', { name: t.screenErrorRetry }));

    expect(screen.getByText('Recovered')).toBeTruthy();
  });
});
