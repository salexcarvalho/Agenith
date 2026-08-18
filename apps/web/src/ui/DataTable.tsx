import type { ReactNode } from 'react';
import type { Icon } from '@phosphor-icons/react';
import { EmptyState } from './EmptyState';

export interface Column<T> {
  /** Stable key, also used as the React key for the cell. */
  key: string;
  header: string;
  /** Defaults to `String(row[key])`. */
  render?: (row: T) => ReactNode;
  align?: 'start' | 'end';
}

interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  /** Accessible name for the table. Required — a bare grid of cells is not self-describing. */
  caption: string;
  loading?: boolean;
  loadingLabel?: string;
  error?: string | null;
  empty: { icon?: Icon; message: string; action?: ReactNode };
  /** Trailing cell holding this row's actions, typically `IconButton`s. */
  rowActions?: (row: T) => ReactNode;
}

/** The listing surface every table in the app shares.
 *
 *  Extracted from the Projects screen, which is the agreed reference: header, primary action,
 *  table, per-row actions, confirm dialog. Loading renders skeleton rows rather than a spinner
 *  so the layout keeps its height and the page does not jump once data arrives. */
export function DataTable<T>({
  columns,
  rows,
  rowKey,
  caption,
  loading = false,
  loadingLabel,
  error = null,
  empty,
  rowActions,
}: DataTableProps<T>) {
  if (error) {
    return (
      <p className="state-error" role="alert">
        {error}
      </p>
    );
  }

  if (loading) {
    return (
      <div className="ds-table-wrap" aria-busy="true">
        <table className="ds-table ds-table-skeleton">
          <caption className="ds-visually-hidden">{loadingLabel ?? caption}</caption>
          <thead>
            <tr>
              {columns.map((column) => (
                <th key={column.key}>{column.header}</th>
              ))}
              {rowActions && <th />}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 5 }, (_, index) => (
              <tr key={index}>
                {columns.map((column) => (
                  <td key={column.key}>
                    <span className="ds-skeleton-bar" />
                  </td>
                ))}
                {rowActions && (
                  <td>
                    <span className="ds-skeleton-bar" />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (rows.length === 0) {
    return <EmptyState icon={empty.icon} message={empty.message} action={empty.action} />;
  }

  return (
    <div className="ds-table-wrap">
      <table className="ds-table">
        <caption className="ds-visually-hidden">{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} style={column.align === 'end' ? { textAlign: 'right' } : undefined}>
                {column.header}
              </th>
            ))}
            {rowActions && <th />}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map((column) => (
                <td
                  key={column.key}
                  style={column.align === 'end' ? { textAlign: 'right' } : undefined}
                >
                  {column.render ? column.render(row) : String((row as Record<string, unknown>)[column.key] ?? '')}
                </td>
              ))}
              {rowActions && (
                <td>
                  <div className="ds-table-row-actions">{rowActions(row)}</div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
