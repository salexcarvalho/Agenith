import { ArrowLeft, ArrowRight, PencilSimple, Trash } from '@phosphor-icons/react';
import { useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import type { CardDto, LaneDto } from './api/brainstormClient';
import { Card } from './Card';

interface LaneProps {
  lane: LaneDto;
  cards: CardDto[];
  onRename: (laneId: string, name: string) => void;
  onDelete: (laneId: string) => void;
  onReorder: (laneId: string, direction: 'left' | 'right') => void;
  onMoveEnd: (cardId: string, positionX: number, positionY: number) => void;
  onRemove: (cardId: string) => void;
  onOpenIdea: (ideaId: string) => void;
  onAssignLane?: (cardId: string, laneId: string | null) => void;
}

export function Lane({
  lane,
  cards,
  onRename,
  onDelete,
  onReorder,
  onMoveEnd,
  onRemove,
  onOpenIdea,
  onAssignLane,
}: LaneProps) {
  const { t } = useLocaleContext();
  const [isRenaming, setIsRenaming] = useState(false);
  const [name, setName] = useState(lane.name);

  function handleRenameSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = name.trim();
    if (trimmed.length === 0 || trimmed === lane.name) {
      setIsRenaming(false);
      setName(lane.name);
      return;
    }
    onRename(lane.id, trimmed);
    setIsRenaming(false);
  }

  return (
    <section className="brainstorm-lane" data-testid={`brainstorm-lane-${lane.id}`}>
      <header className="brainstorm-lane-header">
        {isRenaming ? (
          <form onSubmit={handleRenameSubmit} className="brainstorm-lane-rename-form">
            <input
              type="text"
              value={name}
              onChange={(event) => setName(event.target.value)}
              aria-label={t.brainstormRenameLane}
              // The field only exists after the user opened this inline editor, so moving
              // focus into it is the expected behavior, not a page-load focus steal.
              // eslint-disable-next-line jsx-a11y/no-autofocus
              autoFocus
            />
            <Button type="submit">{t.save}</Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setIsRenaming(false);
                setName(lane.name);
              }}
            >
              {t.cancel}
            </Button>
          </form>
        ) : (
          <>
            <h3 className="brainstorm-lane-name">{lane.name}</h3>
            <span className="brainstorm-lane-card-count">{cards.length}</span>
            <div className="brainstorm-lane-actions">
              <button
                type="button"
                aria-label={t.brainstormMoveLaneLeft}
                onClick={() => onReorder(lane.id, 'left')}
              >
                <ArrowLeft size={14} weight="regular" aria-hidden="true" />
              </button>
              <button
                type="button"
                aria-label={t.brainstormMoveLaneRight}
                onClick={() => onReorder(lane.id, 'right')}
              >
                <ArrowRight size={14} weight="regular" aria-hidden="true" />
              </button>
              <button
                type="button"
                aria-label={t.brainstormRenameLane}
                onClick={() => setIsRenaming(true)}
              >
                <PencilSimple size={14} weight="regular" aria-hidden="true" />
              </button>
              <button type="button" aria-label={t.brainstormDeleteLane} onClick={() => onDelete(lane.id)}>
                <Trash size={14} weight="regular" aria-hidden="true" />
              </button>
            </div>
          </>
        )}
      </header>
      <div className="brainstorm-lane-cards">
        {cards.map((card) => (
          <Card
            key={card.id}
            card={card}
            layout="flow"
            onMoveEnd={onMoveEnd}
            onRemove={onRemove}
            onOpenIdea={onOpenIdea}
            onAssignLane={onAssignLane}
          />
        ))}
        {cards.length === 0 && <p className="brainstorm-lane-empty">{t.brainstormEmptyLane}</p>}
      </div>
    </section>
  );
}
