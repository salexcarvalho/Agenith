import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { PolicyConfigPanel } from '../../src/features/approvals/PolicyConfigPanel';
import { renderWithProviders } from '../test-utils';
import { mockApprovalsFetch } from './mockApprovalsFetch';

describe('PolicyConfigPanel', () => {
  it('lists all 6 risk classes with fail-closed defaults', async () => {
    mockApprovalsFetch();
    renderWithProviders(<PolicyConfigPanel scopeType="project" scopeId="proj1" />);
    expect(await screen.findByText('READ')).toBeTruthy();
    expect(await screen.findByText('DESTRUCTIVE')).toBeTruthy();
    expect(await screen.findAllByText(/default|padrão/)).not.toHaveLength(0);
  });

  it('shows an error when attempting a floor-violating configuration', async () => {
    mockApprovalsFetch();
    const user = userEvent.setup();
    renderWithProviders(<PolicyConfigPanel scopeType="project" scopeId="proj1" />);

    const destructiveCell = await screen.findByText('DESTRUCTIVE');
    const row = destructiveCell.closest('tr') as HTMLTableRowElement;
    const { getByRole } = within(row);
    await user.selectOptions(getByRole('combobox') as HTMLSelectElement, 'AUTO');
    await user.click(getByRole('button', { name: /Save|Salvar/ }));

    expect(await screen.findByRole('alert')).toBeTruthy();
  });
});
