import { useLocaleContext } from '../i18n/LocaleProvider';
import { usePreferences } from '../preferences/usePreferences';
import type { ThemeMode } from './useTheme';

const MODES: ThemeMode[] = ['light', 'dark', 'system'];

export function ThemeSwitcher() {
  const { t } = useLocaleContext();
  const { mode, setMode } = usePreferences();

  const labelFor = (value: ThemeMode) =>
    value === 'light' ? t.themeLight : value === 'dark' ? t.themeDark : t.themeSystem;

  return (
    <fieldset className="theme-switcher" aria-label={t.themeSwitcherLabel}>
      <legend className="visually-hidden">{t.themeSwitcherLabel}</legend>
      {MODES.map((value) => (
        <label key={value} className="theme-switcher-option">
          <input
            type="radio"
            name="theme-mode"
            value={value}
            checked={mode === value}
            onChange={() => setMode(value)}
          />
          {labelFor(value)}
        </label>
      ))}
    </fieldset>
  );
}
