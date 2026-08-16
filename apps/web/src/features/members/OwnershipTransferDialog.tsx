import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { Dialog } from '../../ui/Dialog';
import { MembersApiError, transferOwnership, type OrganizationMemberDto } from './api/membersClient';

interface OwnershipTransferDialogProps {
  organizationId: string;
  members: OrganizationMemberDto[];
  onClose: () => void;
  onDone: () => void;
}

export function OwnershipTransferDialog({
  organizationId,
  members,
  onClose,
  onDone,
}: OwnershipTransferDialogProps) {
  const { t } = useLocaleContext();
  const candidates = members.filter((m) => m.lifecycle_state === 'active');
  const [toUserId, setToUserId] = useState(candidates[0]?.user_id ?? '');
  const [error, setError] = useState<string | null>(null);

  async function handleConfirm() {
    setError(null);
    try {
      await transferOwnership(organizationId, toUserId);
      onDone();
    } catch (e) {
      if (e instanceof MembersApiError && e.status === 422) {
        setError(t.membersTransferOwnershipSelfError);
      } else if (e instanceof MembersApiError && e.status === 404) {
        setError(t.membersTransferOwnershipNotMemberError);
      } else {
        setError(t.errorGeneric);
      }
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={t.membersTransferOwnershipTitle}
      actions={
        <>
          <Button variant="secondary" onClick={onClose}>
            {t.cancel}
          </Button>
          <Button onClick={handleConfirm}>{t.membersTransferOwnershipConfirm}</Button>
        </>
      }
    >
      <p>{t.membersTransferOwnershipHelp}</p>
      {error && <p role="alert">{error}</p>}
      <label>
        {t.membersTransferOwnershipTargetLabel}
        <select value={toUserId} onChange={(e) => setToUserId(e.target.value)}>
          {candidates.map((member) => (
            <option key={member.user_id} value={member.user_id}>
              {member.email}
            </option>
          ))}
        </select>
      </label>
    </Dialog>
  );
}
