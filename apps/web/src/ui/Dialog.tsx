import { useEffect, useId, useRef } from 'react';
import type { FormEvent, ReactNode } from 'react';
import { useDismissable } from './useDismissable';

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  actions?: ReactNode;
  /** Makes the dialog body a form, so a `type="submit"` button in `actions` submits it.
   *
   *  Without this, a screen puts its `<form>` in `children` and its Save button in `actions`;
   *  the button then sits outside the form it means to submit and silently does nothing. That
   *  is exactly what happened to the Projects and Workspaces edit dialogs. */
  onSubmit?: (event: FormEvent) => void;
}

const FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

/** Centralizes focus trap, initial focus, Escape-to-close, backdrop-click-to-close and focus
    restoration for `.ds-dialog` (see design-system.md) — the responsibility every feature dialog
    used to reimplement (or, for OwnershipTransferDialog, skip) on its own. */
export function Dialog({ open, onClose, title, children, actions, onSubmit }: DialogProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const previouslyFocused = useRef<HTMLElement | null>(null);
  const titleId = useId();

  useDismissable(panelRef, open, onClose);

  useEffect(() => {
    if (!open) return;
    previouslyFocused.current = document.activeElement as HTMLElement | null;
    const panel = panelRef.current;
    const first = panel?.querySelector<HTMLElement>(FOCUSABLE_SELECTOR);
    (first ?? panel)?.focus();

    function handleTab(event: KeyboardEvent) {
      if (event.key !== 'Tab' || !panel) return;
      const focusable = Array.from(panel.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR));
      if (focusable.length === 0) return;
      const firstEl = focusable[0];
      const lastEl = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === firstEl) {
        event.preventDefault();
        lastEl.focus();
      } else if (!event.shiftKey && document.activeElement === lastEl) {
        event.preventDefault();
        firstEl.focus();
      }
    }

    document.addEventListener('keydown', handleTab);
    return () => {
      document.removeEventListener('keydown', handleTab);
      previouslyFocused.current?.focus();
    };
  }, [open]);

  if (!open) return null;

  const body = (
    <>
      {children}
      {actions && <div className="ds-dialog-actions">{actions}</div>}
    </>
  );

  return (
    <div className="ds-dialog-backdrop">
      <div ref={panelRef} className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}>
        <h2 id={titleId}>{title}</h2>
        {onSubmit ? (
          <form className="app-shell-content-form" onSubmit={onSubmit}>
            {body}
          </form>
        ) : (
          body
        )}
      </div>
    </div>
  );
}
