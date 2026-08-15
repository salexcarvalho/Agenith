import type { ContextDto, ExportSummaryDto, SuggestionDto } from '../../src/features/speckit/api/speckitClient';

interface MockSpeckitState {
  contexts: Record<string, ContextDto>;
  suggestions: Record<string, SuggestionDto>;
  exports: ExportSummaryDto[];
  nextSuggestionAvailable: boolean;
  nextExportOutcome: 'pending_approval' | 'exported';
}

let counter = 0;

/** Mocks every speckit endpoint against an in-memory store. */
export function mockSpeckitFetch(): MockSpeckitState {
  const state: MockSpeckitState = {
    contexts: {},
    suggestions: {},
    exports: [],
    nextSuggestionAvailable: true,
    nextExportOutcome: 'pending_approval',
  };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.match(/\/speckit\/contexts$/) && method === 'POST') {
      counter += 1;
      const context: ContextDto = {
        id: `ctx-${counter}`,
        content_snapshot: `Ideas: ${body.idea_ids.join(',')}`,
        assembled_by: 'u1',
        created_at: new Date(0).toISOString(),
        submitted_for_export: false,
      };
      state.contexts[context.id] = context;
      return new Response(JSON.stringify(context), { status: 201 });
    }

    const contextMatch = url.match(/\/speckit\/contexts\/([^/]+)$/);
    if (contextMatch && method === 'GET') {
      return new Response(JSON.stringify(state.contexts[contextMatch[1]]), { status: 200 });
    }

    if (url.match(/\/draft-assistance$/) && method === 'POST') {
      if (!state.nextSuggestionAvailable) {
        return new Response(JSON.stringify({ status: 'unavailable' }), { status: 200 });
      }
      counter += 1;
      const suggestion: SuggestionDto = { id: `sug-${counter}`, suggested_content: 'Suggested prose', status: 'pending' };
      state.suggestions[suggestion.id!] = suggestion;
      return new Response(JSON.stringify(suggestion), { status: 201 });
    }

    const decideMatch = url.match(/\/draft-suggestions\/([^/]+)\/decide$/);
    if (decideMatch && method === 'POST') {
      const suggestion = state.suggestions[decideMatch[1]];
      suggestion.status = body.decision === 'accept' ? 'accepted' : 'declined';
      return new Response(JSON.stringify(suggestion), { status: 200 });
    }

    if (url.match(/\/speckit\/contexts\/[^/]+\/export$/) && method === 'POST') {
      if (state.nextExportOutcome === 'exported') {
        return new Response(JSON.stringify({ id: 'exp-1', version_label: 'v1', approval_request_id: null }), {
          status: 201,
        });
      }
      return new Response(
        JSON.stringify({ approval_request_id: 'req-1', status: 'pending_approval' }),
        { status: 202 },
      );
    }

    if (url.match(/\/speckit\/exports$/) && method === 'GET') {
      return new Response(JSON.stringify(state.exports), { status: 200 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
