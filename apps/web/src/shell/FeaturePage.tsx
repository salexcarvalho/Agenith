import { Suspense, lazy } from 'react';
import type { ReactElement } from 'react';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { ScreenErrorBoundary } from '../ui/ScreenErrorBoundary';
import { useTenancyContext } from './useTenancyContext';
import type { NavItem } from './routes';

interface FeaturePageProps {
  item: NavItem;
}

interface RenderContext {
  projectId: string | null;
}

/* Route-level code splitting. Statically importing all 17 feature screens put every one of
   them — the brainstorm canvas, the SpecKit editor, the usage report — into the single chunk
   the app serves on first paint, so opening Approvals downloaded Brainstorm too.

   `lazy` is called at module scope (never inside render, which would remount the screen on
   every pass); each entry becomes its own chunk, fetched when its route is first visited. */
const ProjectOverview = lazy(() =>
  import('../features/overview/ProjectOverview').then((m) => ({ default: m.ProjectOverview })),
);
const ProjectsPage = lazy(() =>
  import('../features/projects/ProjectsPage').then((m) => ({ default: m.ProjectsPage })),
);
const OrganizationsPage = lazy(() =>
  import('../features/tenancy/OrganizationsPage').then((m) => ({ default: m.OrganizationsPage })),
);
const WorkspacesPage = lazy(() =>
  import('../features/tenancy/WorkspacesPage').then((m) => ({ default: m.WorkspacesPage })),
);
const Canvas = lazy(() => import('../features/brainstorm/Canvas').then((m) => ({ default: m.Canvas })));
const IdeasList = lazy(() => import('../features/ideas/IdeasList').then((m) => ({ default: m.IdeasList })));
const AgentsPage = lazy(() => import('../features/agents/AgentsPage').then((m) => ({ default: m.AgentsPage })));
const MembersList = lazy(() =>
  import('../features/members/MembersList').then((m) => ({ default: m.MembersList })),
);
const BoardsList = lazy(() => import('../features/boards/BoardsList').then((m) => ({ default: m.BoardsList })));
const TasksList = lazy(() => import('../features/tasks/TasksList').then((m) => ({ default: m.TasksList })));
const ApprovalsPage = lazy(() =>
  import('../features/approvals/ApprovalsPage').then((m) => ({ default: m.ApprovalsPage })),
);
const SpecKitPage = lazy(() => import('../features/speckit/SpecKitPage').then((m) => ({ default: m.SpecKitPage })));
const NotificationsPage = lazy(() =>
  import('../features/notifications/NotificationsPage').then((m) => ({ default: m.NotificationsPage })),
);
const AIUsagePage = lazy(() => import('../features/ai/usage/AIUsagePage').then((m) => ({ default: m.AIUsagePage })));
const FilesList = lazy(() => import('../features/files/FilesList').then((m) => ({ default: m.FilesList })));
const IntegrationsPage = lazy(() =>
  import('../features/integrations/IntegrationsPage').then((m) => ({ default: m.IntegrationsPage })),
);
const SettingsPage = lazy(() =>
  import('../features/settings/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);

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

/** Holds the screen's real height while its chunk arrives. A one-line "Loading…" collapsed
 *  the content column and bounced the page on every first visit; the design system already
 *  says skeletons, not a spinner dropped in the middle of the content. */
function ScreenSkeleton({ label }: { label: string }) {
  return (
    <div className="screen-skeleton" aria-busy="true" aria-live="polite" aria-label={label}>
      <span className="ds-skeleton-bar screen-skeleton-title" />
      <span className="ds-skeleton-bar" />
      <span className="ds-skeleton-bar" />
      <span className="ds-skeleton-bar screen-skeleton-short" />
    </div>
  );
}

export function FeaturePage({ item }: FeaturePageProps) {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;

  const render = item.available ? RENDERERS[item.path] : undefined;
  const rendered = render?.({ projectId });

  if (rendered) {
    // Boundary outside Suspense: a chunk that never arrives throws while Suspense is still
    // waiting, so the boundary has to be the outer one to catch it.
    return (
      <ScreenErrorBoundary resetKey={item.path} t={t}>
        <Suspense fallback={<ScreenSkeleton label={t.shellLoadingContext} />}>{rendered}</Suspense>
      </ScreenErrorBoundary>
    );
  }

  return (
    <section className="shell-feature-page">
      <h1>{t[item.labelKey]}</h1>
      {!item.available && <p className="state-empty state-unavailable">{t.notYetAvailable}</p>}
    </section>
  );
}
