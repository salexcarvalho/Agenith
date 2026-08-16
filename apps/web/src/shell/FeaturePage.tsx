import { AgentsPage } from '../features/agents/AgentsPage';
import { AIAdminPage } from '../features/ai-admin/AIAdminPage';
import { BoardsList } from '../features/boards/BoardsList';
import { ApprovalsPage } from '../features/approvals/ApprovalsPage';
import { Canvas } from '../features/brainstorm/Canvas';
import { FilesList } from '../features/files/FilesList';
import { IdeasList } from '../features/ideas/IdeasList';
import { IntegrationsPage } from '../features/integrations/IntegrationsPage';
import { MembersList } from '../features/members/MembersList';
import { ProjectOverview } from '../features/overview/ProjectOverview';
import { NotificationsPage } from '../features/notifications/NotificationsPage';
import { SettingsPage } from '../features/settings/SettingsPage';
import { SpecKitPage } from '../features/speckit/SpecKitPage';
import { TasksList } from '../features/tasks/TasksList';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useTenancyContext } from './useTenancyContext';
import type { NavItem } from './routes';

interface FeaturePageProps {
  item: NavItem;
}

export function FeaturePage({ item }: FeaturePageProps) {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;

  if (item.available && item.path === '/overview') {
    return <ProjectOverview />;
  }

  if (item.available && item.path === '/brainstorm') {
    return <Canvas />;
  }
  if (item.available && item.path === '/ideas') {
    return <IdeasList />;
  }
  if (item.available && item.path === '/runs' && projectId) {
    return <AgentsPage projectId={projectId} />;
  }
  if (item.available && item.path === '/members') {
    return <MembersList />;
  }
  if (item.available && item.path === '/boards') {
    return <BoardsList />;
  }
  if (item.available && item.path === '/tasks') {
    return <TasksList />;
  }
  if (item.available && item.path === '/approvals') {
    return <ApprovalsPage />;
  }
  if (item.available && item.path === '/speckit') {
    return <SpecKitPage />;
  }
  if (item.available && item.path === '/notifications') {
    return <NotificationsPage />;
  }
  if (item.available && item.path === '/ai-admin') {
    return <AIAdminPage />;
  }
  if (item.available && item.path === '/files') {
    return <FilesList />;
  }
  if (item.available && item.path === '/integrations') {
    return <IntegrationsPage />;
  }
  if (item.available && item.path === '/settings') {
    return <SettingsPage />;
  }

  return (
    <section className="shell-feature-page">
      <h1>{t[item.labelKey]}</h1>
      {!item.available && <p className="state-empty state-unavailable">{t.notYetAvailable}</p>}
    </section>
  );
}
