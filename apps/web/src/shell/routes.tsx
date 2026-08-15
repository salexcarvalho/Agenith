import type { Messages } from '../i18n/messages';

export interface NavItem {
  path: string;
  labelKey: keyof Messages;
  available: boolean;
}

// PRD §5 Project navigation list. `available` reflects actual roadmap state:
// Overview/Members have backing data from 003/004; the rest ship in 006-022.
export const NAV_ITEMS: NavItem[] = [
  { path: '/overview', labelKey: 'navOverview', available: true },
  { path: '/brainstorm', labelKey: 'navBrainstorm', available: true },
  { path: '/ideas', labelKey: 'navIdeas', available: true },
  { path: '/boards', labelKey: 'navBoards', available: false },
  { path: '/tasks', labelKey: 'navTasks', available: false },
  { path: '/ai', labelKey: 'navAI', available: false },
  { path: '/runs', labelKey: 'navRuns', available: true },
  { path: '/members', labelKey: 'navMembers', available: true },
  { path: '/integrations', labelKey: 'navIntegrations', available: false },
  { path: '/files', labelKey: 'navFiles', available: false },
  { path: '/settings', labelKey: 'navSettings', available: true },
];
