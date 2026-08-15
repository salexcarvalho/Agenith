import { useEffect, useRef, useState, type MouseEvent as ReactMouseEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import type { CardDto } from './api/brainstormClient';

interface CardProps {
  card: CardDto;
  onMoveEnd: (cardId: string, positionX: number, positionY: number) => void;
  onRemove: (cardId: string) => void;
  onOpenIdea: (ideaId: string) => void;
}

export function Card({ card, onMoveEnd, onRemove, onOpenIdea }: CardProps) {
  const { t } = useLocaleContext();
  const dragOrigin = useRef<{ clientX: number; clientY: number } | null>(null);
  const [dragPosition, setDragPosition] = useState<{ x: number; y: number } | null>(null);
  const dragPositionRef = useRef<{ x: number; y: number } | null>(null);

  const position = dragPosition ?? { x: card.position_x, y: card.position_y };

  useEffect(() => {
    function handleWindowMouseMove(event: globalThis.MouseEvent) {
      if (!dragOrigin.current) return;
      const dx = event.clientX - dragOrigin.current.clientX;
      const dy = event.clientY - dragOrigin.current.clientY;
      const next = { x: card.position_x + dx, y: card.position_y + dy };
      dragPositionRef.current = next;
      setDragPosition(next);
    }

    function handleWindowMouseUp() {
      if (!dragOrigin.current) return;
      dragOrigin.current = null;
      if (dragPositionRef.current) {
        onMoveEnd(card.id, dragPositionRef.current.x, dragPositionRef.current.y);
      }
      dragPositionRef.current = null;
      setDragPosition(null);
    }

    window.addEventListener('mousemove', handleWindowMouseMove);
    window.addEventListener('mouseup', handleWindowMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleWindowMouseMove);
      window.removeEventListener('mouseup', handleWindowMouseUp);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [card.id, card.position_x, card.position_y]);

  function handleMouseDown(event: ReactMouseEvent<HTMLDivElement>) {
    dragOrigin.current = { clientX: event.clientX, clientY: event.clientY };
  }

  return (
    <div
      className="brainstorm-card"
      data-testid={`brainstorm-card-${card.id}`}
      data-idea-state={card.idea_state}
      style={{ position: 'absolute', left: position.x, top: position.y }}
      onMouseDown={handleMouseDown}
    >
      <button type="button" onClick={() => onOpenIdea(card.idea_id)}>
        {card.idea_title}
      </button>
      <span className="brainstorm-card-state">{card.idea_state}</span>
      <button type="button" aria-label={t.brainstormRemoveCard} onClick={() => onRemove(card.id)}>
        ×
      </button>
    </div>
  );
}
