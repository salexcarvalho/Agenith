import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { fetchProfile, type ProfileDto } from '../features/settings/api/settingsClient';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { LanguageSwitcher } from '../i18n/LanguageSwitcher';
import { ThemeSwitcher } from '../theme/ThemeSwitcher';
import { useTenancyContext } from './useTenancyContext';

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
      {status === 'ready' && current ? <label className="shell-project-switcher">
        <span className="visually-hidden">{t.shellProjectSwitcherLabel}</span>
        <select value={current.id} onChange={(event) => selectProject(event.target.value)} aria-label={t.shellProjectSwitcherLabel}>
          {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
        </select>
      </label> : <span className="shell-topbar-context">{contextLabel}</span>}
      <div className="shell-topbar-controls">
        <LanguageSwitcher />
        <ThemeSwitcher />
        {profile && (
          <Link to="/settings" className="shell-user-identity">
            {profile.avatar_url ? (
              <img src={profile.avatar_url} alt="" width={28} height={28} />
            ) : (
              <span className="shell-user-avatar-fallback">
                {(profile.display_name ?? profile.email).slice(0, 1).toUpperCase()}
              </span>
            )}
            <span>{profile.display_name ?? profile.email}</span>
          </Link>
        )}
        {onLogout && (
          <button type="button" onClick={onLogout}>
            {t.logoutSubmit}
          </button>
        )}
      </div>
    </header>
  );
}
