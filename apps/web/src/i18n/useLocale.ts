import { useState } from 'react';
import { DEFAULT_LOCALE, messages, type Locale } from './messages';

function detectBrowserLocale(): Locale {
  const supported = Object.keys(messages) as Locale[];
  const lang = navigator.language.toLowerCase();
  const match = supported.find((locale) => lang.startsWith(locale.slice(0, 2).toLowerCase()));
  return match ?? DEFAULT_LOCALE;
}

export function useLocale() {
  const [locale, setLocale] = useState<Locale>(detectBrowserLocale);
  return { locale, setLocale, t: messages[locale] };
}
