import { useEffect, useRef, useState, type FormEvent } from 'react';
import { AuthApiError, changePassword } from '../../auth/api/authClient';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { MyInvitations } from '../members/MyInvitations';
import { AccountLifecycle } from './AccountLifecycle';
import { fetchProfile, removeAvatar, updateDisplayName, uploadAvatar, type ProfileDto } from './api/settingsClient';

export function AccountSettings() {
  const { t } = useLocaleContext();
  const [profile, setProfile] = useState<ProfileDto | null>(null);
  const [displayName, setDisplayName] = useState('');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const avatarInputRef = useRef<HTMLInputElement>(null);

  async function reload() {
    const data = await fetchProfile();
    setProfile(data);
    setDisplayName(data.display_name ?? '');
  }

  useEffect(() => {
    reload();
  }, []);

  async function handleSaveDisplayName(e: FormEvent) {
    e.preventDefault();
    await updateDisplayName(displayName.trim() === '' ? null : displayName);
    await reload();
  }

  async function handleAvatarChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadAvatar(file);
    if (avatarInputRef.current) avatarInputRef.current.value = '';
    await reload();
  }

  async function handleRemoveAvatar() {
    await removeAvatar();
    await reload();
  }

  async function handleChangePassword(e: FormEvent) {
    e.preventDefault();
    setPasswordMessage(null);
    setPasswordError(null);
    try {
      await changePassword(currentPassword, newPassword);
      setPasswordMessage(t.settingsPasswordChanged);
      setCurrentPassword('');
      setNewPassword('');
    } catch (error) {
      if (error instanceof AuthApiError && error.code === 'invalid_current_password') {
        setPasswordError(t.settingsInvalidCurrentPassword);
      } else {
        setPasswordError(t.errorGeneric);
      }
    }
  }

  if (!profile) {
    return <p className="state-loading" role="status">{t.settingsLoading}</p>;
  }

  return (
    <div className="account-settings">
      <section>
        <h2>{t.settingsAccountTitle}</h2>
        <p className="account-settings-email">{profile.email}</p>

        <div className="account-settings-avatar">
          {profile.avatar_url ? (
            <img src={profile.avatar_url} alt="" width={64} height={64} />
          ) : (
            <span className="account-settings-avatar-fallback">
              {(profile.display_name ?? profile.email).slice(0, 1).toUpperCase()}
            </span>
          )}
          <label>
            <span>{t.settingsUploadAvatar}</span>
            <input ref={avatarInputRef} type="file" accept="image/png,image/jpeg,image/webp" onChange={handleAvatarChange} />
          </label>
          {profile.avatar_url && (
            <Button variant="secondary" onClick={handleRemoveAvatar}>
              {t.settingsRemoveAvatar}
            </Button>
          )}
        </div>

        <form onSubmit={handleSaveDisplayName}>
          <label>
            {t.settingsDisplayNameLabel}
            <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
          </label>
          <Button type="submit">{t.settingsSave}</Button>
        </form>
      </section>

      <section>
        <h2>{t.settingsChangePasswordTitle}</h2>
        {passwordMessage && <p role="status">{passwordMessage}</p>}
        {passwordError && <p role="alert">{passwordError}</p>}
        <form onSubmit={handleChangePassword}>
          <label>
            {t.settingsCurrentPasswordLabel}
            <input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
          </label>
          <label>
            {t.settingsNewPasswordLabel}
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </label>
          <Button type="submit">{t.settingsChangePasswordSubmit}</Button>
        </form>
      </section>

      <MyInvitations />

      <AccountLifecycle />
    </div>
  );
}
