import { CaretDown } from '@phosphor-icons/react';
import { useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import { useDismissable } from '../ui/useDismissable';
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
  const triggerRef = useRef<HTMLButtonElement>(null);

  function close() {
    setOpen(false);
    triggerRef.current?.focus();
  }

  useDismissable(rootRef, open, close);

  function handleSelect(projectId: string) {
    onSelect(projectId);
    close();
  }

  function handleOptionKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      const next = projects[(index + 1) % projects.length];
      document.getElementById(`project-switcher-option-${next.id}`)?.focus();
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      const previous = projects[(index - 1 + projects.length) % projects.length];
      document.getElementById(`project-switcher-option-${previous.id}`)?.focus();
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
        <ul className="shell-project-switcher-popover" role="listbox" aria-label={label}>
          {projects.map((project, index) => (
            <li key={project.id}>
              <button
                type="button"
                id={`project-switcher-option-${project.id}`}
                role="option"
                aria-selected={project.id === current.id}
                className="shell-project-switcher-option"
                onClick={() => handleSelect(project.id)}
                onKeyDown={(event) => handleOptionKeyDown(event, index)}
              >
                {project.name}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
