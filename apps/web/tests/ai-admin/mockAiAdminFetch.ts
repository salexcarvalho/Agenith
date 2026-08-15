import type {
  CatalogEntryDto,
  PricingEntryDto,
  ProviderListEntryDto,
  UsageDashboardDto,
} from '../../src/features/ai-admin/api/aiAdminClient';

interface MockAiAdminState {
  providers: ProviderListEntryDto[];
  catalog: CatalogEntryDto[];
  overridePermitted: boolean;
  overriddenEntryIds: Set<string>;
  pricing: PricingEntryDto[];
  dashboard: UsageDashboardDto;
}

let counter = 0;

/** Mocks every ai-admin endpoint against an in-memory store, org id fixed at "org1". */
export function mockAiAdminFetch(): MockAiAdminState {
  const state: MockAiAdminState = {
    providers: [],
    catalog: [],
    overridePermitted: false,
    overriddenEntryIds: new Set(),
    pricing: [],
    dashboard: {
      total_by_provider: [],
      total_by_model: [],
      total_by_user: [],
      total_estimated_cost: 0,
      cost_is_estimate: true,
    },
  };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.match(/\/ai\/providers\/[^/]+\/credential$/) && method === 'POST') {
      const provider = url.match(/providers\/([^/]+)\/credential/)![1];
      const existing = state.providers.find((p) => p.provider === provider);
      const masked = `****${(body.api_key as string).slice(-4)}`;
      if (existing) {
        existing.masked_display = masked;
      } else {
        state.providers.push({ provider, masked_display: masked, configured_at: new Date(0).toISOString(), model_count: 0 });
      }
      return new Response(
        JSON.stringify({ provider, masked_display: masked, configured_by: 'u1', updated_at: new Date(0).toISOString() }),
        { status: existing ? 200 : 201 },
      );
    }

    if (url.match(/\/ai\/providers\/[^/]+\/credential$/) && method === 'DELETE') {
      const provider = url.match(/providers\/([^/]+)\/credential/)![1];
      state.providers = state.providers.filter((p) => p.provider !== provider);
      return new Response(null, { status: 204 });
    }

    if (url.endsWith('/ai/providers') && method === 'GET') {
      return new Response(JSON.stringify({ providers: state.providers }), { status: 200 });
    }

    if (url.endsWith('/ai/catalog') && method === 'POST') {
      counter += 1;
      const entry: CatalogEntryDto = {
        id: `entry-${counter}`,
        provider: body.provider,
        model_id: body.model_id,
        capabilities: body.capabilities ?? {},
        enabled: false,
      };
      state.catalog.push(entry);
      const providerEntry = state.providers.find((p) => p.provider === entry.provider);
      if (providerEntry) providerEntry.model_count += 1;
      return new Response(JSON.stringify(entry), { status: 201 });
    }

    if (url.endsWith('/ai/catalog') && method === 'GET') {
      return new Response(JSON.stringify({ entries: state.catalog }), { status: 200 });
    }

    const catalogPatchMatch = url.match(/\/ai\/catalog\/([^/]+)$/);
    if (catalogPatchMatch && method === 'PATCH') {
      const entry = state.catalog.find((e) => e.id === catalogPatchMatch[1]);
      if (entry) entry.enabled = body.enabled;
      return new Response(JSON.stringify(entry), { status: 200 });
    }

    if (url.match(/\/ai\/effective-catalog$/) && method === 'GET') {
      const visible = state.catalog.filter((e) => e.enabled && !state.overriddenEntryIds.has(e.id));
      return new Response(JSON.stringify({ entries: visible }), { status: 200 });
    }

    if (url.match(/\/ai\/override-permission$/) && method === 'PATCH') {
      state.overridePermitted = body.permitted;
      return new Response(
        JSON.stringify({ workspace_id: 'ws1', override_permitted: state.overridePermitted }),
        { status: 200 },
      );
    }

    const overrideMatch = url.match(/\/ai\/overrides\/([^/]+)$/);
    if (overrideMatch && method === 'PUT') {
      state.overriddenEntryIds.add(overrideMatch[1]);
      return new Response(
        JSON.stringify({ workspace_id: 'ws1', catalog_entry_id: overrideMatch[1], disabled_by: 'u1' }),
        { status: 201 },
      );
    }

    if (overrideMatch && method === 'DELETE') {
      state.overriddenEntryIds.delete(overrideMatch[1]);
      return new Response(null, { status: 204 });
    }

    if (url.endsWith('/ai/pricing') && method === 'POST') {
      const entry: PricingEntryDto = {
        provider: body.provider,
        model_id: body.model_id,
        input_token_rate: body.input_token_rate,
        output_token_rate: body.output_token_rate,
        updated_at: new Date(0).toISOString(),
      };
      state.pricing = state.pricing.filter(
        (p) => !(p.provider === entry.provider && p.model_id === entry.model_id),
      );
      state.pricing.push(entry);
      return new Response(JSON.stringify(entry), { status: 201 });
    }

    if (url.endsWith('/ai/pricing') && method === 'GET') {
      return new Response(JSON.stringify({ entries: state.pricing }), { status: 200 });
    }

    if (url.match(/\/ai\/usage-dashboard/) && method === 'GET') {
      return new Response(JSON.stringify(state.dashboard), { status: 200 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
