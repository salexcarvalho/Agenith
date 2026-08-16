import type { Messages } from '../i18n/messages';

export interface NavItem {
  path: string;
  labelKey: keyof Messages;
  available: boolean;
}

// PRD §5 Project navigation list. `available` reflects what actually has a screen behind
// it, backed by a real RBAC-checked endpoint — never aspiration (feature 023's audit.md is
// the record of how each item below was actually verified, not assumed).
//
// `AI` was retired as a separate item (feature 023): the existing `Runs` screen (spec 012's
// agent catalog/start-run/timeline) already covers project-facing AI usage; a second, empty
// "AI" entry would only have duplicated it.
export const NAV_ITEMS: NavItem[] = [
  { path: '/overview', labelKey: 'navOverview', available: true },
  { path: '/brainstorm', labelKey: 'navBrainstorm', available: true },
  { path: '/ideas', labelKey: 'navIdeas', available: true },
  { path: '/boards', labelKey: 'navBoards', available: true },
  { path: '/tasks', labelKey: 'navTasks', available: true },
  { path: '/approvals', labelKey: 'navApprovals', available: true },
  { path: '/speckit', labelKey: 'navSpecKit', available: true },
  { path: '/runs', labelKey: 'navRuns', available: true },
  { path: '/members', labelKey: 'navMembers', available: true },
  { path: '/integrations', labelKey: 'navIntegrations', available: true },
  { path: '/files', labelKey: 'navFiles', available: true },
  { path: '/notifications', labelKey: 'navNotifications', available: true },
  { path: '/ai-admin', labelKey: 'navAIAdmin', available: true },
  { path: '/settings', labelKey: 'navSettings', available: true },
];
