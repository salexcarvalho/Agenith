import { Brain, MagnifyingGlassMinus, MagnifyingGlassPlus, Plus } from '@phosphor-icons/react';
import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import { PageHeader } from '../../ui/PageHeader';
import { rankBetween } from '../boards/ordering';
import './brainstorm.css';
import { CanvasFilters } from './CanvasFilters';
import { Card } from './Card';
import { EdgeLayer } from './EdgeLayer';
import { Lane } from './Lane';
import { AnalysisOverlay } from './AnalysisOverlay';
import {
  AnalysisDto,
  AnalysisRequestError,
  fetchCurrentAnalysis,
  triggerAnalysis,
} from './api/analysisClient';
import { useCanvasLayout } from './useCanvasLayout';
import { useCanvasZoom } from './useCanvasZoom';

const DEFAULT_NEW_CARD_POSITION = { x: 40, y: 40 };

export function Canvas() {
  const { t } = useLocaleContext();
  const navigate = useNavigate();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;
  const {
    cards,
    edges,
    lanes,
    ideaStateFilter,
    setIdeaStateFilter,
    addCard,
    moveCard,
    removeCard,
    linkCards,
    removeEdge,
    createLane,
    renameLane,
    deleteLane,
    assignCardLane,
    reload,
  } = useCanvasLayout(projectId);
  const { scale, zoomIn, zoomOut } = useCanvasZoom();

  const [isAddingCard, setIsAddingCard] = useState(false);
  const [newCardTitle, setNewCardTitle] = useState('');
  const [isAddingLane, setIsAddingLane] = useState(false);
  const [newLaneName, setNewLaneName] = useState('');
  const [analysis, setAnalysis] = useState<AnalysisDto | null>(null);
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [analysisBusy, setAnalysisBusy] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [linkFromCardId, setLinkFromCardId] = useState('');
  const [linkToCardId, setLinkToCardId] = useState('');

  async function handleAddCardSubmit(event: FormEvent) {
    event.preventDefault();
    if (newCardTitle.trim().length === 0) return;
    await addCard(newCardTitle, DEFAULT_NEW_CARD_POSITION.x, DEFAULT_NEW_CARD_POSITION.y);
    setNewCardTitle('');
    setIsAddingCard(false);
  }

  async function handleAddLaneSubmit(event: FormEvent) {
    event.preventDefault();
    if (newLaneName.trim().length === 0) return;
    await createLane(newLaneName.trim());
    setNewLaneName('');
    setIsAddingLane(false);
  }

  async function handleRenameLane(laneId: string, name: string) {
    const lane = lanes.find((l) => l.id === laneId);
    if (!lane) return;
    await renameLane(laneId, name, lane.position);
  }

  async function handleReorderLane(laneId: string, direction: 'left' | 'right') {
    const index = lanes.findIndex((l) => l.id === laneId);
    if (index === -1) return;
    const lane = lanes[index];
    let lower: string | null;
    let upper: string | null;
    if (direction === 'left') {
      if (index === 0) return;
      lower = index - 2 >= 0 ? lanes[index - 2].position : null;
      upper = lanes[index - 1].position;
    } else {
      if (index === lanes.length - 1) return;
      lower = lanes[index + 1].position;
      upper = index + 2 < lanes.length ? lanes[index + 2].position : null;
    }
    const position = rankBetween(lower, upper);
    await renameLane(laneId, lane.name, position);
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

  function analysisErrorMessage(code: string): string {
    switch (code) {
      case 'board_empty':
        return t.analysisErrorBoardEmpty;
      case 'board_too_large':
        return t.analysisErrorBoardTooLarge;
      case 'analysis_running':
        return t.analysisErrorRunning;
      case 'no_model_configured':
        return t.analysisErrorNoModel;
      case 'provider_call_failed':
      case 'invalid_model_output':
        return t.analysisErrorProvider;
      default:
        return t.analysisErrorGeneric;
    }
  }

  async function handleAnalyzeBoard() {
    if (!projectId) return;
    setAnalysisBusy(true);
    setAnalysisError(null);
    try {
      const result = await triggerAnalysis(projectId);
      setAnalysis(result);
      setAnalysisOpen(true);
    } catch (cause) {
      setAnalysisError(
        cause instanceof AnalysisRequestError ? analysisErrorMessage(cause.code) : t.analysisErrorGeneric,
      );
    } finally {
      setAnalysisBusy(false);
    }
  }

  async function handleOpenCurrentAnalysis() {
    if (!projectId) return;
    const current = await fetchCurrentAnalysis(projectId).catch(() => null);
    if (current) {
      setAnalysis(current);
      setAnalysisOpen(true);
    } else {
      void handleAnalyzeBoard();
    }
  }

  async function handleAnalysisChanged() {
    if (!projectId || !analysis) return;
    // apply/dismiss may have moved cards and created lanes — refresh both worlds
    await reload();
    const updated = await fetchCurrentAnalysis(projectId).catch(() => null);
    setAnalysis(updated ?? null);
    if (!updated) setAnalysisOpen(false);
  }

  if (status !== 'ready' || !current) {
    return (
      <section className="brainstorm-canvas-page">
        <PageHeader icon={Brain} title={t.brainstormCanvasTitle} description={t.brainstormPageDescription} />
        <p>{t.shellNoProjectContext}</p>
      </section>
    );
  }

  const laneCardCounts = new Map<string, number>();
  for (const lane of lanes) {
    laneCardCounts.set(lane.id, cards.filter((card) => card.lane_id === lane.id).length);
  }
  const unassignedCards = cards.filter((card) => card.lane_id === null);
  const laneCardProps = {
    lanes,
    onMoveEnd: moveCard,
    onRemove: removeCard,
    onOpenIdea: handleOpenIdea,
    onAssignLane: assignCardLane,
  };

  return (
    <section className="brainstorm-canvas-page">
      <PageHeader icon={Brain} title={t.brainstormCanvasTitle} description={t.brainstormPageDescription} />
      <div className="brainstorm-toolbar">
        <CanvasFilters value={ideaStateFilter} onChange={setIdeaStateFilter} />
        <Button variant="tertiary" onClick={() => void handleOpenCurrentAnalysis()} loading={analysisBusy}>
          {t.analysisAnalyzeBoardButton}
        </Button>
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
              // The field only exists after the user opened this inline editor, so moving
              // focus into it is the expected behavior, not a page-load focus steal.
              // eslint-disable-next-line jsx-a11y/no-autofocus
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
        {!isAddingLane && (
          <Button variant="secondary" onClick={() => setIsAddingLane(true)}>
            <Plus size={16} weight="bold" aria-hidden="true" /> {t.brainstormCreateLane}
          </Button>
        )}
        {isAddingLane && (
          <form onSubmit={handleAddLaneSubmit} className="brainstorm-add-lane-form">
            <label htmlFor="brainstorm-new-lane-name">{t.brainstormCreateLane}</label>
            <input
              id="brainstorm-new-lane-name"
              type="text"
              value={newLaneName}
              onChange={(event) => setNewLaneName(event.target.value)}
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
                setIsAddingLane(false);
                setNewLaneName('');
              }}
            >
              {t.cancel}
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
      {analysisError && <p role="alert">{analysisError}</p>}
      {analysisOpen && analysis && projectId && (
        <AnalysisOverlay
          projectId={projectId}
          analysis={analysis}
          cards={cards}
          onChanged={() => void handleAnalysisChanged()}
          onClose={() => setAnalysisOpen(false)}
        />
      )}
      </div>

      {cards.length === 0 && lanes.length === 0 && <p>{t.brainstormEmptyState}</p>}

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

      {lanes.length > 0 && (
        <div className="brainstorm-lanes-container">
          {lanes.map((lane) => (
            <Lane
              key={lane.id}
              lane={lane}
              cards={cards.filter((card) => card.lane_id === lane.id)}
              onRename={handleRenameLane}
              onDelete={deleteLane}
              onReorder={handleReorderLane}
              {...laneCardProps}
            />
          ))}
          <section className="brainstorm-lane" data-testid="brainstorm-lane-unassigned">
            <header className="brainstorm-lane-header">
              <h3 className="brainstorm-lane-name">{t.brainstormUnassigned}</h3>
              <span className="brainstorm-lane-card-count">{unassignedCards.length}</span>
            </header>
            <div className="brainstorm-lane-cards">
              {unassignedCards.map((card) => (
                <Card key={card.id} card={card} layout="flow" {...laneCardProps} />
              ))}
              {unassignedCards.length === 0 && <p className="brainstorm-lane-empty">{t.brainstormEmptyLane}</p>}
            </div>
          </section>
        </div>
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
