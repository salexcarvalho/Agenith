export const messages = {
  'en-US': {
    title: 'Agenith',
    subtitle: 'Project intelligence with humans in control.',
    foundationNote: 'Foundation shell — feature development follows SpecKit.',
    apiOk: 'API: ok',
    apiUnavailable: 'API unavailable',
    themeLight: 'Light',
    themeDark: 'Dark',
  },
  'pt-BR': {
    title: 'Agenith',
    subtitle: 'Inteligência de projetos com humanos no controle.',
    foundationNote: 'Shell de fundação — o desenvolvimento de features segue o SpecKit.',
    apiOk: 'API: ok',
    apiUnavailable: 'API indisponível',
    themeLight: 'Claro',
    themeDark: 'Escuro',
  },
} as const;

export type Locale = keyof typeof messages;
export type Messages = typeof messages[Locale];

export const DEFAULT_LOCALE: Locale = 'en-US';
