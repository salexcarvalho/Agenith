import { Robot } from '@phosphor-icons/react';
import { FormEvent, useCallback, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
import { AgentDto, RunSummaryDto, fetchCatalog, listRuns, startRun } from './api/agentsClient';
import { RunTimeline } from './RunTimeline';

interface StartRunFormProps {
  projectId: string;
}

/** Starts a run against an enabled agent and lists this Project's runs (FR-006, FR-010). */
export function StartRunForm({ projectId }: StartRunFormProps) {
  const { t } = useLocaleContext();
  const [agents, setAgents] = useState<AgentDto[]>([]);
  const [agentId, setAgentId] = useState('');
  const [requestContent, setRequestContent] = useState('');
  const [runs, setRuns] = useState<RunSummaryDto[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refreshRuns = useCallback(() => {
    listRuns(projectId).then(setRuns).catch(() => setRuns([]));
  }, [projectId]);

  useEffect(() => {
    fetchCatalog().then((list) => {
      setAgents(list);
      if (list.length > 0) setAgentId(list[0].id);
    });
    refreshRuns();
  }, [projectId, refreshRuns]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      const run = await startRun(projectId, { agentId, requestContent });
      setRequestContent('');
      refreshRuns();
      setSelectedRunId(run.id);
    } catch {
      setError(t.agentsAgentNotEnabled);
    }
  };

  return (
    <section className="agents-start-run">
      <h2>{t.agentsStartRunTitle}</h2>
      <form onSubmit={handleSubmit}>
        <label>
          {t.agentsAgentLabel}
          <select value={agentId} onChange={(event) => setAgentId(event.target.value)}>
            {agents.map((agent) => (
              <option key={agent.id} value={agent.id}>
                {agent.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.agentsRequestLabel}
          <textarea value={requestContent} onChange={(event) => setRequestContent(event.target.value)} />
        </label>
        <Button type="submit">{t.agentsStartRunSubmit}</Button>
      </form>
      {error && <p role="alert">{error}</p>}

      <h2>{t.agentsRunsTitle}</h2>
      <DataTable
        caption={t.agentsRunsTitle}
        columns={[
          { key: 'agent_id', header: t.agentsRunAgentColumn },
          {
            key: 'status',
            header: t.agentsRunStatusColumn,
            render: (run) => <Badge variant="neutral">{run.status}</Badge>,
          },
        ]}
        rows={runs}
        rowKey={(run) => run.id}
        empty={{ icon: Robot, message: t.agentsNoRuns }}
        rowActions={(run) => (
          <Button variant="secondary" onClick={() => setSelectedRunId(run.id)}>
            {t.agentsRunOpenAction}
          </Button>
        )}
      />

      {selectedRunId && <RunTimeline projectId={projectId} runId={selectedRunId} />}
    </section>
  );
}
