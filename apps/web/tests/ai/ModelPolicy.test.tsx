import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ModelPolicyPanel } from '../../src/features/ai/settings/ModelPolicyPanel';
import { renderWithProviders } from '../test-utils';

const ENTRIES = [
  { id: 'e1', provider: 'openai', model_id: 'gpt-4.1', enabled: true },
  { id: 'e2', provider: 'openrouter', model_id: 'qwen/qwen3-coder', enabled: true },
  { id: 'e3', provider: 'openai', model_id: 'disabled-model', enabled: false },
];

function mockFetch(puts: unknown[]) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    if (url.endsWith('/ai/effective-catalog')) {
      return new Response(JSON.stringify({ entries: ENTRIES }), { status: 200 });
    }
    if (url.endsWith('/ai/model-policy') && method === 'GET') {
      return new Response(JSON.stringify({ default_entry_id: 'e1', fallback_entry_id: null, agent_overrides: {} }), { status: 200 });
    }
    if (url.endsWith('/ai/model-policy') && method === 'PUT') {
      const body = JSON.parse(String(init?.body));
      puts.push(body);
      return new Response(JSON.stringify(body), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('ModelPolicyPanel (feature 038)', () => {
  it('lists only enabled entries and saves default + fallback', async () => {
    const puts: unknown[] = [];
    mockFetch(puts);
    renderWithProviders(<ModelPolicyPanel workspaceId="w1" />);
    const user = userEvent.setup();

    expect(await screen.findByText('Model policy')).toBeTruthy();
    const defaultSelect = screen.getByLabelText('Default model') as HTMLSelectElement;
    await waitFor(() => expect(defaultSelect.value).toBe('e1'));
    expect(Array.from(defaultSelect.options).map((o) => o.value)).toEqual(['', 'e1', 'e2']);

    await user.selectOptions(screen.getByLabelText('Fallback model'), 'e2');
    await user.click(screen.getByRole('button', { name: 'Save model policy' }));

    await waitFor(() => expect(puts).toHaveLength(1));
    expect(puts[0]).toEqual({ default_entry_id: 'e1', fallback_entry_id: 'e2', agent_overrides: {} });
    expect(await screen.findByText('Model policy saved.')).toBeTruthy();
  });
});
