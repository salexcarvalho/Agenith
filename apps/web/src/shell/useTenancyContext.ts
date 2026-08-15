import { useEffect, useState } from 'react';
import { fetchProjectSwitcher, type SwitcherProject } from './tenancy/tenancyClient';

export type TenancyStatus = 'loading' | 'ready' | 'empty' | 'error';

export interface TenancyContextValue {
  status: TenancyStatus;
  current: SwitcherProject | null;
}

export function useTenancyContext(): TenancyContextValue {
  const [status, setStatus] = useState<TenancyStatus>('loading');
  const [current, setCurrent] = useState<SwitcherProject | null>(null);

  useEffect(() => {
    let cancelled = false;

    fetchProjectSwitcher()
      .then((projects) => {
        if (cancelled) return;
        if (projects.length === 0) {
          setStatus('empty');
          return;
        }
        setCurrent(projects[0]);
        setStatus('ready');
      })
      .catch(() => {
        if (!cancelled) setStatus('error');
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return { status, current };
}
