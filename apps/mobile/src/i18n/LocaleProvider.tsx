import React, { createContext, useContext, useMemo, useState } from 'react';
import { getDeviceLocaleTag } from './deviceLocale';
import { DEFAULT_LOCALE, isSupportedLocale, messages, type Locale, type MessageKey } from './messages';

function deviceLocale(): Locale {
  const tag = getDeviceLocaleTag();
  return isSupportedLocale(tag) ? tag : DEFAULT_LOCALE;
}

interface LocaleContextValue {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: (key: MessageKey) => string;
}

const LocaleContext = createContext<LocaleContextValue | undefined>(undefined);

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocale] = useState<Locale>(deviceLocale);

  const value = useMemo<LocaleContextValue>(
    () => ({
      locale,
      setLocale,
      t: (key: MessageKey) => messages[locale][key],
    }),
    [locale],
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale(): LocaleContextValue {
  const context = useContext(LocaleContext);
  if (!context) throw new Error('useLocale must be used within a LocaleProvider');
  return context;
}
