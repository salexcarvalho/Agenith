import { useLocaleContext } from '../i18n/LocaleProvider';
import { LanguageSwitcher } from '../i18n/LanguageSwitcher';
import { ThemeSwitcher } from '../theme/ThemeSwitcher';
import { useTenancyContext } from './useTenancyContext';

interface TopbarProps {
  onLogout?: () => void;
}

export function Topbar({ onLogout }: TopbarProps) {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();

  const contextLabel =
    status === 'loading'
      ? t.shellLoadingContext
      : status === 'ready' && current
        ? `${current.organization_name} / ${current.workspace_name} / ${current.name}`
        : t.shellNoProjectContext;

  return (
    <header className="shell-topbar">
      <strong className="shell-topbar-title">{t.title}</strong>
      <span className="shell-topbar-context">{contextLabel}</span>
      <div className="shell-topbar-controls">
        <LanguageSwitcher />
        <ThemeSwitcher />
        {onLogout && (
          <button type="button" onClick={onLogout}>
            {t.logoutSubmit}
          </button>
        )}
      </div>
    </header>
  );
}
