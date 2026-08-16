import { useEffect, useRef, useState, type MouseEvent as ReactMouseEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge, type BadgeVariant } from '../../ui/Badge';
import type { CardDto } from './api/brainstormClient';

interface CardProps {
  card: CardDto;
  onMoveEnd: (cardId: string, positionX: number, positionY: number) => void;
  onRemove: (cardId: string) => void;
  onOpenIdea: (ideaId: string) => void;
}

const STATE_BADGE_VARIANT: Record<string, BadgeVariant> = {
  DRAFT: 'neutral',
  PROPOSED: 'neutral',
  IN_REVIEW: 'warning',
  APPROVED: 'info',
  PLANNED: 'info',
  IN_EXECUTION: 'info',
  DONE: 'success',
  REJECTED: 'error',
  ARCHIVED: 'error',
};

export function Card({ card, onMoveEnd, onRemove, onOpenIdea }: CardProps) {
  const { t } = useLocaleContext();
  const dragOrigin = useRef<{ clientX: number; clientY: number } | null>(null);
  const [dragPosition, setDragPosition] = useState<{ x: number; y: number } | null>(null);
  const dragPositionRef = useRef<{ x: number; y: number } | null>(null);
  const [isDragging, setIsDragging] = useState(false);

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
      setIsDragging(false);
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
    setIsDragging(true);
  }

  return (
    <div
      className="brainstorm-card"
      data-testid={`brainstorm-card-${card.id}`}
      data-idea-state={card.idea_state}
      data-dragging={isDragging}
      style={{ position: 'absolute', left: position.x, top: position.y }}
      onMouseDown={handleMouseDown}
    >
      <button type="button" onClick={() => onOpenIdea(card.idea_id)}>
        {card.idea_title}
      </button>
      <div className="brainstorm-card-footer">
        <Badge variant={STATE_BADGE_VARIANT[card.idea_state] ?? 'neutral'}>{card.idea_state}</Badge>
        <button type="button" className="brainstorm-card-remove" aria-label={t.brainstormRemoveCard} onClick={() => onRemove(card.id)}>
          ×
        </button>
      </div>
    </div>
  );
}
