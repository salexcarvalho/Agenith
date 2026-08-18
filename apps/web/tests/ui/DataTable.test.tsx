import { FolderSimple } from '@phosphor-icons/react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { DataTable, type Column } from '../../src/ui/DataTable';

interface Row {
  id: string;
  name: string;
  owner: string;
}

const columns: Column<Row>[] = [
  { key: 'name', header: 'Name' },
  { key: 'owner', header: 'Owner', render: (row) => row.owner.toUpperCase() },
];

const rows: Row[] = [
  { id: '1', name: 'Alpha', owner: 'ana' },
  { id: '2', name: 'Beta', owner: 'bo' },
];

function renderTable(props: Partial<Parameters<typeof DataTable<Row>>[0]> = {}) {
  return render(
    <DataTable
      columns={columns}
      rows={rows}
      rowKey={(row) => row.id}
      caption="Things"
      empty={{ icon: FolderSimple, message: 'Nothing yet.' }}
      {...props}
    />,
  );
}

describe('DataTable', () => {
  it('renders one row per item, using the column renderer when given', () => {
    renderTable();

    expect(screen.getAllByRole('row')).toHaveLength(3); // header + 2
    expect(screen.getByText('Alpha')).toBeTruthy();
    expect(screen.getByText('ANA')).toBeTruthy();
  });

  it('names the table for assistive technology', () => {
    renderTable();
    expect(screen.getByRole('table', { name: 'Things' })).toBeTruthy();
  });

  it('shows skeleton rows while loading, keeping the table height stable', () => {
    const { container } = renderTable({ loading: true, rows: [] });

    expect(container.querySelector('[aria-busy="true"]')).toBeTruthy();
    expect(container.querySelectorAll('.ds-skeleton-bar').length).toBeGreaterThan(0);
    // The header is still rendered, so the layout does not collapse and then jump back.
    expect(screen.getByText('Name')).toBeTruthy();
  });

  it('prefers the empty state over an empty grid', () => {
    renderTable({ rows: [] });

    expect(screen.getByText('Nothing yet.')).toBeTruthy();
    expect(screen.queryByRole('table')).toBeNull();
  });

  it('surfaces an error as an alert instead of an empty table', () => {
    renderTable({ error: 'Could not load.' });

    expect(screen.getByRole('alert').textContent).toBe('Could not load.');
    expect(screen.queryByRole('table')).toBeNull();
  });

  it('renders row actions in a trailing cell', () => {
    renderTable({ rowActions: (row) => <button type="button">Open {row.name}</button> });

    expect(screen.getByRole('button', { name: 'Open Alpha' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Open Beta' })).toBeTruthy();
  });
});
