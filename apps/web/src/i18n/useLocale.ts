import { useState } from 'react';
import { DEFAULT_LOCALE, messages, type Locale, type Messages } from './messages';

function detectBrowserLocale(): Locale {
  const supported = Object.keys(messages) as Locale[];
  const lang = navigator.language.toLowerCase();
  const match = supported.find((locale) => lang.startsWith(locale.slice(0, 2).toLowerCase()));
  return match ?? DEFAULT_LOCALE;
}

export function lookupMessage(locale: Locale, key: keyof Messages): string {
  const defaultMessages = messages[DEFAULT_LOCALE];
  const localeMessages = messages[locale];
  return localeMessages[key] ?? defaultMessages[key];
}

export function useLocale() {
  const [locale, setLocale] = useState<Locale>(detectBrowserLocale);

  // Create a proxy that applies fallback lookup
  const t: Messages = new Proxy(messages[locale], {
    get: (target, prop: string | symbol) => {
      if (typeof prop === 'string' && prop in messages[DEFAULT_LOCALE]) {
        return lookupMessage(locale, prop as keyof Messages);
      }
      return Reflect.get(target, prop);
    },
  }) as Messages;

  return { locale, setLocale, t };
}
