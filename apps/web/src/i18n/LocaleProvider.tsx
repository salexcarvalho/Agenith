import { createContext, useContext, useEffect, useMemo, useState, ReactNode } from 'react';
import { DEFAULT_LOCALE, messages, type Locale, type Messages } from './messages';
import { lookupMessage } from './useLocale';

function detectBrowserLocale(): Locale {
  const supported = Object.keys(messages) as Locale[];
  const lang = navigator.language.toLowerCase();
  const match = supported.find((locale) => lang.startsWith(locale.slice(0, 2).toLowerCase()));
  return match ?? DEFAULT_LOCALE;
}

interface LocaleContextValue {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: Messages;
}

const LocaleContext = createContext<LocaleContextValue | undefined>(undefined);

interface LocaleProviderProps {
  children: ReactNode;
}

export function LocaleProvider({ children }: LocaleProviderProps) {
  const [locale, setLocaleState] = useState<Locale>(detectBrowserLocale);

  // `index.html` ships `lang="en"`, but the locale is detected at runtime and switchable from
  // the topbar. Leaving the attribute stale makes a screen reader pronounce pt-BR copy with
  // English phonemes — WCAG 3.1.1 Language of Page.
  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  // Proxy that applies fallback lookup. Memoized on `locale`: a fresh Proxy per render gives
  // every consumer of `t` a new identity, defeating memoization downstream.
  const t: Messages = useMemo(
    () =>
      new Proxy(messages[locale], {
        get: (target, prop: string | symbol) => {
          if (typeof prop === 'string' && prop in messages[DEFAULT_LOCALE]) {
            return lookupMessage(locale, prop as keyof Messages);
          }
          return Reflect.get(target, prop);
        },
      }) as Messages,
    [locale],
  );

  const value: LocaleContextValue = useMemo(
    () => ({ locale, setLocale: setLocaleState, t }),
    [locale, t],
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocaleContext(): LocaleContextValue {
  const context = useContext(LocaleContext);
  if (!context) {
    throw new Error('useLocaleContext must be used within a LocaleProvider');
  }
  return context;
}
