import { PencilSimple } from '@phosphor-icons/react';
import { useCallback, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { Dialog } from '../../ui/Dialog';
import { DataTable } from '../../ui/DataTable';
import { IconButton } from '../../ui/IconButton';
import { fetchWorkspaceMembers, updateWorkspaceMember, type WorkspaceMemberDto } from './api/membersClient';

const ROLES = ['OWNER', 'ADMIN', 'MEMBER', 'VIEWER'];

export function WorkspaceMembers({ workspaceId }: { workspaceId: string }) {
  const { t } = useLocaleContext();
  const [members, setMembers] = useState<WorkspaceMemberDto[]>([]);
  const [editing, setEditing] = useState<WorkspaceMemberDto | null>(null);
  const [error, setError] = useState(false);
  const refresh = useCallback(() => fetchWorkspaceMembers(workspaceId).then(setMembers).catch(() => setError(true)), [workspaceId]);
  useEffect(() => { setError(false); void refresh(); }, [refresh]);

  return (
    <section className="workspace-members">
      <h2>{t.membersWorkspaceTitle}</h2>
      {error ? (
        <p className="state-forbidden">{t.membersWorkspaceForbidden}</p>
      ) : (
        <DataTable
          caption={t.membersWorkspaceTitle}
          columns={[
            { key: 'email', header: t.membersEmailColumn },
            { key: 'role', header: t.membersRoleLabel },
          ]}
          rows={members}
          rowKey={(member) => member.user_id}
          empty={{ message: t.membersWorkspaceEmpty }}
          rowActions={(member) => (
            <IconButton icon={PencilSimple} label={t.membersEditAction} onClick={() => setEditing(member)} />
          )}
        />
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
