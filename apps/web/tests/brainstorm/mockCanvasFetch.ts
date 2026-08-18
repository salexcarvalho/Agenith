import type { CardDto, EdgeDto, LaneDto } from '../../src/features/brainstorm/api/brainstormClient';

interface MockCanvasState {
  cards: CardDto[];
  edges: EdgeDto[];
  lanes: LaneDto[];
}

let cardCounter = 0;

/** Mocks `/projects/switcher` plus every brainstorm canvas endpoint against an in-memory store. */
export function mockCanvasFetch(projectId = 'p1'): MockCanvasState {
  const state: MockCanvasState = { cards: [], edges: [], lanes: [] };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([
          {
            id: projectId,
            name: 'P1',
            workspace_id: 'w1',
            visibility: 'WORKSPACE',
          },
        ]),
        { status: 200 },
      );
    }

    if (url.includes(`/projects/${projectId}/brainstorm/canvas`) && method === 'GET') {
      const filterMatch = url.match(/idea_state=([^&]+)/);
      const cards = filterMatch
        ? state.cards.filter((c) => c.idea_state === decodeURIComponent(filterMatch[1]))
        : state.cards;
      return new Response(JSON.stringify({ canvas_id: 'canvas-1', lanes: state.lanes, cards, edges: state.edges }), {
        status: 200,
      });
    }

    if (url.includes(`/projects/${projectId}/brainstorm/lanes`) && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const lane: LaneDto = {
        id: `lane-${state.lanes.length + 1}`,
        canvas_id: 'canvas-1',
        name: body.name,
        position: `${state.lanes.length + 1}`,
      };
      state.lanes.push(lane);
      return new Response(JSON.stringify(lane), { status: 201 });
    }

    const laneMatch = url.match(/\/brainstorm\/lanes\/([^/]+)$/);
    if (laneMatch && method === 'PATCH') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const lane = state.lanes.find((l) => l.id === laneMatch[1]);
      if (lane) {
        if (typeof body.name === 'string') lane.name = body.name;
        if (typeof body.position === 'string') lane.position = body.position;
      }
      return new Response(JSON.stringify(lane), { status: 200 });
    }

    if (laneMatch && method === 'DELETE') {
      state.lanes = state.lanes.filter((l) => l.id !== laneMatch[1]);
      state.cards = state.cards.map((c) => (c.lane_id === laneMatch[1] ? { ...c, lane_id: null } : c));
      return new Response(null, { status: 204 });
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
        lane_id: null,
        ai_validation_ref: null,
        updated_at: new Date(0).toISOString(),
      };
      state.cards.push(card);
      return new Response(JSON.stringify(card), { status: 201 });
    }

    const assignLaneMatch = url.match(/\/brainstorm\/cards\/([^/]+)\/lane$/);
    if (assignLaneMatch && method === 'PATCH') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      const card = state.cards.find((c) => c.id === assignLaneMatch[1]);
      if (card) {
        card.lane_id = body.lane_id;
      }
      return new Response(JSON.stringify(card), { status: 200 });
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
