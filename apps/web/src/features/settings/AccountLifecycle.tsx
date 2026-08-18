import { useState, type FormEvent } from 'react';
import { AuthApiError, deactivateAccount, deleteAccount } from '../../auth/api/authClient';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';

const DELETE_CONFIRMATION = 'DELETE';

export function AccountLifecycle() {
  const { t } = useLocaleContext();
  const [confirmingDeactivate, setConfirmingDeactivate] = useState(false);
  const [deactivateError, setDeactivateError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleteConfirmation, setDeleteConfirmation] = useState('');

  async function handleDeactivate() {
    setDeactivateError(null);
    try {
      await deactivateAccount();
      window.location.href = '/';
    } catch (error) {
      if (error instanceof AuthApiError && error.code === 'last_active_owner') {
        setDeactivateError(t.lifecycleDeactivateBlocked);
      } else {
        setDeactivateError(t.errorGeneric);
      }
    } finally {
      setConfirmingDeactivate(false);
    }
  }

  async function handleDelete(e: FormEvent) {
    e.preventDefault();
    setDeleteError(null);
    try {
      await deleteAccount(deleteConfirmation);
      window.location.href = '/';
    } catch (error) {
      if (error instanceof AuthApiError && error.code === 'confirmation_mismatch') {
        setDeleteError(t.lifecycleDeleteConfirmMismatch);
      } else if (error instanceof AuthApiError && error.code === 'last_active_owner') {
        setDeleteError(t.lifecycleDeleteBlocked);
      } else {
        setDeleteError(t.errorGeneric);
      }
    }
  }

  return (
    <section className="account-lifecycle">
      <h2>{t.lifecycleDeactivateTitle}</h2>
      <p>{t.lifecycleDeactivateHelp}</p>
      {deactivateError && <p role="alert">{deactivateError}</p>}
      <Button variant="danger" onClick={() => setConfirmingDeactivate(true)}>
        {t.lifecycleDeactivateAction}
      </Button>
      {confirmingDeactivate && (
        <div className="ds-dialog-backdrop">
          <section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="deactivate-confirm-title">
            <h2 id="deactivate-confirm-title">{t.lifecycleDeactivateTitle}</h2>
            <p>{t.lifecycleDeactivateConfirm}</p>
            <div className="ds-dialog-actions">
              <Button variant="secondary" onClick={() => setConfirmingDeactivate(false)}>
                {t.cancel}
              </Button>
              <Button className="button-danger" onClick={handleDeactivate}>
                {t.lifecycleDeactivateAction}
              </Button>
            </div>
          </section>
        </div>
      )}

      <h2>{t.lifecycleDeleteTitle}</h2>
      <p>{t.lifecycleDeleteHelp}</p>
      {deleteError && <p role="alert">{deleteError}</p>}
      <form onSubmit={handleDelete}>
        <label>
          {t.lifecycleDeleteConfirmLabel}
          <input
            value={deleteConfirmation}
            onChange={(e) => setDeleteConfirmation(e.target.value)}
            required
          />
        </label>
        <Button type="submit" variant="danger" disabled={deleteConfirmation !== DELETE_CONFIRMATION}>
          {t.lifecycleDeleteAction}
        </Button>
      </form>
    </section>
  );
}
