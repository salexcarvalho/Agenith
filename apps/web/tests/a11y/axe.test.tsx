import axe, { type Result } from 'axe-core';
import { describe, it, expect, beforeEach } from 'vitest';
import { AppShell } from '../../src/shell/AppShell';
import { Button } from '../../src/ui/Button';
import { Dialog } from '../../src/ui/Dialog';
import { ListPage } from '../../src/ui/ListPage';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { resetMediaQueries, setMediaQueryMatches } from '../setup';

/** `PRODUCT.md` sets WCAG 2.2 AA as the target. Contrast, focus visibility and keyboard order
 *  already have dedicated suites; this one is the automated sweep that catches the structural
 *  violations those cannot see — unlabelled controls, broken landmark/heading order, ARIA
 *  attributes that do not match their role. Automated rules cover roughly a third of the
 *  criteria, so this complements the manual checks rather than replacing them. */
const RULESETS = {
  runOnly: { type: 'tag' as const, values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] },
  // jsdom has no layout or canvas, so axe cannot compute contrast here and only logs noise.
  // Contrast is asserted against the real token values in `tests/theme/tokens.test.ts`.
  rules: { 'color-contrast': { enabled: false } },
};

function describeViolations(violations: Result[]): string {
  return violations
    .map((violation) => {
      const where = violation.nodes.map((node) => node.html).join('\n      ');
      return `${violation.id} (${violation.impact}): ${violation.help}\n      ${where}`;
    })
    .join('\n');
}

async function expectNoViolations(container: HTMLElement) {
  const results = await axe.run(container, RULESETS);
  expect(describeViolations(results.violations)).toBe('');
}

interface Row {
  id: string;
  name: string;
}

describe('axe-core finds no WCAG 2.2 AA violation on the shared surfaces', () => {
  beforeEach(() => {
    resetMediaQueries();
    setMediaQueryMatches('(max-width: 767px)', false);
    mockUnauthenticatedFetch();
  });

  it('the application shell', async () => {
    const { container } = renderWithProviders(
      <AppShell>
        <h1>Content</h1>
      </AppShell>,
    );
    await expectNoViolations(container);
  });

  it('a populated listing screen', async () => {
    const { container } = renderWithProviders(
      <ListPage<Row>
        title="Projects"
        description="Every project you can reach."
        actions={<Button>New project</Button>}
        columns={[
          { key: 'name', header: 'Name' },
          { key: 'id', header: 'Identifier', align: 'end' },
        ]}
        rows={[
          { id: 'p1', name: 'Agenith' },
          { id: 'p2', name: 'Atlas' },
        ]}
        rowKey={(row) => row.id}
        empty={{ message: 'No project yet.' }}
      />,
    );
    await expectNoViolations(container);
  });

  it('an empty listing screen', async () => {
    const { container } = renderWithProviders(
      <ListPage<Row>
        title="Projects"
        columns={[{ key: 'name', header: 'Name' }]}
        rows={[]}
        rowKey={(row) => row.id}
        empty={{ message: 'No project yet.', action: <Button>New project</Button> }}
      />,
    );
    await expectNoViolations(container);
  });

  it('a listing screen in its error state', async () => {
    const { container } = renderWithProviders(
      <ListPage<Row>
        title="Projects"
        columns={[{ key: 'name', header: 'Name' }]}
        rows={[]}
        rowKey={(row) => row.id}
        error="Could not load the projects."
        empty={{ message: 'No project yet.' }}
      />,
    );
    await expectNoViolations(container);
  });

  /** Without this, a green suite would also be the expected result of axe silently not running. */
  it('actually reports a violation when one is present', async () => {
    const { container } = renderWithProviders(
      <button aria-label="" type="button">
        <span aria-hidden="true">x</span>
      </button>,
    );
    const results = await axe.run(container, RULESETS);
    expect(results.violations.map((violation) => violation.id)).toContain('button-name');
  });

  it('an open dialog', async () => {
    const { container } = renderWithProviders(
      <Dialog open title="Rename project" onClose={() => {}} actions={<Button type="submit">Save</Button>}>
        <label>
          Name
          <input defaultValue="Agenith" />
        </label>
      </Dialog>,
    );
    await expectNoViolations(container);
  });
});
