import { useEffect, useState } from 'react';
import { fetchProjectSwitcher, type SwitcherProject } from './tenancy/tenancyClient';

export type TenancyStatus = 'loading' | 'ready' | 'empty' | 'error';

export interface TenancyContextValue {
  status: TenancyStatus;
  current: SwitcherProject | null;
  projects: SwitcherProject[];
  selectProject: (projectId: string) => void;
}

const STORAGE_KEY = 'agenith.current_project_id';
const CHANGE_EVENT = 'agenith:project-change';

export function useTenancyContext(): TenancyContextValue {
  const [status, setStatus] = useState<TenancyStatus>('loading');
  const [current, setCurrent] = useState<SwitcherProject | null>(null);
  const [projects, setProjects] = useState<SwitcherProject[]>([]);

  useEffect(() => {
    let cancelled = false;

    const load = () => fetchProjectSwitcher()
      .then((projects) => {
        if (cancelled) return;
        setProjects(projects);
        if (projects.length === 0) {
          setCurrent(null);
          setStatus('empty');
          return;
        }
        const selectedId = localStorage.getItem(STORAGE_KEY);
        const selected = projects.find((project) => project.id === selectedId) ?? projects[0];
        localStorage.setItem(STORAGE_KEY, selected.id);
        setCurrent(selected);
        setStatus('ready');
      })
      .catch(() => {
        if (!cancelled) setStatus('error');
      });
    void load();
    window.addEventListener(CHANGE_EVENT, load);

    return () => {
      cancelled = true;
      window.removeEventListener(CHANGE_EVENT, load);
    };
  }, []);

  function selectProject(projectId: string) {
    localStorage.setItem(STORAGE_KEY, projectId);
    window.dispatchEvent(new Event(CHANGE_EVENT));
  }

  return { status, current, projects, selectProject };
}
