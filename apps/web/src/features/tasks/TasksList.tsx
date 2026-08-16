import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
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
        <h1>{t.tasksListTitle}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="tasks-list">
      <h1>{t.tasksListTitle}</h1>
      {tasks.length === 0 ? (
        <p className="state-empty">{t.tasksListEmpty}</p>
      ) : (
        <ul>
          {tasks.map((task) => (
            <li key={task.id}>
              <Link to={`/tasks/${task.id}`}>{task.title}</Link>
              <span className="tasks-list-board">{task.board_name}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
