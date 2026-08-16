import { Brain, MagnifyingGlassMinus, MagnifyingGlassPlus } from '@phosphor-icons/react';
import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import { PageHeader } from '../../ui/PageHeader';
import './brainstorm.css';
import { CanvasFilters } from './CanvasFilters';
import { Card } from './Card';
import { EdgeLayer } from './EdgeLayer';
import { useCanvasLayout } from './useCanvasLayout';
import { useCanvasZoom } from './useCanvasZoom';

const DEFAULT_NEW_CARD_POSITION = { x: 40, y: 40 };

export function Canvas() {
  const { t } = useLocaleContext();
  const navigate = useNavigate();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;
  const { cards, edges, ideaStateFilter, setIdeaStateFilter, addCard, moveCard, removeCard, linkCards, removeEdge } =
    useCanvasLayout(projectId);
  const { scale, zoomIn, zoomOut } = useCanvasZoom();

  const [isAddingCard, setIsAddingCard] = useState(false);
  const [newCardTitle, setNewCardTitle] = useState('');
  const [linkFromCardId, setLinkFromCardId] = useState('');
  const [linkToCardId, setLinkToCardId] = useState('');

  async function handleAddCardSubmit(event: FormEvent) {
    event.preventDefault();
    if (newCardTitle.trim().length === 0) return;
    await addCard(newCardTitle, DEFAULT_NEW_CARD_POSITION.x, DEFAULT_NEW_CARD_POSITION.y);
    setNewCardTitle('');
    setIsAddingCard(false);
  }

  function handleOpenIdea(ideaId: string) {
    navigate(`/ideas/${ideaId}`);
  }

  async function handleLinkSubmit(event: FormEvent) {
    event.preventDefault();
    if (!linkFromCardId || !linkToCardId || linkFromCardId === linkToCardId) return;
    await linkCards(linkFromCardId, linkToCardId);
    setLinkFromCardId('');
    setLinkToCardId('');
  }

  if (status !== 'ready' || !current) {
    return (
      <section className="brainstorm-canvas-page">
        <PageHeader icon={Brain} title={t.brainstormCanvasTitle} description={t.brainstormPageDescription} />
        <p>{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="brainstorm-canvas-page">
      <PageHeader icon={Brain} title={t.brainstormCanvasTitle} description={t.brainstormPageDescription} />
      <div className="brainstorm-toolbar">
        <CanvasFilters value={ideaStateFilter} onChange={setIdeaStateFilter} />
        {!isAddingCard && (
          <Button onClick={() => setIsAddingCard(true)}>{t.brainstormAddCardButton}</Button>
        )}
        {isAddingCard && (
          <form onSubmit={handleAddCardSubmit} className="brainstorm-add-card-form">
            <label htmlFor="brainstorm-new-card-title">{t.brainstormAddCardTitleLabel}</label>
            <input
              id="brainstorm-new-card-title"
              type="text"
              value={newCardTitle}
              onChange={(event) => setNewCardTitle(event.target.value)}
              autoFocus
            />
            <Button type="submit">{t.brainstormAddCardSubmit}</Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setIsAddingCard(false);
                setNewCardTitle('');
              }}
            >
              {t.brainstormAddCardCancel}
            </Button>
          </form>
        )}
        <div className="brainstorm-zoom-controls">
          <button type="button" onClick={zoomOut} aria-label={t.brainstormZoomOut}>
            <MagnifyingGlassMinus size={16} weight="regular" aria-hidden="true" />
          </button>
          <span className="brainstorm-zoom-level">{Math.round(scale * 100)}%</span>
          <button type="button" onClick={zoomIn} aria-label={t.brainstormZoomIn}>
            <MagnifyingGlassPlus size={16} weight="regular" aria-hidden="true" />
          </button>
        </div>
      </div>

      {cards.length === 0 && <p>{t.brainstormEmptyState}</p>}

      {cards.length >= 2 && (
        <form onSubmit={handleLinkSubmit} className="brainstorm-link-form">
          <label htmlFor="brainstorm-link-from">{t.brainstormLinkCardsLabel}</label>
          <select
            id="brainstorm-link-from"
            value={linkFromCardId}
            onChange={(event) => setLinkFromCardId(event.target.value)}
          >
            <option value="">—</option>
            {cards.map((card) => (
              <option key={card.id} value={card.id}>
                {card.idea_title}
              </option>
            ))}
          </select>
          <select
            id="brainstorm-link-to"
            aria-label={t.brainstormLinkCardsLabel}
            value={linkToCardId}
            onChange={(event) => setLinkToCardId(event.target.value)}
          >
            <option value="">—</option>
            {cards.map((card) => (
              <option key={card.id} value={card.id}>
                {card.idea_title}
              </option>
            ))}
          </select>
          <Button type="submit">{t.brainstormLinkSubmit}</Button>
        </form>
      )}

      {edges.length > 0 && (
        <ul className="brainstorm-edge-list">
          {edges.map((edge) => (
            <li key={edge.id}>
              <button type="button" aria-label={t.brainstormRemoveEdge} onClick={() => removeEdge(edge.id)}>
                {t.brainstormRemoveEdge}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="brainstorm-viewport" data-testid="brainstorm-viewport">
        <div className="brainstorm-canvas-surface" style={{ transform: `scale(${scale})` }}>
          <EdgeLayer cards={cards} edges={edges} />
          {cards.map((card) => (
            <Card key={card.id} card={card} onMoveEnd={moveCard} onRemove={removeCard} onOpenIdea={handleOpenIdea} />
          ))}
        </div>
      </div>
    </section>
  );
}
