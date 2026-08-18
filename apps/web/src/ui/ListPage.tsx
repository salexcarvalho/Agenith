import type { ReactNode } from 'react';
import type { Icon } from '@phosphor-icons/react';
import { DataTable, type Column } from './DataTable';
import { PageHeader } from './PageHeader';

interface ListPageProps<T> {
  icon?: Icon;
  title: string;
  description?: string;
  /** Primary action for the screen — a create Button that opens a Dialog, per the Projects pattern. */
  actions?: ReactNode;
  /** Transient confirmation shown under the header. */
  message?: string | null;
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  loading?: boolean;
  error?: string | null;
  empty: { icon?: Icon; message: string; action?: ReactNode };
  rowActions?: (row: T) => ReactNode;
  /** Dialogs and any secondary sections belonging to the screen. */
  children?: ReactNode;
  className?: string;
}

/** One page shape for every listing screen: header → primary action → table → row actions.
 *
 *  Before this, three different idioms coexisted (a table page, a grid of cards each holding a
 *  raw `<ul>`, and a bare stack with no header at all), so the same operation looked and behaved
 *  differently depending on which screen you were on. */
export function ListPage<T>({
  icon,
  title,
  description,
  actions,
  message = null,
  columns,
  rows,
  rowKey,
  loading = false,
  error = null,
  empty,
  rowActions,
  children,
  className,
}: ListPageProps<T>) {
  return (
    <section className={className ? `ds-list-page ${className}` : 'ds-list-page'}>
      <PageHeader icon={icon} title={title} description={description} actions={actions} />
      {message && (
        <p className="state-success" role="status">
          {message}
        </p>
      )}
      <DataTable
        columns={columns}
        rows={rows}
        rowKey={rowKey}
        caption={title}
        loading={loading}
        error={error}
        empty={empty}
        rowActions={rowActions}
      />
      {children}
    </section>
  );
}
