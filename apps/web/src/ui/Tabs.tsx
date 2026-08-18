import { useRef, type ReactNode } from 'react';

export interface TabDefinition {
  id: string;
  label: string;
  panel: ReactNode;
}

interface TabsProps {
  tabs: TabDefinition[];
  activeId: string;
  onSelect: (id: string) => void;
  /** Accessible name for the tab list, e.g. "Settings sections". */
  label: string;
}

/** WAI-ARIA tab pattern: roving tabindex, arrow-key navigation, one panel wired to its tab.
 *
 *  The hand-rolled version this replaces emitted `role="tab"` without a `tabpanel`, without
 *  `aria-controls`, and without keyboard support, so a screen reader announced tabs that led
 *  nowhere and arrow keys did nothing. */
export function Tabs({ tabs, activeId, onSelect, label }: TabsProps) {
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const active = tabs.find((tab) => tab.id === activeId) ?? tabs[0];

  function handleKeyDown(event: React.KeyboardEvent<HTMLButtonElement>) {
    const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    let targetIndex: number | null = null;
    if (offset !== 0) {
      targetIndex = (tabs.findIndex((tab) => tab.id === active.id) + offset + tabs.length) % tabs.length;
    } else if (event.key === 'Home') {
      targetIndex = 0;
    } else if (event.key === 'End') {
      targetIndex = tabs.length - 1;
    }
    if (targetIndex === null) return;
    event.preventDefault();
    const target = tabs[targetIndex];
    onSelect(target.id);
    tabRefs.current[target.id]?.focus();
  }

  return (
    <div className="ds-tabs">
      <div className="ds-tabs-list" role="tablist" aria-label={label}>
        {tabs.map((tab) => {
          const selected = tab.id === active.id;
          return (
            <button
              key={tab.id}
              ref={(node) => {
                tabRefs.current[tab.id] = node;
              }}
              type="button"
              role="tab"
              id={`tab-${tab.id}`}
              aria-selected={selected}
              aria-controls={`tabpanel-${tab.id}`}
              tabIndex={selected ? 0 : -1}
              className="ds-tab"
              onClick={() => onSelect(tab.id)}
              onKeyDown={handleKeyDown}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
      <div
        role="tabpanel"
        id={`tabpanel-${active.id}`}
        aria-labelledby={`tab-${active.id}`}
        tabIndex={0}
        className="ds-tabpanel"
      >
        {active.panel}
      </div>
    </div>
  );
}
