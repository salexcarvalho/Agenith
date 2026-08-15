import { AgentCatalogList } from './AgentCatalogList';
import { MemoryGrantPanel } from './MemoryGrantPanel';
import { RetentionPolicyForm } from './RetentionPolicyForm';
import { StartRunForm } from './StartRunForm';

interface AgentsPageProps {
  projectId: string;
}

export function AgentsPage({ projectId }: AgentsPageProps) {
  return (
    <div className="agents-page">
      <AgentCatalogList projectId={projectId} />
      <StartRunForm projectId={projectId} />
      <RetentionPolicyForm projectId={projectId} />
      <MemoryGrantPanel projectId={projectId} />
    </div>
  );
}
