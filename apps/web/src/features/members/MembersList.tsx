import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import { OrganizationMembers } from './OrganizationMembers';
import { AccessGovernance } from './AccessGovernance';
import { WorkspaceMembers } from './WorkspaceMembers';
import { fetchProjectMembers, revokeProjectMember, updateProjectMember, type MemberDto } from './api/membersClient';

const PROJECT_ROLES = ['PROJECT_MANAGER', 'EDITOR', 'MEMBER', 'VIEWER'];

export function MembersList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [members, setMembers] = useState<MemberDto[]>([]);
  const [editing, setEditing] = useState<MemberDto | null>(null);
  const [removing, setRemoving] = useState<MemberDto | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [organizationId, setOrganizationId] = useState<string | null>(null);

  const refresh = () => {
    if (status === 'ready' && current) fetchProjectMembers(current.id).then(setMembers).catch(() => setError(t.membersLoadError));
  };

  useEffect(() => {
    if (status === 'ready' && current) {
      refresh();
      fetch(`/workspaces/${current.workspace_id}`, { credentials: 'include' })
        .then((response) => response.ok ? response.json() : Promise.reject())
        .then((workspace) => setOrganizationId(workspace.organization_id))
        .catch(() => setOrganizationId(null));
    }
  }, [status, current]);

  const save = async () => {
    if (!editing || !current) return;
    setError(null);
    try {
      await updateProjectMember(current.id, editing.user_id, { role: editing.role, approver: editing.approver });
      setEditing(null);
      refresh();
    } catch {
      setError(t.membersManageForbidden);
    }
  };

  const revoke = async () => {
    if (!removing || !current) return;
    setError(null);
    try {
      await revokeProjectMember(current.id, removing.user_id);
      setRemoving(null);
      refresh();
    } catch {
      setError(t.membersManageForbidden);
    }
  };

  if (status !== 'ready' || !current) {
    return (
      <section className="members-list">
        <h1>{t.membersListTitle}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="members-list">
      <h1>{t.membersListTitle}</h1>
      {error && <p className="state-error" role="alert">{error}</p>}
      {organizationId && <OrganizationMembers organizationId={organizationId} />}
      <WorkspaceMembers workspaceId={current.workspace_id} />
      <h2>{t.membersProjectTitle}</h2>
      {members.length === 0 ? (
        <p className="state-empty">{t.membersListEmpty}</p>
      ) : (
        <ul>
          {members.map((member) => (
            <li key={member.user_id}>
              <span className="members-list-email">{member.email}</span>
              <span className="members-list-role">{member.role}</span>
              {member.approver && (
                <span className="shell-nav-badge">{t.membersApproverBadge}</span>
              )}
              <span className="members-list-actions">
                <Button variant="secondary" onClick={() => setEditing(member)}>{t.membersEditAction}</Button>
                <Button variant="tertiary" className="button-danger-subtle" onClick={() => setRemoving(member)}>{t.membersRemoveAction}</Button>
              </span>
            </li>
          ))}
        </ul>
      )}
      {organizationId && <AccessGovernance projectId={current.id} organizationId={organizationId} />}
      {editing && <div className="ds-dialog-backdrop"><section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="member-edit-title">
        <h2 id="member-edit-title">{t.membersEditTitle}</h2><p>{editing.email}</p>
        <label>{t.membersRoleLabel}<select value={editing.role} onChange={(event) => setEditing({ ...editing, role: event.target.value })}>
          {PROJECT_ROLES.map((role) => <option key={role} value={role}>{role}</option>)}
        </select></label>
        <label className="members-approver-toggle"><input type="checkbox" checked={editing.approver} onChange={(event) => setEditing({ ...editing, approver: event.target.checked })} />{t.membersApproverLabel}</label>
        <div className="ds-dialog-actions"><Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button><Button onClick={save}>{t.save}</Button></div>
      </section></div>}
      {removing && <div className="ds-dialog-backdrop"><section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="member-remove-title">
        <h2 id="member-remove-title">{t.membersRemoveTitle}</h2><p>{t.membersRemoveConfirmation} {removing.email}</p>
        <div className="ds-dialog-actions"><Button variant="secondary" onClick={() => setRemoving(null)}>{t.cancel}</Button><Button className="button-danger" onClick={revoke}>{t.membersConfirmRemove}</Button></div>
      </section></div>}
    </section>
  );
}
