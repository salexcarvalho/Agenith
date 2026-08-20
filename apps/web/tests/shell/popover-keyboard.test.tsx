import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ProjectSwitcher } from '../../src/shell/ProjectSwitcher';
import { Topbar } from '../../src/shell/Topbar';
import { renderWithProviders } from '../test-utils';

const PROJECTS = [
  { id: 'p1', name: 'Agenith Core' },
  { id: 'p2', name: 'Design System' },
  { id: 'p3', name: 'Mobile App' },
];

function renderSwitcher(onSelect: (id: string) => void = () => {}) {
  return renderWithProviders(
    <ProjectSwitcher current={PROJECTS[1]} projects={PROJECTS} onSelect={onSelect} label="Project" />,
  );
}

function mockTopbarFetch() {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.includes('/projects/switcher')) return new Response(JSON.stringify([]), { status: 200 });
    if (url.includes('/users/me')) {
      return new Response(
        JSON.stringify({ id: 'u1', display_name: 'Ada Lovelace', email: 'ada@example.com', avatar_url: null }),
        { status: 200 },
      );
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

/** Declaring `role="listbox"` / `role="menu"` is a promise about the keyboard. These cover the
 *  half of each pattern that was declared but never implemented. */
describe('ProjectSwitcher honours the listbox keyboard pattern', () => {
  it('owns its options directly — no listitem between the listbox and its options', async () => {
    const user = userEvent.setup();
    renderSwitcher();

    await user.click(screen.getByRole('button', { name: 'Project' }));

    const listbox = screen.getByRole('listbox', { name: 'Project' });
    expect(within(listbox).getAllByRole('option')).toHaveLength(3);
    expect(within(listbox).queryAllByRole('listitem')).toHaveLength(0);
  });

  it('moves focus to the selected option on open, not to the top of the list', async () => {
    const user = userEvent.setup();
    renderSwitcher();

    await user.click(screen.getByRole('button', { name: 'Project' }));

    expect(document.activeElement?.textContent).toBe('Design System');
    expect(document.activeElement?.getAttribute('aria-selected')).toBe('true');
  });

  it('wraps with ArrowDown/ArrowUp and jumps with Home/End', async () => {
    const user = userEvent.setup();
    renderSwitcher();

    await user.click(screen.getByRole('button', { name: 'Project' }));

    await user.keyboard('{ArrowDown}');
    expect(document.activeElement?.textContent).toBe('Mobile App');

    await user.keyboard('{ArrowDown}');
    expect(document.activeElement?.textContent).toBe('Agenith Core');

    await user.keyboard('{ArrowUp}');
    expect(document.activeElement?.textContent).toBe('Mobile App');

    await user.keyboard('{Home}');
    expect(document.activeElement?.textContent).toBe('Agenith Core');

    await user.keyboard('{End}');
    expect(document.activeElement?.textContent).toBe('Mobile App');
  });

  it('is one tab stop: only the current option is tabbable', async () => {
    const user = userEvent.setup();
    renderSwitcher();

    await user.click(screen.getByRole('button', { name: 'Project' }));

    const tabbable = screen
      .getAllByRole('option')
      .filter((option) => option.getAttribute('tabindex') === '0');
    expect(tabbable).toHaveLength(1);
    expect(tabbable[0].textContent).toBe('Design System');
  });

  it('selects with Enter and returns focus to the trigger', async () => {
    const selected: string[] = [];
    const user = userEvent.setup();
    renderSwitcher((id) => selected.push(id));

    const trigger = screen.getByRole('button', { name: 'Project' });
    await user.click(trigger);
    await user.keyboard('{ArrowDown}{Enter}');

    expect(selected).toEqual(['p3']);
    expect(screen.queryByRole('listbox')).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });

  it('closes on Escape', async () => {
    const user = userEvent.setup();
    renderSwitcher();

    await user.click(screen.getByRole('button', { name: 'Project' }));
    await user.keyboard('{Escape}');

    expect(screen.queryByRole('listbox')).toBeNull();
  });
});

describe('UserMenu honours the menu keyboard pattern', () => {
  it('focuses the first item on open and moves through it with arrows', async () => {
    mockTopbarFetch();
    const user = userEvent.setup();
    renderWithProviders(<Topbar onLogout={() => {}} />);

    await user.click(await screen.findByRole('button', { name: 'Profile' }));

    expect(document.activeElement?.getAttribute('role')).toBe('menuitem');
    expect(document.activeElement?.textContent).toContain('Profile');

    await user.keyboard('{ArrowDown}');
    expect(document.activeElement?.textContent).toContain('Settings');

    await user.keyboard('{End}');
    expect(document.activeElement?.textContent).toContain('Sign out');

    await user.keyboard('{Home}');
    expect(document.activeElement?.textContent).toContain('Profile');
  });

  it('closes when focus leaves the popover entirely', async () => {
    mockTopbarFetch();
    const user = userEvent.setup();
    renderWithProviders(
      <>
        <Topbar onLogout={() => {}} />
        <button type="button">Outside</button>
      </>,
    );

    await user.click(await screen.findByRole('button', { name: 'Profile' }));
    expect(screen.getByRole('menu')).toBeTruthy();

    // A plain .focus() from outside React's event system: the dismissal has to come from the
    // document-level focusin listener, not from a React onBlur on the popover.
    act(() => {
      screen.getByRole('button', { name: 'Outside' }).focus();
    });

    await waitFor(() => expect(screen.queryByRole('menu')).toBeNull());
  });
});
