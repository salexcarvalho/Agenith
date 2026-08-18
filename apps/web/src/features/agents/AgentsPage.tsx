import { Robot } from '@phosphor-icons/react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
import { AgentCatalogList } from './AgentCatalogList';
import { MemoryGrantPanel } from './MemoryGrantPanel';
import { MemoryRecordsList } from './MemoryRecordsList';
import { RetentionPolicyForm } from './RetentionPolicyForm';
import { StartRunForm } from './StartRunForm';

interface AgentsPageProps {
  projectId: string;
}

/** Agent runs and project memory.
 *
 *  Was a bare stack of six panels with no page header at all, and it duplicated the AI usage
 *  report that now lives on its own screen. */
export function AgentsPage({ projectId }: AgentsPageProps) {
  const { t } = useLocaleContext();
  return (
    <section className="agents-page">
      <PageHeader icon={Robot} title={t.navRuns} />
      <div className="workspace-module-grid">
        <Card>
          <AgentCatalogList projectId={projectId} />
        </Card>
        <Card>
          <StartRunForm projectId={projectId} />
        </Card>
        <Card>
          <RetentionPolicyForm projectId={projectId} />
        </Card>
        <Card>
          <MemoryGrantPanel projectId={projectId} />
        </Card>
        <Card>
          <MemoryRecordsList projectId={projectId} />
        </Card>
      </div>
    </section>
  );
}
