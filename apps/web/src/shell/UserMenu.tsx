import { CaretDown, UserCircle, Gear, SignOut } from '@phosphor-icons/react';
import { useRef, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useDismissable } from '../ui/useDismissable';
import type { ProfileDto } from '../features/settings/api/settingsClient';

interface UserMenuProps {
  profile: ProfileDto;
  onLogout?: () => void;
}

/** Topbar identity + dropdown: Profile, Settings, and Sign out. */
export function UserMenu({ profile, onLogout }: UserMenuProps) {
  const { t } = useLocaleContext();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  function close() {
    setOpen(false);
    triggerRef.current?.focus();
  }

  useDismissable(rootRef, open, close);

  return (
    <div className="shell-user-menu" ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        className="shell-user-identity"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={t.userMenuProfile}
        onClick={() => setOpen((value) => !value)}
      >
        {profile.avatar_url ? (
          <img src={profile.avatar_url} alt="" width={28} height={28} />
        ) : (
          <span className="shell-user-avatar-fallback">
            {(profile.display_name ?? profile.email).slice(0, 1).toUpperCase()}
          </span>
        )}
        <span>{profile.display_name ?? profile.email}</span>
        <CaretDown size={12} weight="bold" aria-hidden="true" />
      </button>
      {open && (
        <div className="shell-user-menu-popover" role="menu" aria-label={t.userMenuProfile}>
          <div className="shell-user-menu-header">
            <span className="shell-user-menu-name">{profile.display_name ?? profile.email}</span>
            <span className="shell-user-menu-email">{profile.email}</span>
          </div>
          <Link to="/settings" role="menuitem" onClick={close}>
            <UserCircle size={16} weight="regular" aria-hidden="true" />
            {t.userMenuProfile}
          </Link>
          <Link to="/settings" role="menuitem" onClick={close}>
            <Gear size={16} weight="regular" aria-hidden="true" />
            {t.userMenuSettings}
          </Link>
          {onLogout && (
            <button type="button" role="menuitem" className="shell-user-menu-logout" onClick={() => { close(); onLogout(); }}>
              <SignOut size={16} weight="regular" aria-hidden="true" />
              {t.userMenuLogout}
            </button>
          )}
        </div>
      )}
    </div>
  );
}