import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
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
    <div className="ds-dialog-backdrop">
      <section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="ownership-transfer-title">
        <h2 id="ownership-transfer-title">{t.membersTransferOwnershipTitle}</h2>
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
        <div className="ds-dialog-actions">
          <Button variant="secondary" onClick={onClose}>
            {t.cancel}
          </Button>
          <Button onClick={handleConfirm}>{t.membersTransferOwnershipConfirm}</Button>
        </div>
      </section>
    </div>
  );
}
