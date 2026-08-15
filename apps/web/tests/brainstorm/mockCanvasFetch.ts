import type { CardDto, EdgeDto } from '../../src/features/brainstorm/api/brainstormClient';

interface MockCanvasState {
  cards: CardDto[];
  edges: EdgeDto[];
}

let cardCounter = 0;

/** Mocks `/projects/switcher` plus every brainstorm canvas endpoint against an in-memory store. */
export function mockCanvasFetch(projectId = 'p1'): MockCanvasState {
  const state: MockCanvasState = { cards: [], edges: [] };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify({
          projects: [
            {
              id: projectId,
              name: 'P1',
              workspace_id: 'w1',
              workspace_name: 'W1',
              organization_id: 'o1',
              organization_name: 'O1',
            },
          ],
        }),
        { status: 200 },
      );
    }

    if (url.includes(`/projects/${projectId}/brainstorm/canvas`) && method === 'GET') {
      const filterMatch = url.match(/idea_state=([^&]+)/);
      const cards = filterMatch
        ? state.cards.filter((c) => c.idea_state === decodeURIComponent(filterMatch[1]))
        : state.cards;
      return new Response(JSON.stringify({ canvas_id: 'canvas-1', cards, edges: state.edges }), {
        status: 200,
      });
    }

    if (url.includes(`/projects/${projectId}/brainstorm/cards`) && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      cardCounter += 1;
      const card: CardDto = {
        id: `card-${cardCounter}`,
        idea_id: `idea-${cardCounter}`,
        idea_title: body.idea.title ?? 'Existing',
        idea_state: 'DRAFT',
        position_x: body.position_x,
        position_y: body.position_y,
        ai_validation_ref: null,
        updated_at: new Date(0).toISOString(),
      };
      state.cards.push(card);
      return new Response(JSON.stringify(card), { status: 201 });
    }

    const moveMatch = url.match(/\/brainstorm\/cards\/([^/]+)$/);
    if (moveMatch && method === 'PATCH') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const card = state.cards.find((c) => c.id === moveMatch[1]);
      if (card) {
        card.position_x = body.position_x;
        card.position_y = body.position_y;
      }
      return new Response(JSON.stringify(card), { status: 200 });
    }

    if (moveMatch && method === 'DELETE') {
      state.cards = state.cards.filter((c) => c.id !== moveMatch[1]);
      state.edges = state.edges.filter(
        (e) => e.from_card_id !== moveMatch[1] && e.to_card_id !== moveMatch[1],
      );
      return new Response(null, { status: 204 });
    }

    if (url.includes(`/projects/${projectId}/brainstorm/edges`) && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const edge: EdgeDto = {
        id: `edge-${state.edges.length + 1}`,
        from_card_id: body.from_card_id,
        to_card_id: body.to_card_id,
      };
      state.edges.push(edge);
      return new Response(JSON.stringify(edge), { status: 201 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
