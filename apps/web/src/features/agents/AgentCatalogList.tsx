import { Robot } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
import { AgentDto, EnablementDto, fetchCatalog, listEnablements, setEnablement } from './api/agentsClient';

interface AgentCatalogListProps {
  projectId: string;
}

/** Enable/disable built-in agents for a Project (FR-003). Catalog itself is not editable here. */
export function AgentCatalogList({ projectId }: AgentCatalogListProps) {
  const { t } = useLocaleContext();
  const [agents, setAgents] = useState<AgentDto[]>([]);
  const [enablements, setEnablements] = useState<EnablementDto[]>([]);
  const [loading, setLoading] = useState(true);

  const refresh = () => {
    setLoading(true);
    Promise.all([
      fetchCatalog().then(setAgents).catch(() => setAgents([])),
      listEnablements(projectId).then(setEnablements).catch(() => setEnablements([])),
    ]).finally(() => setLoading(false));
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
      <DataTable
        caption={t.agentsCatalogTitle}
        loading={loading}
        columns={[
          { key: 'name', header: t.agentsNameColumn },
          {
            key: 'state',
            header: t.agentsStateColumn,
            render: (agent) =>
              isEnabled(agent.id) ? (
                <Badge variant="success">{t.agentsEnabledBadge}</Badge>
              ) : (
                <Badge variant="neutral">{t.agentsDisabledBadge}</Badge>
              ),
          },
        ]}
        rows={agents}
        rowKey={(agent) => agent.id}
        empty={{ icon: Robot, message: t.agentsCatalogTitle }}
        rowActions={(agent) => (
          <Button variant="secondary" onClick={() => toggle(agent.id)}>
            {isEnabled(agent.id) ? t.agentsDisableLabel : t.agentsEnableLabel}
          </Button>
        )}
      />
    </section>
  );
}
