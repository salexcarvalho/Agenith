import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Button } from '../../src/ui/Button';
import { Dialog } from '../../src/ui/Dialog';

/**
 * Regression: a screen used to put its `<form>` in `children` and its Save button in `actions`.
 * The button then sat outside the form it meant to submit, so it did nothing at all — the
 * Projects and Workspaces edit dialogs both shipped with a dead Save. `onSubmit` makes the
 * dialog body the form, so an action button submits by construction.
 */
describe('Dialog', () => {
  it('submits from an action button when given onSubmit', async () => {
    const onSubmit = vi.fn((event: React.FormEvent) => event.preventDefault());
    const user = userEvent.setup();

    render(
      <Dialog
        open
        title="Edit"
        onClose={() => {}}
        onSubmit={onSubmit}
        actions={<Button type="submit">Save</Button>}
      >
        <label>
          Name
          <input defaultValue="x" />
        </label>
      </Dialog>,
    );

    await user.click(screen.getByRole('button', { name: 'Save' }));

    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it('submits on Enter from inside a field', async () => {
    const onSubmit = vi.fn((event: React.FormEvent) => event.preventDefault());
    const user = userEvent.setup();

    render(
      <Dialog open title="Edit" onClose={() => {}} onSubmit={onSubmit} actions={<Button type="submit">Save</Button>}>
        <label>
          Name
          <input defaultValue="x" />
        </label>
      </Dialog>,
    );

    await user.type(screen.getByLabelText('Name'), '{Enter}');

    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it('stays a plain panel when no onSubmit is given', () => {
    const { container } = render(
      <Dialog open title="Confirm" onClose={() => {}} actions={<Button>Delete</Button>}>
        <p>Sure?</p>
      </Dialog>,
    );

    expect(container.querySelector('form')).toBeNull();
  });

  it('renders nothing while closed', () => {
    const { container } = render(
      <Dialog open={false} title="Hidden" onClose={() => {}}>
        <p>Body</p>
      </Dialog>,
    );

    expect(container.querySelector('.ds-dialog')).toBeNull();
  });
});
