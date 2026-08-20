import { useCallback, useEffect } from 'react';
import type { KeyboardEvent, RefObject } from 'react';

/** Selector for the focusable items inside a menu/listbox popover. Both ARIA patterns expect
 *  exactly one tab stop for the whole collection, with arrows moving focus between items. */
const ITEM_SELECTOR = '[role="menuitem"], [role="option"]';

function items(container: HTMLElement | null): HTMLElement[] {
  return container ? Array.from(container.querySelectorAll<HTMLElement>(ITEM_SELECTOR)) : [];
}

/** Keyboard behaviour shared by the `menu` and `listbox` popovers in the shell.
 *
 *  Declaring `role="menu"` or `role="listbox"` is a promise: assistive tech announces the
 *  collection and its users then reach for Arrow / Home / End. Both popovers declared the role
 *  and shipped Tab only, so the announcement and the interaction disagreed.
 *
 *  Returns an `onKeyDown` for the *container*; individual items need no handler of their own.
 *  On open, focus moves to the current item (`aria-selected` / `aria-current`) or the first. */
export function usePopoverKeyboard(
  containerRef: RefObject<HTMLElement | null>,
  open: boolean,
  onClose: () => void,
) {
  useEffect(() => {
    if (!open) return;
    const list = items(containerRef.current);
    if (list.length === 0) return;

    const current = list.find(
      (item) => item.getAttribute('aria-selected') === 'true' || item.getAttribute('aria-current') === 'true',
    );
    (current ?? list[0]).focus();
  }, [open, containerRef]);

  return useCallback(
    (event: KeyboardEvent<HTMLElement>) => {
      const list = items(containerRef.current);
      if (list.length === 0) return;

      const index = list.indexOf(document.activeElement as HTMLElement);
      const move = (next: number) => {
        event.preventDefault();
        list[(next + list.length) % list.length].focus();
      };

      switch (event.key) {
        case 'ArrowDown':
          return move(index + 1);
        case 'ArrowUp':
          return move(index - 1);
        case 'Home':
          return move(0);
        case 'End':
          return move(list.length - 1);
        case 'Escape':
          event.preventDefault();
          return onClose();
        default:
          return;
      }
    },
    [containerRef, onClose],
  );
}
