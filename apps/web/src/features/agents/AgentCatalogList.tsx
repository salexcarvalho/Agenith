import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { AgentDto, EnablementDto, fetchCatalog, listEnablements, setEnablement } from './api/agentsClient';

interface AgentCatalogListProps {
  projectId: string;
}

/** Enable/disable built-in agents for a Project (FR-003). Catalog itself is not editable here. */
export function AgentCatalogList({ projectId }: AgentCatalogListProps) {
  const { t } = useLocaleContext();
  const [agents, setAgents] = useState<AgentDto[]>([]);
  const [enablements, setEnablements] = useState<EnablementDto[]>([]);

  const refresh = () => {
    fetchCatalog().then(setAgents).catch(() => setAgents([]));
    listEnablements(projectId).then(setEnablements).catch(() => setEnablements([]));
  };

  useEffect(refresh, [projectId]);

  const isEnabled = (agentId: string) => enablements.some((e) => e.agent_id === agentId && e.enabled);

  const toggle = async (agentId: string) => {
    await setEnablement(projectId, agentId, !isEnabled(agentId));
    refresh();
  };

  return (
    <section className="agents-catalog">
      <h2>{t.agentsCatalogTitle}</h2>
      <ul>
        {agents.map((agent) => (
          <li key={agent.id}>
            <span>{agent.name}</span>
            <Button variant="secondary" onClick={() => toggle(agent.id)}>
              {isEnabled(agent.id) ? t.agentsDisableLabel : t.agentsEnableLabel}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}
