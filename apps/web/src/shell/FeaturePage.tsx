import type { ReactElement } from 'react';
import { AgentsPage } from '../features/agents/AgentsPage';
import { AIUsagePage } from '../features/ai/usage/AIUsagePage';
import { BoardsList } from '../features/boards/BoardsList';
import { ApprovalsPage } from '../features/approvals/ApprovalsPage';
import { Canvas } from '../features/brainstorm/Canvas';
import { FilesList } from '../features/files/FilesList';
import { IdeasList } from '../features/ideas/IdeasList';
import { IntegrationsPage } from '../features/integrations/IntegrationsPage';
import { MembersList } from '../features/members/MembersList';
import { ProjectOverview } from '../features/overview/ProjectOverview';
import { NotificationsPage } from '../features/notifications/NotificationsPage';
import { ProjectsPage } from '../features/projects/ProjectsPage';
import { OrganizationsPage } from '../features/tenancy/OrganizationsPage';
import { WorkspacesPage } from '../features/tenancy/WorkspacesPage';
import { SettingsPage } from '../features/settings/SettingsPage';
import { SpecKitPage } from '../features/speckit/SpecKitPage';
import { TasksList } from '../features/tasks/TasksList';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useTenancyContext } from './useTenancyContext';
import type { NavItem } from './routes';

interface FeaturePageProps {
  item: NavItem;
}

interface RenderContext {
  projectId: string | null;
}

const RENDERERS: Record<string, (ctx: RenderContext) => ReactElement | null> = {
  '/overview': () => <ProjectOverview />,
  '/projects': () => <ProjectsPage />,
  '/organizations': () => <OrganizationsPage />,
  '/workspaces': () => <WorkspacesPage />,
  '/brainstorm': () => <Canvas />,
  '/ideas': () => <IdeasList />,
  '/runs': ({ projectId }) => (projectId ? <AgentsPage projectId={projectId} /> : null),
  '/members': () => <MembersList />,
  '/boards': () => <BoardsList />,
  '/tasks': () => <TasksList />,
  '/approvals': () => <ApprovalsPage />,
  '/speckit': () => <SpecKitPage />,
  '/notifications': () => <NotificationsPage />,
  '/ai-usage': () => <AIUsagePage />,
  '/files': () => <FilesList />,
  '/integrations': () => <IntegrationsPage />,
  '/settings': () => <SettingsPage />,
};

export function FeaturePage({ item }: FeaturePageProps) {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;

  const render = item.available ? RENDERERS[item.path] : undefined;
  const rendered = render?.({ projectId });
  if (rendered) return rendered;

  return (
    <section className="shell-feature-page">
      <h1>{t[item.labelKey]}</h1>
      {!item.available && <p className="state-empty state-unavailable">{t.notYetAvailable}</p>}
    </section>
  );
}
