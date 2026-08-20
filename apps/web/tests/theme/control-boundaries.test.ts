import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const SHELL_CSS = readFileSync(resolve(__dirname, '../../src/shell/shell.css'), 'utf-8');

function ruleBody(selector: string): string {
  const at = SHELL_CSS.indexOf(`${selector} {`);
  expect(at, `${selector} should exist in shell.css`).toBeGreaterThan(-1);
  const open = SHELL_CSS.indexOf('{', at);
  return SHELL_CSS.slice(open + 1, SHELL_CSS.indexOf('}', open));
}

/** Every one of these paints its fill with the same token as the surface behind it, so its
 *  border is the only thing marking it as a control — a component boundary under WCAG 1.4.11
 *  (3:1), not the ~1.4:1 grouping hairline.
 *
 *  This list exists because the first pass at that fix was applied selector by selector and
 *  missed the two controls in the topbar. A concept-level assertion catches the next one. */
const CONTROL_SELECTORS = [
  '.app-shell-content input,\n.app-shell-content select,\n.app-shell-content textarea',
  '.shell-project-switcher-trigger',
  '.shell-sidebar-collapse-toggle',
  '.language-switcher select',
  '.theme-switcher',
];

describe('Interactive controls carry a 3:1 boundary, not the grouping hairline', () => {
  it.each(CONTROL_SELECTORS)('%s uses --color-border-strong', (selector) => {
    const body = ruleBody(selector);
    expect(body).toContain('var(--color-border-strong)');
    expect(body).not.toMatch(/border(-[a-z]+)?-color:\s*var\(--color-border\)/);
    expect(body).not.toMatch(/border:\s*1px solid var\(--color-border\)\s*;/);
  });

  it('defines --color-border-strong in both explicit theme blocks', () => {
    const tokens = readFileSync(resolve(__dirname, '../../src/theme/tokens.css'), 'utf-8');
    for (const theme of ['light', 'dark']) {
      const block = tokens.match(new RegExp(`:root\\[data-theme='${theme}'\\]\\s*\\{([\\s\\S]*?)\\n\\}`))?.[1] ?? '';
      expect(block, `${theme} block`).toContain('--color-border-strong:');
    }
  });
});
