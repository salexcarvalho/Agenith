import { useEffect } from 'react';
import type { RefObject } from 'react';

/** Closes on Escape, on a pointerdown outside `ref`'s element, or when focus leaves the
 *  subtree entirely, while `active`.
 *
 *  The focus rule is the one that used to be missing: tabbing past the last item of an open
 *  popover left it on screen, anchored to a trigger the user had already walked away from. */
export function useDismissable(ref: RefObject<HTMLElement | null>, active: boolean, onDismiss: () => void) {
  useEffect(() => {
    if (!active) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onDismiss();
    }

    function handlePointerDown(event: PointerEvent) {
      if (ref.current && event.target instanceof Node && !ref.current.contains(event.target)) {
        onDismiss();
      }
    }

    function handleFocusIn(event: FocusEvent) {
      if (ref.current && event.target instanceof Node && !ref.current.contains(event.target)) {
        onDismiss();
      }
    }

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('pointerdown', handlePointerDown);
    document.addEventListener('focusin', handleFocusIn);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('pointerdown', handlePointerDown);
      document.removeEventListener('focusin', handleFocusIn);
    };
  }, [active, onDismiss, ref]);
}
