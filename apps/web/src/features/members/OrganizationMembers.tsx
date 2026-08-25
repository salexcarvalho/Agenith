import {
  PencilSimple,
  UserMinus,
  UserPlus,
  UsersThree,
} from '@phosphor-icons/react';
import { useCallback, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { Dialog } from '../../ui/Dialog';
import { DataTable } from '../../ui/DataTable';
import { IconButton } from '../../ui/IconButton';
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
  const refresh = useCallback(() => fetchOrganizationMembers(organizationId).then(setMembers).catch(() => setForbidden(true)), [organizationId]);
  useEffect(() => { void refresh(); }, [refresh]);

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

  if (forbidden) {
    return (
      <section>
        <h2>{t.membersOrganizationTitle}</h2>
        <p className="state-forbidden">{t.membersOrganizationForbidden}</p>
      </section>
    );
  }

  return (
    <section className="organization-members">
      <h2>{t.membersOrganizationTitle}</h2>
      {error && <p className="state-error" role="alert">{error}</p>}
      <DataTable
        caption={t.membersOrganizationTitle}
        columns={[
          { key: 'email', header: t.membersEmailColumn },
          { key: 'role', header: t.membersRoleLabel },
          {
            key: 'lifecycle_state',
            header: t.membersLifecycleStateLabel,
            render: (member) => t[LIFECYCLE_LABEL_KEY[member.lifecycle_state]],
          },
        ]}
        rows={members}
        rowKey={(member) => member.user_id}
        empty={{ icon: UsersThree, message: t.membersListEmpty }}
        rowActions={(member) => (
          <>
            <IconButton icon={PencilSimple} label={t.membersEditAction} onClick={() => setEditing(member)} />
            {member.role === 'OWNER' && (
              <IconButton
                icon={UsersThree}
                label={t.membersTransferOwnershipAction}
                onClick={() => setTransferring(true)}
              />
            )}
            {member.lifecycle_state === 'active' && (
              <IconButton
                icon={UserMinus}
                label={t.membersDeactivateAction}
                onClick={() => setDeactivating(member)}
              />
            )}
            {member.lifecycle_state === 'inactive' && (
              <IconButton
                icon={UserPlus}
                label={t.membersReactivateAction}
                onClick={() => handleReactivate(member)}
              />
            )}
          </>
        )}
      />
      {editing && (
        <Dialog
          open
          onClose={() => setEditing(null)}
          title={t.membersOrganizationEditTitle}
          actions={
            <>
              <Button variant="secondary" onClick={() => setEditing(null)}>{t.cancel}</Button>
              <Button
                onClick={async () => {
                  setError(null);
                  try {
                    await updateOrganizationMember(organizationId, editing.user_id, editing.role);
                    setEditing(null);
                    refresh();
                  } catch {
                    setError(t.membersManageForbidden);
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
      {deactivating && (
        <Dialog
          open
          onClose={() => setDeactivating(null)}
          title={t.membersDeactivateAction}
          actions={
            <>
              <Button variant="secondary" onClick={() => setDeactivating(null)}>{t.cancel}</Button>
              <Button className="button-danger" onClick={handleDeactivate}>{t.membersDeactivateAction}</Button>
            </>
          }
        >
          <p>{t.membersDeactivateConfirm} {deactivating.email}</p>
        </Dialog>
      )}
      {transferring && (
        <OwnershipTransferDialog
          organizationId={organizationId}
          members={members}
          onClose={() => setTransferring(false)}
          onDone={() => { setTransferring(false); refresh(); }}
        />
      )}
    </section>
  );
}
