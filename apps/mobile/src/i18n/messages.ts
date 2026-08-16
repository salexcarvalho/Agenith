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
    navIdeas: 'Ideas', navBoards: 'Boards', navApprovals: 'Approvals', navActivity: 'Activity',
    newLabel: 'New', emptyIdeas: 'No ideas yet.', emptyBoards: 'No boards yet.', emptyActivity: 'No recent activity.',
    newIdeaTitle: 'New idea', titleLabel: 'Title', descriptionLabel: 'Description', createLabel: 'Create',
    editLabel: 'Edit', saveLabel: 'Save', commentsTitle: 'Comments', emptyComments: 'No comments yet.',
    addCommentPlaceholder: 'Add a comment', postCommentLabel: 'Post comment', noPriority: 'No priority',
    checklistTitle: 'Checklist', dependenciesTitle: 'Dependencies', moveToLabel: 'Move to…', cancelLabel: 'Cancel',
    approvalInboxTitle: 'Approval inbox', emptyApprovals: 'No pending approvals.', rationalePlaceholder: 'Rationale (required)',
    approveLabel: 'Approve', rejectLabel: 'Reject', aiInstructionPlaceholder: 'Describe what you want help writing',
    aiDraftLabel: 'Ask AI for a draft', acceptLabel: 'Accept', declineLabel: 'Decline',
    ideaCreateDenied: "You don't have permission to create Ideas here.", ideaEditDenied: "You don't have permission to edit this Idea.",
    approvalSelfDenied: 'You cannot decide a request you initiated yourself.', rationaleRequired: 'A rationale is required.',
    approvalDecisionError: 'Could not submit the decision. Please try again.', aiUnavailable: 'AI assistance is unavailable right now — you can still write manually.',
    taskEditDenied: "You don't have permission to edit this Task.", wipLimitError: 'This column is at its WIP limit.',
    stalePositionError: 'This task was already moved elsewhere — refresh and try again.', moveTaskError: 'Could not move the task. Please try again.',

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
    navIdeas: 'Ideias', navBoards: 'Quadros', navApprovals: 'Aprovações', navActivity: 'Atividade',
    newLabel: 'Nova', emptyIdeas: 'Nenhuma ideia ainda.', emptyBoards: 'Nenhum quadro ainda.', emptyActivity: 'Nenhuma atividade recente.',
    newIdeaTitle: 'Nova ideia', titleLabel: 'Título', descriptionLabel: 'Descrição', createLabel: 'Criar',
    editLabel: 'Editar', saveLabel: 'Salvar', commentsTitle: 'Comentários', emptyComments: 'Nenhum comentário ainda.',
    addCommentPlaceholder: 'Adicionar comentário', postCommentLabel: 'Publicar comentário', noPriority: 'Sem prioridade',
    checklistTitle: 'Checklist', dependenciesTitle: 'Dependências', moveToLabel: 'Mover para…', cancelLabel: 'Cancelar',
    approvalInboxTitle: 'Caixa de aprovações', emptyApprovals: 'Nenhuma aprovação pendente.', rationalePlaceholder: 'Justificativa (obrigatória)',
    approveLabel: 'Aprovar', rejectLabel: 'Rejeitar', aiInstructionPlaceholder: 'Descreva o texto em que deseja ajuda',
    aiDraftLabel: 'Pedir rascunho à IA', acceptLabel: 'Aceitar', declineLabel: 'Recusar',
    ideaCreateDenied: 'Você não tem permissão para criar Ideias aqui.', ideaEditDenied: 'Você não tem permissão para editar esta Ideia.',
    approvalSelfDenied: 'Você não pode decidir uma solicitação iniciada por você.', rationaleRequired: 'Uma justificativa é obrigatória.',
    approvalDecisionError: 'Não foi possível enviar a decisão. Tente novamente.', aiUnavailable: 'A assistência de IA está indisponível agora — você ainda pode escrever manualmente.',
    taskEditDenied: 'Você não tem permissão para editar esta Tarefa.', wipLimitError: 'Esta coluna atingiu o limite de WIP.',
    stalePositionError: 'Esta tarefa já foi movida — atualize e tente novamente.', moveTaskError: 'Não foi possível mover a tarefa. Tente novamente.',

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
