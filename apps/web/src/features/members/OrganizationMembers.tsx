import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import {
  administrativeDeactivate,
  administrativeReactivate,
  fetchOrganizationMembers,
  MembersApiError,
  updateOrganizationMember,
  type OrganizationMemberDto,
} from './api/membersClient';
import { OwnershipTransferDialog } from './OwnershipTransferDialog';

const ROLES = ['OWNER', 'ADMIN', 'MEMBER'];

const LIFECYCLE_LABEL_KEY = {
  active: 'membersLifecycleActive',
  inactive: 'membersLifecycleInactive',
  deleted: 'membersLifecycleDeleted',
} as const;

export function OrganizationMembers({ organizationId }: { organizationId: string }) {
  const { t } = useLocaleContext();
  const [members, setMembers] = useState<OrganizationMemberDto[]>([]);
  const [editing, setEditing] = useState<OrganizationMemberDto | null>(null);
  const [deactivating, setDeactivating] = useState<OrganizationMemberDto | null>(null);
  const [transferring, setTransferring] = useState(false);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const refresh = () => fetchOrganizationMembers(organizationId).then(setMembers).catch(() => setForbidden(true));
  useEffect(() => { void refresh(); }, [organizationId]);

  async function handleDeactivate() {
    if (!deactivating) return;
    setError(null);
    try {
      await administrativeDeactivate(organizationId, deactivating.user_id);
      refresh();
    } catch (e) {
      setError(e instanceof MembersApiError && e.status === 409 ? t.membersLifecycleActionBlocked : t.membersManageForbidden);
    } finally {
      setDeactivating(null);
    }
  }

  async function handleReactivate(member: OrganizationMemberDto) {
    setError(null);
    try {
      await administrativeReactivate(organizationId, member.user_id);
      refresh();
    } catch {
      setError(t.membersManageForbidden);
    }
  }

  if (forbidden) return <section><h2>{t.membersOrganizationTitle}</h2><p className="state-forbidden">{t.membersOrganizationForbidden}</p></section>;
  return <section className="organization-members"><h2>{t.membersOrganizationTitle}</h2>
    {error && <p className="state-error" role="alert">{error}</p>}
    {members.length === 0 ? <p className="state-empty">{t.membersListEmpty}</p> : <ul>{members.map((member) => <li key={member.user_id}>
      <span className="members-list-email">{member.email}</span><span>{member.role}</span>
      <span className="members-lifecycle-badge">{t.membersLifecycleStateLabel}: {t[LIFECYCLE_LABEL_KEY[member.lifecycle_state]]}</span>
      <Button variant="secondary" onClick={() => setEditing(member)}>{t.membersEditAction}</Button>
      {member.role === 'OWNER' && (
        <Button variant="secondary" onClick={() => setTransferring(true)}>{t.membersTransferOwnershipAction}</Button>
      )}
      {member.lifecycle_state === 'active' && (
        <Button variant="secondary" onClick={() => setDeactivating(member)}>{t.membersDeactivateAction}</Button>
      )}
      {member.lifecycle_state === 'inactive' && (
        <Button variant="secondary" onClick={() => handleReactivate(member)}>{t.membersReactivateAction}</Button>
      )}
    </li>)}</ul>}
    {editing && <div className="ds-dialog-backdrop"><section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="org-member-edit-title">
      <h2 id="org-member-edit-title">{t.membersOrganizationEditTitle}</h2><p>{editing.email}</p>
      <label>{t.membersRoleLabel}<select value={editing.role} onChange={(event) => setEditing({ ...editing, role: event.target.value })}>{ROLES.map((role) => <option key={role}>{role}</option>)}</select></label>
      <div className="ds-dialog-actions"><Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button><Button onClick={async () => { setError(null); try { await updateOrganizationMember(organizationId, editing.user_id, editing.role); setEditing(null); refresh(); } catch { setError(t.membersManageForbidden); } }}>{t.save}</Button></div>
    </section></div>}
    {deactivating && <div className="ds-dialog-backdrop"><section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="org-member-deactivate-title">
      <h2 id="org-member-deactivate-title">{t.membersDeactivateAction}</h2><p>{t.membersDeactivateConfirm} {deactivating.email}</p>
      <div className="ds-dialog-actions"><Button variant="secondary" onClick={() => setDeactivating(null)}>{t.cancel}</Button><Button className="button-danger" onClick={handleDeactivate}>{t.membersDeactivateAction}</Button></div>
    </section></div>}
    {transferring && (
      <OwnershipTransferDialog
        organizationId={organizationId}
        members={members}
        onClose={() => setTransferring(false)}
        onDone={() => { setTransferring(false); refresh(); }}
      />
    )}
  </section>;
}
