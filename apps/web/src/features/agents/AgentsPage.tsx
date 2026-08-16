import { AgentCatalogList } from './AgentCatalogList';
import { MemoryGrantPanel } from './MemoryGrantPanel';
import { MemoryRecordsList } from './MemoryRecordsList';
import { RetentionPolicyForm } from './RetentionPolicyForm';
import { StartRunForm } from './StartRunForm';
import { ProjectUsageReport } from '../ai-admin/ProjectUsageReport';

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
      <MemoryRecordsList projectId={projectId} />
      <ProjectUsageReport projectId={projectId} />
    </div>
  );
}
