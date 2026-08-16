import { UsersThree } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import { Dialog } from '../../ui/Dialog';
import { PageHeader } from '../../ui/PageHeader';
import { listOrganizations, listWorkspaces, type OrganizationDto, type WorkspaceDto } from '../settings/api/settingsClient';
import { OrganizationMembers } from './OrganizationMembers';
import { AccessGovernance } from './AccessGovernance';
import { WorkspaceMembers } from './WorkspaceMembers';
import { fetchProjectMembers, revokeProjectMember, updateProjectMember, type MemberDto } from './api/membersClient';

const PROJECT_ROLES = ['PROJECT_MANAGER', 'EDITOR', 'MEMBER', 'VIEWER'];

/** Fallback path (feature 027, spec US4): reaches Organization/Workspace member management
 * without requiring a currently-selected Project — the persistent project selector
 * (features 023/024) otherwise leaves this page permanently empty for a caller with an
 * Organization but zero Projects anywhere. */
function OrgWorkspaceFallback() {
  const { t } = useLocaleContext();
  const [organizations, setOrganizations] = useState<OrganizationDto[]>([]);
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [organizationId, setOrganizationId] = useState('');
  const [workspaceId, setWorkspaceId] = useState('');

  useEffect(() => {
    listOrganizations().then((items) => {
      setOrganizations(items);
      if (items[0]) setOrganizationId(items[0].id);
    }).catch(() => setOrganizations([]));
  }, []);

  useEffect(() => {
    if (!organizationId) return;
    listWorkspaces(organizationId).then((items) => {
      setWorkspaces(items);
      setWorkspaceId(items[0]?.id ?? '');
    }).catch(() => setWorkspaces([]));
  }, [organizationId]);

  if (organizations.length === 0) {
    return (
      <section className="members-list">
        <PageHeader icon={UsersThree} title={t.membersListTitle} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="members-list">
      <PageHeader icon={UsersThree} title={t.membersListTitle} />
      <p className="field-help">{t.membersOrgWorkspaceFallbackHelp}</p>
      <label>
        {t.settingsOrganizationLabel}
        <select value={organizationId} onChange={(event) => setOrganizationId(event.target.value)}>
          {organizations.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      {workspaces.length > 0 && (
        <label>
          {t.settingsWorkspaceLabel}
          <select value={workspaceId} onChange={(event) => setWorkspaceId(event.target.value)}>
            {workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
      )}
      {organizationId && <OrganizationMembers organizationId={organizationId} />}
      {workspaceId && <WorkspaceMembers workspaceId={workspaceId} />}
    </section>
  );
}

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
    return <OrgWorkspaceFallback />;
  }

  return (
    <section className="members-list">
      <PageHeader icon={UsersThree} title={t.membersListTitle} />
      {error && <p className="state-error" role="alert">{error}</p>}
      {organizationId && <OrganizationMembers organizationId={organizationId} />}
      <WorkspaceMembers workspaceId={current.workspace_id} />
      <h2>{t.membersProjectTitle}</h2>
      {members.length === 0 ? (
        <p className="state-empty">{t.membersListEmpty}</p>
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th>{t.membersEmailColumn}</th>
                <th>{t.membersRoleLabel}</th>
                <th />
                <th />
              </tr>
            </thead>
            <tbody>
              {members.map((member) => (
                <tr key={member.user_id}>
                  <td>{member.email}</td>
                  <td>{member.role}</td>
                  <td>{member.approver && <Badge variant="info">{t.membersApproverBadge}</Badge>}</td>
                  <td>
                    <div className="members-list-actions">
                      <Button variant="secondary" onClick={() => setEditing(member)}>{t.membersEditAction}</Button>
                      <Button variant="tertiary" className="button-danger-subtle" onClick={() => setRemoving(member)}>{t.membersRemoveAction}</Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {organizationId && <AccessGovernance projectId={current.id} organizationId={organizationId} />}
      {editing && (
        <Dialog
          open
          onClose={() => setEditing(null)}
          title={t.membersEditTitle}
          actions={
            <>
              <Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button>
              <Button onClick={save}>{t.save}</Button>
            </>
          }
        >
          <p>{editing.email}</p>
          <label>
            {t.membersRoleLabel}
            <select value={editing.role} onChange={(event) => setEditing({ ...editing, role: event.target.value })}>
              {PROJECT_ROLES.map((role) => <option key={role} value={role}>{role}</option>)}
            </select>
          </label>
          <label className="members-approver-toggle">
            <input type="checkbox" checked={editing.approver} onChange={(event) => setEditing({ ...editing, approver: event.target.checked })} />
            {t.membersApproverLabel}
          </label>
        </Dialog>
      )}
      {removing && (
        <Dialog
          open
          onClose={() => setRemoving(null)}
          title={t.membersRemoveTitle}
          actions={
            <>
              <Button variant="secondary" onClick={() => setRemoving(null)}>{t.cancel}</Button>
              <Button className="button-danger" onClick={revoke}>{t.membersConfirmRemove}</Button>
            </>
          }
        >
          <p>{t.membersRemoveConfirmation} {removing.email}</p>
        </Dialog>
      )}
    </section>
  );
}
