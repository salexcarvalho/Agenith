// Key names mirror apps/web/src/i18n/messages.ts (FR-008) — same catalog structure, a mobile
// subset plus additive keys for screens Web doesn't have yet (org/workspace/project browsing).
export const messages = {
  'en-US': {
    title: 'Agenith',
    loginTitle: 'Log in',
    registerEmailLabel: 'Email',
    registerPasswordLabel: 'Password',
    loginSubmit: 'Log in',
    logoutSubmit: 'Log out',
    errorInvalidCredentials: 'Incorrect email or password.',
    errorGeneric: 'Something went wrong. Please try again.',
    errorRateLimited: 'Too many attempts. Please try again later.',

    navOrganizations: 'Organizations',
    navWorkspaces: 'Workspaces',
    navProjects: 'Projects',
    projectOverviewTitle: 'Project overview',

    emptyOrganizations: "You don't belong to any organization yet.",
    emptyWorkspaces: 'No workspaces here yet.',
    emptyProjects: 'No projects here yet.',

    errorNotFound: "You don't have access to this.",
    errorServerError: 'Unexpected error. Please try again.',
    errorOffline: 'You appear to be offline.',
    retryLabel: 'Retry',
    loadingLabel: 'Loading…',

    pushPermissionTitle: 'Enable push notifications?',
    pushPermissionBody: "Get notified about approvals, comments, and updates even when you're not in the app.",
    pushPermissionEnable: 'Enable',
    pushPermissionDismiss: 'Not now',
    pushPermissionDenied: "Push is off — you can turn it on in your device's system settings.",
  },
  'pt-BR': {
    title: 'Agenith',
    loginTitle: 'Entrar',
    registerEmailLabel: 'E-mail',
    registerPasswordLabel: 'Senha',
    loginSubmit: 'Entrar',
    logoutSubmit: 'Sair',
    errorInvalidCredentials: 'E-mail ou senha incorretos.',
    errorGeneric: 'Algo deu errado. Tente novamente.',
    errorRateLimited: 'Muitas tentativas. Tente novamente mais tarde.',

    navOrganizations: 'Organizações',
    navWorkspaces: 'Workspaces',
    navProjects: 'Projetos',
    projectOverviewTitle: 'Visão geral do projeto',

    emptyOrganizations: 'Você ainda não pertence a nenhuma organização.',
    emptyWorkspaces: 'Nenhum workspace por aqui ainda.',
    emptyProjects: 'Nenhum projeto por aqui ainda.',

    errorNotFound: 'Você não tem acesso a isso.',
    errorServerError: 'Erro inesperado. Tente novamente.',
    errorOffline: 'Parece que você está offline.',
    retryLabel: 'Tentar novamente',
    loadingLabel: 'Carregando…',

    pushPermissionTitle: 'Ativar notificações push?',
    pushPermissionBody: 'Receba avisos de aprovações, comentários e atualizações mesmo fora do app.',
    pushPermissionEnable: 'Ativar',
    pushPermissionDismiss: 'Agora não',
    pushPermissionDenied: 'Push desativado — você pode ativar nas configurações do sistema do seu aparelho.',
  },
} as const;

export type Locale = keyof typeof messages;
export type MessageKey = keyof (typeof messages)['en-US'];

export const DEFAULT_LOCALE: Locale = 'en-US';

export function isSupportedLocale(value: string | undefined | null): value is Locale {
  return value === 'en-US' || value === 'pt-BR';
}
