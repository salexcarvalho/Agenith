import { useEffect, useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { decideProjectInvitation, fetchAuthorizationAuditEvents, fetchProjectInvitations, lookupInviteeByEmail, proposeProjectInvitation, type AuthorizationAuditEventDto, type InvitationDto } from './api/membersClient';

const PROJECT_ROLES = ['PROJECT_MANAGER', 'EDITOR', 'MEMBER', 'VIEWER'];

export function AccessGovernance({ projectId, organizationId }: { projectId: string; organizationId: string }) {
  const { t, locale } = useLocaleContext();
  const [invitations, setInvitations] = useState<InvitationDto[]>([]);
  const [events, setEvents] = useState<AuthorizationAuditEventDto[]>([]);
  const [inviteeEmail, setInviteeEmail] = useState('');
  const [role, setRole] = useState('MEMBER');
  const [error, setError] = useState<string | null>(null);
  const refresh = () => Promise.all([fetchProjectInvitations(projectId).then(setInvitations), fetchAuthorizationAuditEvents(organizationId).then(setEvents)]).catch(() => setError(t.membersGovernanceLoadError));
  useEffect(() => { void refresh(); }, [projectId, organizationId]);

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
    {invitations.length === 0 ? <p className="state-empty">{t.membersInvitationsEmpty}</p> : <div className="ds-table-wrap"><table className="ds-table"><thead><tr><th>{t.membersInviteeIdLabel}</th><th>{t.membersRoleLabel}</th><th>{t.membersInvitationState}</th><th>{t.membersActions}</th></tr></thead><tbody>
      {invitations.map((invitation) => <tr key={invitation.id}><td><code>{invitation.invitee_user_id}</code></td><td>{invitation.suggested_role}</td><td>{invitation.state}</td><td className="members-list-actions">
        {invitation.state === 'pending' && <><Button variant="secondary" onClick={() => decide(invitation.id, 'approve')}>{t.approve}</Button><Button variant="tertiary" onClick={() => decide(invitation.id, 'reject')}>{t.reject}</Button></>}
        {(invitation.state === 'pending' || invitation.state === 'approved') && <Button variant="tertiary" onClick={() => decide(invitation.id, 'cancel')}>{t.cancel}</Button>}
      </td></tr>)}
    </tbody></table></div>}
    <h2>{t.membersAuditTitle}</h2>
    {events.length === 0 ? <p className="state-empty">{t.membersAuditEmpty}</p> : <ol className="members-audit-list">{events.map((item) => <li key={item.id}><strong>{item.event_type}</strong><span>{new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(item.created_at))}</span><code>{item.subject_user_id ?? item.actor_user_id}</code></li>)}</ol>}
  </section>;
}
