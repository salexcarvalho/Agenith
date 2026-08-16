import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { OwnershipTransferDialog } from '../../src/features/members/OwnershipTransferDialog';
import { renderWithProviders } from '../test-utils';

const MEMBERS = [
  { user_id: 'u1', email: 'owner@example.com', role: 'OWNER', lifecycle_state: 'active' as const, lifecycle_changed_at: null },
  { user_id: 'u2', email: 'member@example.com', role: 'MEMBER', lifecycle_state: 'active' as const, lifecycle_changed_at: null },
];

function mockTransferFetch(options: { selfError?: boolean } = {}) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url === '/organizations/org-1/ownership-transfer' && init?.method === 'POST') {
      if (options.selfError) {
        return new Response(
          JSON.stringify({ detail: { error: { code: 'self_transfer' } } }),
          { status: 422 },
        );
      }
      return new Response(null, { status: 204 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('OwnershipTransferDialog (feature 025)', () => {
  it('transfers ownership to the selected member and calls onDone', async () => {
    mockTransferFetch();
    const onDone = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(
      <OwnershipTransferDialog organizationId="org-1" members={MEMBERS} onClose={vi.fn()} onDone={onDone} />,
    );

    await user.click(screen.getByRole('button', { name: 'Transfer' }));
    await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  });

  it('shows a specific error when the target is the caller themselves', async () => {
    mockTransferFetch({ selfError: true });
    const user = userEvent.setup();
    renderWithProviders(
      <OwnershipTransferDialog organizationId="org-1" members={MEMBERS} onClose={vi.fn()} onDone={vi.fn()} />,
    );

    await user.click(screen.getByRole('button', { name: 'Transfer' }));
    expect(await screen.findByText('You cannot transfer ownership to yourself.')).toBeTruthy();
  });
});
