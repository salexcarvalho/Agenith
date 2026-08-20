import { CaretDown } from '@phosphor-icons/react';
import { useCallback, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import { useDismissable } from '../ui/useDismissable';
import { usePopoverKeyboard } from '../ui/usePopoverKeyboard';
import type { SwitcherProject } from './tenancy/tenancyClient';

interface ProjectSwitcherProps {
  current: SwitcherProject;
  projects: SwitcherProject[];
  onSelect: (projectId: string) => void;
  label: string;
}

/** Styled replacement for the native `<select>` project switcher — a small listbox popover, not
    a full command palette (no search, no recents): same data source, same behavior, real chrome. */
export function ProjectSwitcher({ current, projects, onSelect, label }: ProjectSwitcherProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  // Stable identity: `useDismissable` and `usePopoverKeyboard` both take this as a dependency,
  // and a fresh function each render made them tear down and re-register three document
  // listeners on every parent render.
  const close = useCallback(() => {
    setOpen(false);
    triggerRef.current?.focus();
  }, []);

  useDismissable(rootRef, open, close);
  const handleListKeyDown = usePopoverKeyboard(listRef, open, close);

  function handleSelect(projectId: string) {
    onSelect(projectId);
    close();
  }

  function handleOptionKeyDown(event: KeyboardEvent<HTMLLIElement>, projectId: string) {
    // Arrow / Home / End / Escape are the container's job; an option only has to activate.
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      handleSelect(projectId);
    }
  }

  return (
    <div className="shell-project-switcher" ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        className="shell-project-switcher-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={label}
        onClick={() => setOpen((value) => !value)}
      >
        <span>{current.name}</span>
        <CaretDown size={12} weight="bold" aria-hidden="true" />
      </button>
      {open && (
        // The options are the <li> elements themselves. Wrapping a `role="option"` button in a
        // plain <li> put a `listitem` between the listbox and the options it must own, which
        // breaks the pattern's required containment — and made every option its own tab stop
        // instead of the single tab stop a listbox is supposed to be.
        <ul
          ref={listRef}
          className="shell-project-switcher-popover"
          role="listbox"
          aria-label={label}
          onKeyDown={handleListKeyDown}
        >
          {projects.map((project) => {
            const selected = project.id === current.id;
            return (
              <li
                key={project.id}
                id={`project-switcher-option-${project.id}`}
                role="option"
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                className="shell-project-switcher-option"
                onClick={() => handleSelect(project.id)}
                onKeyDown={(event) => handleOptionKeyDown(event, project.id)}
              >
                {project.name}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
