import {
  Brain,
  Bell,
  Buildings,
  Stack,
  ChatCircleDots,
  FileText,
  FolderSimple,
  Folders,
  GitBranch,
  Kanban,
  Lightbulb,
  Robot,
  ChartLineUp,
  SquaresFour,
  UsersThree,
  Gear,
  CheckSquare,
} from '@phosphor-icons/react';
import type { Icon } from '@phosphor-icons/react';
import type { Messages } from '../i18n/messages';

export type NavSection = 'plan-build' | 'automate' | 'team-connections';

export interface NavItem {
  path: string;
  labelKey: keyof Messages;
  available: boolean;
  icon: Icon;
  /** Omitted for items pinned outside any section (Overview, Projects, Notifications, Settings). */
  section?: NavSection;
}

export const NAV_SECTION_LABEL_KEYS: Record<NavSection, keyof Messages> = {
  'plan-build': 'navSectionPlanBuild',
  automate: 'navSectionAutomate',
  'team-connections': 'navSectionTeamConnections',
};

// PRD §5 Project navigation list. `available` reflects what actually has a screen behind
// it, backed by a real RBAC-checked endpoint — never aspiration (feature 023's audit.md is
// the record of how each item below was actually verified, not assumed). `section` groups
// items in the sidebar (redesign phase 5) — Overview/Projects/Notifications/Settings stay
// pinned outside any section.
//
// `AI` was retired as a separate item (feature 023): the existing `Runs` screen (spec 012's
// agent catalog/start-run/timeline) already covers project-facing AI usage; a second, empty
// "AI" entry would only have duplicated it.
export const NAV_ITEMS: NavItem[] = [
  { path: '/overview', labelKey: 'navOverview', available: true, icon: SquaresFour },
  { path: '/projects', labelKey: 'navProjects', available: true, icon: FolderSimple },
  { path: '/brainstorm', labelKey: 'navBrainstorm', available: true, icon: Brain, section: 'plan-build' },
  { path: '/ideas', labelKey: 'navIdeas', available: true, icon: Lightbulb, section: 'plan-build' },
  { path: '/boards', labelKey: 'navBoards', available: true, icon: Kanban, section: 'plan-build' },
  { path: '/tasks', labelKey: 'navTasks', available: true, icon: CheckSquare, section: 'plan-build' },
  { path: '/approvals', labelKey: 'navApprovals', available: true, icon: ChatCircleDots, section: 'plan-build' },
  { path: '/speckit', labelKey: 'navSpecKit', available: true, icon: FileText, section: 'plan-build' },
  { path: '/runs', labelKey: 'navRuns', available: true, icon: Robot, section: 'automate' },
  { path: '/ai-usage', labelKey: 'navAIUsage', available: true, icon: ChartLineUp, section: 'automate' },
  { path: '/organizations', labelKey: 'navOrganizations', available: true, icon: Buildings, section: 'team-connections' },
  { path: '/workspaces', labelKey: 'navWorkspaces', available: true, icon: Stack, section: 'team-connections' },
  { path: '/members', labelKey: 'navMembers', available: true, icon: UsersThree, section: 'team-connections' },
  { path: '/integrations', labelKey: 'navIntegrations', available: true, icon: GitBranch, section: 'team-connections' },
  { path: '/files', labelKey: 'navFiles', available: true, icon: Folders, section: 'team-connections' },
  { path: '/notifications', labelKey: 'navNotifications', available: true, icon: Bell },
  { path: '/settings', labelKey: 'navSettings', available: true, icon: Gear },
];
