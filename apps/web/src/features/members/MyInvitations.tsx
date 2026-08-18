import { Check, Envelope } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { DataTable } from '../../ui/DataTable';
import { IconButton } from '../../ui/IconButton';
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
      {error && <p className="state-error" role="alert">{error}</p>}
      <DataTable
        caption={t.myInvitationsTitle}
        columns={[
          { key: 'project_name', header: t.myInvitationsProjectColumn },
          { key: 'suggested_role', header: t.membersRoleLabel },
        ]}
        rows={invitations}
        rowKey={(invitation) => invitation.id}
        empty={{ icon: Envelope, message: t.myInvitationsEmpty }}
        rowActions={(invitation) => (
          <IconButton icon={Check} label={t.myInvitationsAccept} onClick={() => handleAccept(invitation.id)} />
        )}
      />
    </section>
  );
}
