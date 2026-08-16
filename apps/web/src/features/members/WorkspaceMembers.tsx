import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { Dialog } from '../../ui/Dialog';
import { fetchWorkspaceMembers, updateWorkspaceMember, type WorkspaceMemberDto } from './api/membersClient';

const ROLES = ['OWNER', 'ADMIN', 'MEMBER', 'VIEWER'];

export function WorkspaceMembers({ workspaceId }: { workspaceId: string }) {
  const { t } = useLocaleContext();
  const [members, setMembers] = useState<WorkspaceMemberDto[]>([]);
  const [editing, setEditing] = useState<WorkspaceMemberDto | null>(null);
  const [error, setError] = useState(false);
  const refresh = () => fetchWorkspaceMembers(workspaceId).then(setMembers).catch(() => setError(true));
  useEffect(() => { setError(false); void refresh(); }, [workspaceId]);

  return (
    <section className="workspace-members">
      <h2>{t.membersWorkspaceTitle}</h2>
      {error ? (
        <p className="state-forbidden">{t.membersWorkspaceForbidden}</p>
      ) : members.length === 0 ? (
        <p className="state-empty">{t.membersWorkspaceEmpty}</p>
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th>{t.membersEmailColumn}</th>
                <th>{t.membersRoleLabel}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {members.map((member) => (
                <tr key={member.user_id}>
                  <td>{member.email}</td>
                  <td>{member.role}</td>
                  <td>
                    <Button variant="secondary" onClick={() => setEditing(member)}>{t.membersEditAction}</Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editing && (
        <Dialog
          open
          onClose={() => setEditing(null)}
          title={t.membersWorkspaceEditTitle}
          actions={
            <>
              <Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button>
              <Button
                onClick={async () => {
                  try {
                    await updateWorkspaceMember(workspaceId, editing.user_id, editing.role);
                    setEditing(null);
                    refresh();
                  } catch {
                    setError(true);
                    setEditing(null);
                  }
                }}
              >
                {t.save}
              </Button>
            </>
          }
        >
          <p>{editing.email}</p>
          <label>
            {t.membersRoleLabel}
            <select value={editing.role} onChange={(event) => setEditing({ ...editing, role: event.target.value })}>
              {ROLES.map((role) => <option key={role}>{role}</option>)}
            </select>
          </label>
        </Dialog>
      )}
    </section>
  );
}
