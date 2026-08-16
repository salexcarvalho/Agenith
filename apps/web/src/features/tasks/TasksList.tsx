import { CheckSquare } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge } from '../../ui/Badge';
import { EmptyState } from '../../ui/EmptyState';
import { PageHeader } from '../../ui/PageHeader';
import { fetchProjectTasks, type TaskWithBoardDto } from './api/tasksClient';

export function TasksList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [tasks, setTasks] = useState<TaskWithBoardDto[]>([]);

  useEffect(() => {
    if (status === 'ready' && current) {
      fetchProjectTasks(current.id).then(setTasks);
    }
  }, [status, current]);

  if (status !== 'ready' || !current) {
    return (
      <section className="tasks-list">
        <PageHeader icon={CheckSquare} title={t.tasksListTitle} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="tasks-list">
      <PageHeader icon={CheckSquare} title={t.tasksListTitle} />
      {tasks.length === 0 ? (
        <EmptyState icon={CheckSquare} message={t.tasksListEmpty} />
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th>{t.tasksListTitle}</th>
                <th>{t.tasksListBoardColumn}</th>
                <th>{t.tasksListPriorityColumn}</th>
                <th>{t.tasksListDueDateColumn}</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map((task) => (
                <tr key={task.id}>
                  <td>
                    <Link to={`/tasks/${task.id}`}>{task.title}</Link>
                  </td>
                  <td>{task.board_name}</td>
                  <td>{task.priority ? <Badge variant="neutral">{task.priority}</Badge> : '—'}</td>
                  <td>{task.due_date ? new Date(task.due_date).toLocaleDateString() : t.tasksListNoDueDate}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
