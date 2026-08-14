import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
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

  // Create a proxy that applies fallback lookup
  const t: Messages = new Proxy(messages[locale], {
    get: (target, prop: string | symbol) => {
      if (typeof prop === 'string' && prop in messages[DEFAULT_LOCALE]) {
        return lookupMessage(locale, prop as keyof Messages);
      }
      return Reflect.get(target, prop);
    },
  }) as Messages;

  const setLocale = (newLocale: Locale) => {
    setLocaleState(newLocale);
  };

  const value: LocaleContextValue = {
    locale,
    setLocale,
    t,
  };

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocaleContext(): LocaleContextValue {
  const context = useContext(LocaleContext);
  if (!context) {
    throw new Error('useLocaleContext must be used within a LocaleProvider');
  }
  return context;
}
