import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ProjectUsageReport } from '../../src/features/ai/usage/ProjectUsageReport';
import { renderWithProviders } from '../test-utils';

function mockUsageFetch(records: Array<Record<string, unknown>>) {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url === '/projects/p1/ai/usage') return new Response(JSON.stringify({ records }), { status: 200 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('ProjectUsageReport (feature 026)', () => {
  it('shows a zero-state when the project has no AI usage yet', async () => {
    mockUsageFetch([]);
    renderWithProviders(<ProjectUsageReport projectId="p1" />);
    expect(await screen.findByText('No AI usage recorded yet.')).toBeTruthy();
  });

  it('shows request count and total estimated cost when usage exists', async () => {
    mockUsageFetch([
      { id: 'u1', provider: 'openai', model_id: 'gpt', input_tokens: 10, output_tokens: 20, latency_ms: 100, status: 'success', estimated_cost: 0.5, estimated_cost_available: true, user_id: 'usr', created_at: new Date(0).toISOString() },
      { id: 'u2', provider: 'openai', model_id: 'gpt', input_tokens: 5, output_tokens: 10, latency_ms: 50, status: 'success', estimated_cost: 0.25, estimated_cost_available: true, user_id: 'usr', created_at: new Date(0).toISOString() },
    ]);
    renderWithProviders(<ProjectUsageReport projectId="p1" />);

    expect(await screen.findByText('Requests: 2')).toBeTruthy();
    expect(await screen.findByText('Total estimated cost: 0.75')).toBeTruthy();
  });
});
