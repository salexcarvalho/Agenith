import { useLocaleContext } from './LocaleProvider';
import { usePreferences } from '../preferences/usePreferences';
import type { Locale } from './messages';

const LOCALES: Locale[] = ['en-US', 'pt-BR'];

export function LanguageSwitcher() {
  const { t } = useLocaleContext();
  const { locale, setLocale } = usePreferences();

  return (
    <label className="language-switcher">
      <span className="visually-hidden">{t.languageSwitcherLabel}</span>
      <select
        aria-label={t.languageSwitcherLabel}
        value={locale}
        onChange={(event) => setLocale(event.target.value as Locale)}
      >
        {LOCALES.map((code) => (
          <option key={code} value={code}>
            {code === 'en-US' ? t.languageNameEnUS : t.languageNamePtBR}
          </option>
        ))}
      </select>
    </label>
  );
}
