import { useEffect, useState } from 'react';
import { fetchProfile, type ProfileDto } from '../features/settings/api/settingsClient';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { LanguageSwitcher } from '../i18n/LanguageSwitcher';
import { ThemeSwitcher } from '../theme/ThemeSwitcher';
import { ProjectSwitcher } from './ProjectSwitcher';
import { useTenancyContext } from './useTenancyContext';
import { UserMenu } from './UserMenu';

interface TopbarProps {
  onLogout?: () => void;
}

export function Topbar({ onLogout }: TopbarProps) {
  const { t } = useLocaleContext();
  const { status, current, projects, selectProject } = useTenancyContext();
  const [profile, setProfile] = useState<ProfileDto | null>(null);

  useEffect(() => {
    fetchProfile()
      .then(setProfile)
      .catch(() => setProfile(null));
  }, []);

  const contextLabel =
    status === 'loading'
      ? t.shellLoadingContext
      : status === 'ready' && current
        ? current.name
        : t.shellNoProjectContext;

  return (
    <header className="shell-topbar">
      <strong className="shell-topbar-title">{t.title}</strong>
      {status === 'ready' && current ? (
        <ProjectSwitcher current={current} projects={projects} onSelect={selectProject} label={t.shellProjectSwitcherLabel} />
      ) : (
        <span className="shell-topbar-context">{contextLabel}</span>
      )}
      <div className="shell-topbar-controls">
        <LanguageSwitcher />
        <ThemeSwitcher />
        {profile && <UserMenu profile={profile} onLogout={onLogout} />}
      </div>
    </header>
  );
}
