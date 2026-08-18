import { useState } from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Tabs } from '../../src/ui/Tabs';

const TABS = [
  { id: 'account', label: 'Account', panel: <p>Account panel</p> },
  { id: 'organization', label: 'Organization', panel: <p>Organization panel</p> },
  { id: 'workspace', label: 'Workspace', panel: <p>Workspace panel</p> },
];

function Harness() {
  const [active, setActive] = useState('account');
  return <Tabs tabs={TABS} activeId={active} onSelect={setActive} label="Settings sections" />;
}

describe('Tabs', () => {
  it('wires each tab to its panel', () => {
    render(<Harness />);

    const tab = screen.getByRole('tab', { name: 'Account' });
    const panel = screen.getByRole('tabpanel');

    expect(tab.getAttribute('aria-selected')).toBe('true');
    expect(panel.getAttribute('aria-labelledby')).toBe(tab.id);
    expect(tab.getAttribute('aria-controls')).toBe(panel.id);
  });

  it('only shows the active panel', () => {
    render(<Harness />);

    expect(screen.getByText('Account panel')).toBeTruthy();
    expect(screen.queryByText('Organization panel')).toBeNull();
  });

  it('uses a roving tabindex so the group is one tab stop', () => {
    render(<Harness />);

    expect(screen.getByRole('tab', { name: 'Account' }).tabIndex).toBe(0);
    expect(screen.getByRole('tab', { name: 'Organization' }).tabIndex).toBe(-1);
  });

  it('moves between tabs with the arrow keys', async () => {
    const user = userEvent.setup();
    render(<Harness />);

    await user.click(screen.getByRole('tab', { name: 'Account' }));
    await user.keyboard('{ArrowRight}');

    expect(screen.getByRole('tab', { name: 'Organization' }).getAttribute('aria-selected')).toBe('true');
    expect(screen.getByText('Organization panel')).toBeTruthy();
  });

  it('wraps around and supports Home/End', async () => {
    const user = userEvent.setup();
    render(<Harness />);

    await user.click(screen.getByRole('tab', { name: 'Account' }));
    await user.keyboard('{ArrowLeft}');
    expect(screen.getByRole('tab', { name: 'Workspace' }).getAttribute('aria-selected')).toBe('true');

    await user.keyboard('{Home}');
    expect(screen.getByRole('tab', { name: 'Account' }).getAttribute('aria-selected')).toBe('true');

    await user.keyboard('{End}');
    expect(screen.getByRole('tab', { name: 'Workspace' }).getAttribute('aria-selected')).toBe('true');
  });

  it('names the tab list', () => {
    render(<Harness />);
    expect(screen.getByRole('tablist', { name: 'Settings sections' })).toBeTruthy();
  });
});
