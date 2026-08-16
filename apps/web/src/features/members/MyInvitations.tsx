import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { acceptInvitation, fetchMyInvitations, type MyInvitationDto } from './api/membersClient';

/** Discoverable "my invitations" view (feature 027) — closes the gap where accepting an
 * invitation required already knowing its ID from a notification. */
export function MyInvitations() {
  const { t } = useLocaleContext();
  const [invitations, setInvitations] = useState<MyInvitationDto[]>([]);
  const [error, setError] = useState<string | null>(null);

  const refresh = () => { void fetchMyInvitations().then(setInvitations).catch(() => setInvitations([])); };
  useEffect(refresh, []);

  async function handleAccept(invitationId: string) {
    setError(null);
    try {
      await acceptInvitation(invitationId);
      refresh();
    } catch {
      setError(t.errorGeneric);
    }
  }

  return (
    <section className="my-invitations">
      <h2>{t.myInvitationsTitle}</h2>
      {error && <p role="alert">{error}</p>}
      {invitations.length === 0 ? (
        <p className="state-empty">{t.myInvitationsEmpty}</p>
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <tbody>
              {invitations.map((invitation) => (
                <tr key={invitation.id}>
                  <td>{invitation.project_name}</td>
                  <td>{invitation.suggested_role}</td>
                  <td><Button onClick={() => handleAccept(invitation.id)}>{t.myInvitationsAccept}</Button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
