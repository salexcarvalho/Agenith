import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { createBoard, fetchProjectBoards, type BoardListItemDto } from './api/boardsClient';

export function BoardsList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [boards, setBoards] = useState<BoardListItemDto[]>([]);
  const [name, setName] = useState('');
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
  }, [status, current]);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    if (!current || !name.trim()) return;
    setError(null);
    try {
      await createBoard(current.id, name.trim());
      setName('');
      await reload(current.id);
    } catch {
      setError(t.boardsCreateForbidden);
    }
  }

  if (status !== 'ready' || !current) {
    return (
      <section className="boards-list">
        <h1>{t.boardsListTitle}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="boards-list">
      <h1>{t.boardsListTitle}</h1>
      <form className="inline-create-form" onSubmit={handleCreate}>
        <label>
          {t.boardsCreateNameLabel}
          <input value={name} onChange={(event) => setName(event.target.value)} required maxLength={200} />
        </label>
        <button type="submit">{t.boardsCreateSubmit}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p className="state-loading" role="status">{t.boardsLoading}</p>
      ) : boards.length === 0 ? (
        <p className="state-empty">{t.boardsListEmpty}</p>
      ) : (
        <ul>
          {boards.map((board) => (
            <li key={board.id}>
              <Link to={`/boards/${board.id}`}>{board.name}</Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
