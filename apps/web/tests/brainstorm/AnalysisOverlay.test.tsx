import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AnalysisOverlay } from '../../src/features/brainstorm/AnalysisOverlay';
import type { AnalysisDto } from '../../src/features/brainstorm/api/analysisClient';
import type { CardDto } from '../../src/features/brainstorm/api/brainstormClient';
import { renderWithProviders } from '../test-utils';

const CARDS: CardDto[] = [
  { id: 'c1', idea_id: 'i1', idea_title: 'Dark mode', idea_state: 'DRAFT', position_x: 0, position_y: 0, ai_validation_ref: null, updated_at: '', lane_id: null },
  { id: 'c2', idea_id: 'i2', idea_title: 'CSV export', idea_state: 'DRAFT', position_x: 0, position_y: 0, ai_validation_ref: null, updated_at: '', lane_id: null },
];

function proposal(overrides: Partial<AnalysisDto> = {}): AnalysisDto {
  return {
    id: 'a1', status: 'proposed', run_id: 'r1', triggered_by: 'u1',
    applied_by: null, approval_request_id: null, created_at: '2026-08-20T00:00:00Z',
    groups: [
      { id: 'g1', name: 'Viable', position: 'a', lane_id: null,
        entries: [{ id: 'e1', card_id: 'c1', justification: 'Clear demand from comments.', resolution: 'pending' }] },
      { id: 'g2', name: 'Not viable', position: 'b', lane_id: null,
        entries: [{ id: 'e2', card_id: 'c2', justification: 'Costs outweigh the benefit.', resolution: 'pending' }] },
    ],
    ...overrides,
  };
}

describe('AnalysisOverlay renders the proposal as a reviewable, inert artifact (US1)', () => {
  it('shows every card with its group and justification, marked as an AI proposal', () => {
    renderWithProviders(
      <AnalysisOverlay projectId="p1" analysis={proposal()} cards={CARDS} onChanged={() => {}} onClose={() => {}} />,
    );

    expect(screen.getByText('AI proposal')).toBeTruthy();
    expect(screen.getByText('Dark mode')).toBeTruthy();
    expect(screen.getByText('Clear demand from comments.')).toBeTruthy();
    expect(screen.getByText('CSV export')).toBeTruthy();
    expect(screen.getByText('Costs outweigh the benefit.')).toBeTruthy();
    // review affordances present, nothing auto-applied
    expect(screen.getByRole('button', { name: 'Accept everything' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Dismiss proposal' })).toBeTruthy();
  });

  it('sends per-card decisions on Apply selected, defaulting undecided to rejected', async () => {
    const calls: unknown[] = [];
    global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push([String(input), init?.body ? JSON.parse(String(init.body)) : null]);
      return new Response(JSON.stringify({ applied: ['e1'], rejected: ['e2'], skipped: [], analysis: proposal({ status: 'applied' }) }), { status: 200 });
    }) as typeof fetch;

    const user = userEvent.setup();
    const onChanged = vi.fn();
    renderWithProviders(
      <AnalysisOverlay projectId="p1" analysis={proposal()} cards={CARDS} onChanged={onChanged} onClose={() => {}} />,
    );

    // accept only the first card
    const group = screen.getAllByRole('group', { name: 'Decision for this card' })[0];
    await user.click(group.querySelector('input')!);
    await user.click(screen.getByRole('button', { name: 'Apply selected' }));

    await waitFor(() => expect(onChanged).toHaveBeenCalled());
    // Pick the apply call by URL: the provider tree also issues `GET /users/me/preferences`,
    // so positional indexing into `calls` is not stable.
    const applyCall = (calls as [string, { entries: { entry_id: string; resolution: string }[] }][]).find(
      ([url]) => url.includes('/analyses/a1/apply'),
    );
    expect(applyCall, 'no POST to /analyses/a1/apply was made').toBeTruthy();
    const [, body] = applyCall!;
    expect(body.entries).toEqual([
      { entry_id: 'e1', resolution: 'accepted' },
      { entry_id: 'e2', resolution: 'rejected' },
    ]);
  });

  it('renders the approval-pending state on a 202 without claiming anything was applied', async () => {
    global.fetch = (async () =>
      new Response(JSON.stringify({ approval_request_id: 'req-9' }), { status: 202 })) as typeof fetch;

    const user = userEvent.setup();
    const onChanged = vi.fn();
    renderWithProviders(
      <AnalysisOverlay projectId="p1" analysis={proposal()} cards={CARDS} onChanged={onChanged} onClose={() => {}} />,
    );

    await user.click(screen.getByRole('button', { name: 'Accept everything' }));

    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('waiting on an approval'));
    expect(onChanged).not.toHaveBeenCalled();
  });

  it('shows resolved entries as badges and no actions once the analysis is terminal', () => {
    const applied = proposal({
      status: 'applied',
      groups: [
        { id: 'g1', name: 'Viable', position: 'a', lane_id: 'l1',
          entries: [{ id: 'e1', card_id: 'c1', justification: 'ok', resolution: 'accepted' }] },
        { id: 'g2', name: 'Not viable', position: 'b', lane_id: null,
          entries: [{ id: 'e2', card_id: 'c2', justification: 'no', resolution: 'skipped' }] },
      ],
    });
    renderWithProviders(
      <AnalysisOverlay projectId="p1" analysis={applied} cards={CARDS} onChanged={() => {}} onClose={() => {}} />,
    );

    expect(screen.getByText('Accepted')).toBeTruthy();
    expect(screen.getByText('Skipped (card removed)')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Accept everything' })).toBeNull();
  });
});
