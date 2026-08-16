import type { CardDto, EdgeDto } from './api/brainstormClient';

const CARD_CENTER_OFFSET_X = 60;
const CARD_CENTER_OFFSET_Y = 30;

interface EdgeLayerProps {
  cards: CardDto[];
  edges: EdgeDto[];
}

export function EdgeLayer({ cards, edges }: EdgeLayerProps) {
  const cardById = new Map(cards.map((card) => [card.id, card]));

  return (
    <svg className="brainstorm-edge-layer" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      <defs>
        <marker id="brainstorm-edge-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path className="brainstorm-edge-arrowhead" d="M0 0 L10 5 L0 10 z" />
        </marker>
      </defs>
      {edges.map((edge) => {
        const from = cardById.get(edge.from_card_id);
        const to = cardById.get(edge.to_card_id);
        if (!from || !to) return null;
        return (
          <line
            key={edge.id}
            data-testid={`brainstorm-edge-${edge.id}`}
            className="brainstorm-edge"
            x1={from.position_x + CARD_CENTER_OFFSET_X}
            y1={from.position_y + CARD_CENTER_OFFSET_Y}
            x2={to.position_x + CARD_CENTER_OFFSET_X}
            y2={to.position_y + CARD_CENTER_OFFSET_Y}
            strokeWidth={2}
            markerEnd="url(#brainstorm-edge-arrow)"
          />
        );
      })}
    </svg>
  );
}
