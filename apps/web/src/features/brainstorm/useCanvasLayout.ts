import { useCallback, useEffect, useState } from 'react';
import {
  createCardNewIdea,
  createEdge as createEdgeRequest,
  fetchCanvas,
  moveCard as moveCardRequest,
  removeCard as removeCardRequest,
  removeEdge as removeEdgeRequest,
  type CardDto,
  type EdgeDto,
} from './api/brainstormClient';

export function useCanvasLayout(projectId: string | null) {
  const [cards, setCards] = useState<CardDto[]>([]);
  const [edges, setEdges] = useState<EdgeDto[]>([]);
  const [ideaStateFilter, setIdeaStateFilter] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const canvas = await fetchCanvas(projectId, ideaStateFilter ?? undefined);
      setCards(canvas.cards);
      setEdges(canvas.edges);
    } finally {
      setLoading(false);
    }
  }, [projectId, ideaStateFilter]);

  useEffect(() => {
    reload();
  }, [reload]);

  async function addCard(title: string, positionX: number, positionY: number) {
    if (!projectId) return;
    await createCardNewIdea(projectId, { title, positionX, positionY });
    await reload();
  }

  async function moveCard(cardId: string, positionX: number, positionY: number) {
    if (!projectId) return;
    setCards((prev) => prev.map((c) => (c.id === cardId ? { ...c, position_x: positionX, position_y: positionY } : c)));
    await moveCardRequest(projectId, cardId, { positionX, positionY });
  }

  async function removeCard(cardId: string) {
    if (!projectId) return;
    await removeCardRequest(projectId, cardId);
    await reload();
  }

  async function linkCards(fromCardId: string, toCardId: string) {
    if (!projectId) return;
    await createEdgeRequest(projectId, { fromCardId, toCardId });
    await reload();
  }

  async function removeEdge(edgeId: string) {
    if (!projectId) return;
    await removeEdgeRequest(projectId, edgeId);
    await reload();
  }

  return {
    cards,
    edges,
    loading,
    ideaStateFilter,
    setIdeaStateFilter,
    addCard,
    moveCard,
    removeCard,
    linkCards,
    removeEdge,
    reload,
  };
}
