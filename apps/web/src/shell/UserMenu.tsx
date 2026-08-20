import { CaretDown, UserCircle, Gear, SignOut } from '@phosphor-icons/react';
import { useCallback, useRef, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useDismissable } from '../ui/useDismissable';
import { usePopoverKeyboard } from '../ui/usePopoverKeyboard';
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
  const menuRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  // Stable identity: `useDismissable` and `usePopoverKeyboard` both take this as a dependency,
  // and a fresh function each render made them tear down and re-register three document
  // listeners on every parent render.
  const close = useCallback(() => {
    setOpen(false);
    triggerRef.current?.focus();
  }, []);

  useDismissable(rootRef, open, close);
  // `role="menu"` announces a collection its users then drive with Arrow / Home / End. The
  // role was here; the keys were not, so the announcement promised more than the menu did.
  const handleMenuKeyDown = usePopoverKeyboard(menuRef, open, close);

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
        <div
          ref={menuRef}
          className="shell-user-menu-popover"
          role="menu"
          aria-label={t.userMenuProfile}
          // The container carries the key handler for the whole collection, so it has to be a
          // focus target itself — -1 keeps it out of the tab order while still allowing that.
          tabIndex={-1}
          onKeyDown={handleMenuKeyDown}
        >
          <div className="shell-user-menu-header">
            <span className="shell-user-menu-name">{profile.display_name ?? profile.email}</span>
            <span className="shell-user-menu-email">{profile.email}</span>
          </div>
          {/* Roving tabindex: the menu is a single tab stop, arrows move inside it. */}
          <Link to="/settings" role="menuitem" tabIndex={0} onClick={close}>
            <UserCircle size={16} weight="regular" aria-hidden="true" />
            {t.userMenuProfile}
          </Link>
          <Link to="/settings" role="menuitem" tabIndex={-1} onClick={close}>
            <Gear size={16} weight="regular" aria-hidden="true" />
            {t.userMenuSettings}
          </Link>
          {onLogout && (
            <button
              type="button"
              role="menuitem"
              tabIndex={-1}
              className="shell-user-menu-logout"
              onClick={() => { close(); onLogout(); }}
            >
              <SignOut size={16} weight="regular" aria-hidden="true" />
              {t.userMenuLogout}
            </button>
          )}
        </div>
      )}
    </div>
  );
}