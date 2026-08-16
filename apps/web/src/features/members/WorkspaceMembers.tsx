import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { fetchWorkspaceMembers, updateWorkspaceMember, type WorkspaceMemberDto } from './api/membersClient';

const ROLES = ['OWNER', 'ADMIN', 'MEMBER', 'VIEWER'];

export function WorkspaceMembers({ workspaceId }: { workspaceId: string }) {
  const { t } = useLocaleContext();
  const [members, setMembers] = useState<WorkspaceMemberDto[]>([]);
  const [editing, setEditing] = useState<WorkspaceMemberDto | null>(null);
  const [error, setError] = useState(false);
  const refresh = () => fetchWorkspaceMembers(workspaceId).then(setMembers).catch(() => setError(true));
  useEffect(() => { setError(false); void refresh(); }, [workspaceId]);

  return <section className="workspace-members"><h2>{t.membersWorkspaceTitle}</h2>
    {error ? <p className="state-forbidden">{t.membersWorkspaceForbidden}</p> : members.length === 0 ? <p className="state-empty">{t.membersWorkspaceEmpty}</p> : <ul>{members.map((member) => <li key={member.user_id}>
      <span className="members-list-email">{member.email}</span><span>{member.role}</span>
      <Button variant="secondary" onClick={() => setEditing(member)}>{t.membersEditAction}</Button>
    </li>)}</ul>}
    {editing && <div className="ds-dialog-backdrop"><section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="workspace-member-edit-title">
      <h2 id="workspace-member-edit-title">{t.membersWorkspaceEditTitle}</h2><p>{editing.email}</p>
      <label>{t.membersRoleLabel}<select value={editing.role} onChange={(event) => setEditing({ ...editing, role: event.target.value })}>{ROLES.map((role) => <option key={role}>{role}</option>)}</select></label>
      <div className="ds-dialog-actions"><Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button><Button onClick={async () => { try { await updateWorkspaceMember(workspaceId, editing.user_id, editing.role); setEditing(null); refresh(); } catch { setError(true); setEditing(null); } }}>{t.save}</Button></div>
    </section></div>}
  </section>;
}
