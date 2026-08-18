import { CheckSquare } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge } from '../../ui/Badge';
import type { Column } from '../../ui/DataTable';
import { ListPage } from '../../ui/ListPage';
import { fetchProjectTasks, type TaskWithBoardDto } from './api/tasksClient';

export function TasksList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [tasks, setTasks] = useState<TaskWithBoardDto[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (status !== 'ready' || !current) return;
    setLoading(true);
    fetchProjectTasks(current.id)
      .then(setTasks)
      .catch(() => setError(t.errorGeneric))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, current]);

  const columns: Column<TaskWithBoardDto>[] = [
    {
      key: 'title',
      header: t.tasksListTitle,
      render: (task) => <Link to={`/tasks/${task.id}`}>{task.title}</Link>,
    },
    { key: 'board_name', header: t.tasksListBoardColumn },
    {
      key: 'priority',
      header: t.tasksListPriorityColumn,
      render: (task) => (task.priority ? <Badge variant="neutral">{task.priority}</Badge> : '—'),
    },
    {
      key: 'due_date',
      header: t.tasksListDueDateColumn,
      render: (task) =>
        task.due_date ? new Date(task.due_date).toLocaleDateString() : t.tasksListNoDueDate,
    },
  ];

  return (
    <ListPage
      className="tasks-list"
      icon={CheckSquare}
      title={t.tasksListTitle}
      loading={status === 'loading' || (status === 'ready' && loading)}
      error={error}
      columns={columns}
      rows={tasks}
      rowKey={(task) => task.id}
      empty={{
        icon: CheckSquare,
        message: status === 'ready' && current ? t.tasksListEmpty : t.shellNoProjectContext,
      }}
    />
  );
}
