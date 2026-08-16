import { useState } from 'react';

const STORAGE_KEY = 'agenith.sidebar_collapsed';

function readStored(): boolean {
  if (typeof window === 'undefined') return false;
  return window.localStorage.getItem(STORAGE_KEY) === 'true';
}

/** Manual desktop icon-only collapse, persisted across sessions. Distinct from — and replaces —
    the old viewport-driven `data-layout` mechanism: mobile stacking stays owned entirely by the
    `@media (max-width: 767px)` query in shell.css, this is a user choice, not a breakpoint. */
export function useSidebarCollapse() {
  const [collapsed, setCollapsed] = useState<boolean>(readStored);

  function toggle() {
    setCollapsed((previous) => {
      const next = !previous;
      window.localStorage.setItem(STORAGE_KEY, String(next));
      return next;
    });
  }

  return { collapsed, toggle };
}
