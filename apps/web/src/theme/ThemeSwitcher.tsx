import { Desktop, Moon, Sun } from '@phosphor-icons/react';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { usePreferences } from '../preferences/usePreferences';
import type { ThemeMode } from './useTheme';

const MODES: ThemeMode[] = ['light', 'dark', 'system'];

const ICONS = { light: Sun, dark: Moon, system: Desktop } as const;

export function ThemeSwitcher() {
  const { t } = useLocaleContext();
  const { mode, setMode } = usePreferences();

  const labelFor = (value: ThemeMode) =>
    value === 'light' ? t.themeLight : value === 'dark' ? t.themeDark : t.themeSystem;

  return (
    <fieldset className="theme-switcher" aria-label={t.themeSwitcherLabel}>
      <legend className="visually-hidden">{t.themeSwitcherLabel}</legend>
      {MODES.map((value) => {
        const Icon = ICONS[value];
        return (
          <label key={value} className="theme-switcher-option">
            <input
              type="radio"
              name="theme-mode"
              value={value}
              checked={mode === value}
              onChange={() => setMode(value)}
            />
            <Icon size={14} weight="regular" aria-hidden="true" />
            {/* Under 768px the text is clipped and the icon carries the option. It stays in the
                accessibility tree because it is the radio's label — the whole control would be
                nameless otherwise. */}
            <span className="theme-switcher-option-label">{labelFor(value)}</span>
          </label>
        );
      })}
    </fieldset>
  );
}
