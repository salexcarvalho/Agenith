import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SpecificationPanel } from '../../src/features/ideas/SpecificationPanel';
import type { SpecificationDto } from '../../src/features/ideas/api/specificationClient';
import { SPECIFICATION_SECTION_KEYS } from '../../src/features/ideas/api/specificationClient';
import { renderWithProviders } from '../test-utils';

function spec(overrides: Partial<SpecificationDto> = {}): SpecificationDto {
  return {
    id: 's1', idea_id: 'i1', version: 1, status: 'draft',
    sections: Object.fromEntries(SPECIFICATION_SECTION_KEYS.map((k) => [k, `content ${k}`])),
    source_run_id: 'r1', approval_request_id: null,
    created_by: 'u1', approved_by: null,
    created_at: '2026-08-20T00:00:00Z', updated_at: '2026-08-20T00:00:00Z', approved_at: null,
    ...overrides,
  };
}

function mockFetch(versions: SpecificationDto[], onPost?: () => Response) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    if (init?.method === 'POST' && onPost) return onPost();
    return new Response(JSON.stringify(versions), { status: 200 });
  }) as typeof fetch;
}

describe('SpecificationPanel gates editing by status (feature 030)', () => {
  it('renders every section of a draft with edit affordances and approve/discard', async () => {
    mockFetch([spec()]);
    renderWithProviders(
      <SpecificationPanel projectId="p1" ideaId="i1" ideaState="APPROVED" onIdeaChanged={() => {}} />,
    );

    expect(await screen.findByText('Objective')).toBeTruthy();
    expect(screen.getByText('content risks')).toBeTruthy();
    expect(screen.getAllByRole('button', { name: 'Edit' }).length).toBe(9);
    expect(screen.getByRole('button', { name: 'Approve specification' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Discard draft' })).toBeTruthy();
  });

  it('renders a current specification read-only', async () => {
    mockFetch([spec({ status: 'current', approved_by: 'u2' })]);
    renderWithProviders(
      <SpecificationPanel projectId="p1" ideaId="i1" ideaState="PLANNED" onIdeaChanged={() => {}} />,
    );

    expect(await screen.findByText('Current')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Approve specification' })).toBeNull();
  });

  it('shows the approval-pending state on 202 without claiming approval', async () => {
    mockFetch([spec()], () =>
      new Response(JSON.stringify({ approval_request_id: 'req-1' }), { status: 202 }),
    );
    const onIdeaChanged = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(
      <SpecificationPanel projectId="p1" ideaId="i1" ideaState="APPROVED" onIdeaChanged={onIdeaChanged} />,
    );

    await user.click(await screen.findByRole('button', { name: 'Approve specification' }));

    await waitFor(() =>
      expect(screen.getByRole('status').textContent).toContain('waiting on an approver'),
    );
    expect(onIdeaChanged).not.toHaveBeenCalled();
  });

  it('disables drafting until the idea is approved', async () => {
    mockFetch([]);
    renderWithProviders(
      <SpecificationPanel projectId="p1" ideaId="i1" ideaState="DRAFT" onIdeaChanged={() => {}} />,
    );

    const draftButton = await screen.findByRole('button', { name: 'Draft with AI' });
    expect((draftButton as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/once the idea is approved/)).toBeTruthy();
  });
});
