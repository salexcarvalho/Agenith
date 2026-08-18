import { Kanban, ArrowSquareOut, Plus } from '@phosphor-icons/react';
import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import type { Column } from '../../ui/DataTable';
import { Dialog } from '../../ui/Dialog';
import { IconButton } from '../../ui/IconButton';
import { ListPage } from '../../ui/ListPage';
import { createBoard, fetchProjectBoards, type BoardListItemDto } from './api/boardsClient';

export function BoardsList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const navigate = useNavigate();
  const [boards, setBoards] = useState<BoardListItemDto[]>([]);
  const [name, setName] = useState('');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function reload(projectId: string) {
    setLoading(true);
    setError(null);
    try {
      setBoards(await fetchProjectBoards(projectId));
    } catch {
      setError(t.errorGeneric);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (status === 'ready' && current) {
      reload(current.id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, current]);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    if (!current || !name.trim()) return;
    setError(null);
    setSaving(true);
    try {
      await createBoard(current.id, name.trim());
      setName('');
      setCreating(false);
      await reload(current.id);
    } catch {
      setError(t.boardsCreateForbidden);
    } finally {
      setSaving(false);
    }
  }

  if (status !== 'ready' || !current) {
    return (
      <ListPage
        className="boards-list"
        icon={Kanban}
        title={t.boardsListTitle}
        columns={[]}
        rows={[]}
        rowKey={() => ''}
        empty={{ icon: Kanban, message: t.shellNoProjectContext }}
      />
    );
  }

  const columns: Column<BoardListItemDto>[] = [
    { key: 'name', header: t.boardsNameColumn },
    {
      key: 'created_at',
      header: t.boardsCreatedColumn,
      render: (board) => new Date(board.created_at).toLocaleDateString(),
    },
  ];

  return (
    <ListPage
      className="boards-list"
      icon={Kanban}
      title={t.boardsListTitle}
      actions={<Button onClick={() => setCreating(true)}>{t.boardsCreateSubmit}</Button>}
      loading={loading}
      error={error}
      columns={columns}
      rows={boards}
      rowKey={(board) => board.id}
      empty={{
        icon: Kanban,
        message: t.boardsListEmpty,
        action: (
          <Button onClick={() => setCreating(true)}>
            <Plus size={14} weight="regular" aria-hidden="true" />
            {t.boardsCreateSubmit}
          </Button>
        ),
      }}
      rowActions={(board) => (
        <IconButton
          icon={ArrowSquareOut}
          label={t.boardsOpenAction}
          onClick={() => navigate(`/boards/${board.id}`)}
        />
      )}
    >
      <Dialog
        open={creating}
        title={t.boardsCreateTitle}
        onClose={() => setCreating(false)}
        onSubmit={handleCreate}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setCreating(false)}>
              {t.cancel}
            </Button>
            <Button type="submit" loading={saving}>
              {t.boardsCreateSubmit}
            </Button>
          </>
        }
      >
        <label>
          {t.boardsCreateNameLabel}
          <input value={name} onChange={(event) => setName(event.target.value)} required maxLength={200} />
        </label>
      </Dialog>
    </ListPage>
  );
}
