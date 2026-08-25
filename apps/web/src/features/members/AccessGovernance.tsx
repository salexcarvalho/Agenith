import { Check, Envelope, Prohibit, X } from '@phosphor-icons/react';
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
import { IconButton } from '../../ui/IconButton';
import { decideProjectInvitation, fetchAuthorizationAuditEvents, fetchProjectInvitations, lookupInviteeByEmail, proposeProjectInvitation, type AuthorizationAuditEventDto, type InvitationDto } from './api/membersClient';

const PROJECT_ROLES = ['PROJECT_MANAGER', 'EDITOR', 'MEMBER', 'VIEWER', 'GUEST'];

export function AccessGovernance({ projectId, organizationId }: { projectId: string; organizationId: string }) {
  const { t, locale } = useLocaleContext();
  const [invitations, setInvitations] = useState<InvitationDto[]>([]);
  const [events, setEvents] = useState<AuthorizationAuditEventDto[]>([]);
  const [inviteeEmail, setInviteeEmail] = useState('');
  const [role, setRole] = useState('MEMBER');
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(() => Promise.all([fetchProjectInvitations(projectId).then(setInvitations), fetchAuthorizationAuditEvents(organizationId).then(setEvents)]).catch(() => setError(t.membersGovernanceLoadError)), [projectId, organizationId, t.membersGovernanceLoadError]);
  useEffect(() => { void refresh(); }, [refresh]);

  async function submit(event: FormEvent) {
    event.preventDefault(); setError(null);
    let inviteeId: string;
    try {
      inviteeId = (await lookupInviteeByEmail(projectId, inviteeEmail.trim())).user_id;
    } catch {
      setError(t.membersInviteeNotFound);
      return;
    }
    try {
      await proposeProjectInvitation(projectId, inviteeId, role);
      setInviteeEmail('');
      await refresh();
    } catch {
      setError(t.membersManageForbidden);
    }
  }
  async function decide(id: string, action: 'approve' | 'reject' | 'cancel') {
    setError(null);
    try { await decideProjectInvitation(projectId, id, action); await refresh(); }
    catch { setError(t.membersManageForbidden); }
  }

  return <section className="access-governance">
    <h2>{t.membersInvitationsTitle}</h2><p className="field-help">{t.membersInvitationHelp}</p>
    {error && <p className="state-error" role="alert">{error}</p>}
    <form className="members-invitation-form" onSubmit={submit}>
      <label>{t.membersInviteeEmailLabel}<input type="email" value={inviteeEmail} onChange={(event) => setInviteeEmail(event.target.value)} required /></label>
      <label>{t.membersRoleLabel}<select value={role} onChange={(event) => setRole(event.target.value)}>{PROJECT_ROLES.map((item) => <option key={item}>{item}</option>)}</select></label>
      <Button type="submit">{t.membersInviteAction}</Button>
    </form>
    <DataTable
      caption={t.membersInvitationsTitle}
      columns={[
        {
          key: 'invitee_user_id',
          header: t.membersInviteeIdLabel,
          render: (invitation) => <code>{invitation.invitee_user_id}</code>,
        },
        { key: 'suggested_role', header: t.membersRoleLabel },
        { key: 'state', header: t.membersInvitationState },
      ]}
      rows={invitations}
      rowKey={(invitation) => invitation.id}
      empty={{ icon: Envelope, message: t.membersInvitationsEmpty }}
      rowActions={(invitation) => (
        <>
          {invitation.state === 'pending' && (
            <>
              <IconButton icon={Check} label={t.approve} onClick={() => decide(invitation.id, 'approve')} />
              <IconButton icon={X} label={t.reject} onClick={() => decide(invitation.id, 'reject')} />
            </>
          )}
          {(invitation.state === 'pending' || invitation.state === 'approved') && (
            <IconButton icon={Prohibit} label={t.cancel} onClick={() => decide(invitation.id, 'cancel')} />
          )}
        </>
      )}
    />
    <h2>{t.membersAuditTitle}</h2>
    {events.length === 0 ? <p className="state-empty">{t.membersAuditEmpty}</p> : <ol className="members-audit-list">{events.map((item) => <li key={item.id}><strong>{item.event_type}</strong><span>{new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(item.created_at))}</span><code>{item.subject_user_id ?? item.actor_user_id}</code></li>)}</ol>}
  </section>;
}
