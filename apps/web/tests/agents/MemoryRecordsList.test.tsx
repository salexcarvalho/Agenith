import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { MemoryRecordsList } from '../../src/features/agents/MemoryRecordsList';
import { renderWithProviders } from '../test-utils';

function mockMemoryFetch(
  records: Array<Record<string, unknown>>,
  grants: Array<Record<string, unknown>>,
  sourceRecords: Array<Record<string, unknown>> = [],
) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/projects/p1/memory' && method === 'GET') return new Response(JSON.stringify(records), { status: 200 });
    if (url === '/projects/p1/memory/grants' && method === 'GET') return new Response(JSON.stringify(grants), { status: 200 });
    if (url.startsWith('/projects/p1/memory/') && method === 'DELETE') {
      const recordId = url.split('/').pop();
      const idx = records.findIndex((r) => r.id === recordId);
      if (idx >= 0) records.splice(idx, 1);
      return new Response(null, { status: 204 });
    }
    if (url.startsWith('/projects/p1/memory/from/') && method === 'GET') return new Response(JSON.stringify(sourceRecords), { status: 200 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('MemoryRecordsList (feature 026)', () => {
  it('deletes a memory record', async () => {
    const records = [{ id: 'r1', content: 'Some fact', source_run_id: null, source_agent_id: null, created_at: new Date(0).toISOString() }];
    mockMemoryFetch(records, []);
    const user = userEvent.setup();
    renderWithProviders(<MemoryRecordsList projectId="p1" />);

    await screen.findByText('Some fact');
    await user.click(screen.getByRole('button', { name: 'Delete' }));

    await waitFor(() => expect(screen.getByText('No memory records yet.')).toBeTruthy());
  });

  it('reviews memory from a source project via an active inbound grant', async () => {
    const grants = [{ id: 'g1', source_project_id: 'p-source', target_project_id: 'p1', granted_by: 'u1', reason: 'r', created_at: new Date(0).toISOString(), revoked_at: null }];
    const sourceRecords = [{ id: 'r2', content: 'From source', source_run_id: null, source_agent_id: null, created_at: new Date(0).toISOString() }];
    mockMemoryFetch([], grants, sourceRecords);
    const user = userEvent.setup();
    renderWithProviders(<MemoryRecordsList projectId="p1" />);

    await screen.findByText('p-source');
    await user.click(screen.getByRole('button', { name: 'Review' }));

    expect(await screen.findByText('From source')).toBeTruthy();
  });
});
