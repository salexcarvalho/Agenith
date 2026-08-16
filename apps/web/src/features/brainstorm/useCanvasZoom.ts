import { useState } from 'react';

const MIN_SCALE = 0.5;
const MAX_SCALE = 1.5;
const STEP = 0.1;

/** Purely visual zoom (CSS transform on the canvas surface), local UI state only — not
    persisted, not part of CardDto. Not a canvas-engine rewrite. */
export function useCanvasZoom() {
  const [scale, setScale] = useState(1);

  return {
    scale,
    zoomIn: () => setScale((value) => Math.min(MAX_SCALE, Math.round((value + STEP) * 100) / 100)),
    zoomOut: () => setScale((value) => Math.max(MIN_SCALE, Math.round((value - STEP) * 100) / 100)),
    reset: () => setScale(1),
  };
}
