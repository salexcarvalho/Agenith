import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { fetchProfile } from '../settings/api/settingsClient';
import { Button } from '../../ui/Button';
import { cancelRequest, getRequest, type RequestDetailDto } from './api/approvalsClient';

export function ApprovalDetail() {
  const { t } = useLocaleContext();
  const { requestId } = useParams();
  const { status, current } = useTenancyContext();
  const [request, setRequest] = useState<RequestDetailDto | null>(null);
  const [error, setError] = useState(false);
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [cancelError, setCancelError] = useState<string | null>(null);

  function reload() {
    if (status !== 'ready' || !current || !requestId) return;
    setError(false);
    getRequest(current.id, requestId).then(setRequest).catch(() => setError(true));
  }

  useEffect(() => {
    fetchProfile().then((p) => setCurrentUserId(p.id)).catch(() => setCurrentUserId(null));
  }, []);

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current, requestId, status]);

  async function handleCancel() {
    if (!current || !requestId) return;
    setCancelError(null);
    try {
      await cancelRequest(current.id, requestId);
      reload();
    } catch {
      setCancelError(t.errorGeneric);
    }
  }

  return (
    <section className="approval-detail">
      <Link to="/approvals">{t.approvalsBackToInbox}</Link>
      <h1>{t.approvalsDetailTitle}</h1>
      {error && <p className="state-error" role="alert">{t.approvalsLoadError}</p>}
      {!error && !request && <p className="state-loading" role="status">{t.shellLoadingContext}</p>}
      {request && (
        <div className="workspace-module-grid">
          <section>
            <h2>{t.approvalsRequestContext}</h2>
            <dl className="detail-list">
              <dt>{t.approvalsRiskClassLabel}</dt><dd>{request.risk_class}</dd>
              <dt>{t.approvalsStatusLabel}</dt><dd>{request.status}</dd>
              <dt>{t.approvalsInitiatorLabel}</dt><dd>{request.initiating_actor_id}</dd>
              <dt>{t.approvalsCreatedLabel}</dt><dd>{new Date(request.created_at).toLocaleString()}</dd>
            </dl>
            <pre className="approval-context">{JSON.stringify(request.action_context, null, 2)}</pre>
            {cancelError && <p role="alert">{cancelError}</p>}
            {request.status === 'pending' && request.initiating_actor_id === currentUserId && (
              <Button variant="secondary" className="button-danger" onClick={handleCancel}>
                {t.approvalsCancelAction}
              </Button>
            )}
          </section>
          <section>
            <h2>{t.approvalsDecisionHistory}</h2>
            {request.decisions.length === 0 && <p className="state-empty">{t.approvalsNoDecisions}</p>}
            <ul>
              {request.decisions.map((decision, index) => (
                <li key={`${decision.approver_id}-${decision.created_at}-${index}`}>
                  <strong>{decision.decision}</strong>
                  <span>{decision.rationale}</span>
                  <small>{new Date(decision.created_at).toLocaleString()}</small>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </section>
  );
}
