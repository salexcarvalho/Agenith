import { FormEvent, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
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

  const refreshRuns = () => {
    listRuns(projectId).then(setRuns).catch(() => setRuns([]));
  };

  useEffect(() => {
    fetchCatalog().then((list) => {
      setAgents(list);
      if (list.length > 0) setAgentId(list[0].id);
    });
    refreshRuns();
  }, [projectId]);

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
      {runs.length === 0 ? (
        <p>{t.agentsNoRuns}</p>
      ) : (
        <ul>
          {runs.map((run) => (
            <li key={run.id}>
              <button type="button" onClick={() => setSelectedRunId(run.id)}>
                {run.agent_id} — {run.status}
              </button>
            </li>
          ))}
        </ul>
      )}

      {selectedRunId && <RunTimeline projectId={projectId} runId={selectedRunId} />}
    </section>
  );
}
