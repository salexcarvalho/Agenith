import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { decideRequest, listRequests, RequestSummaryDto } from './api/approvalsClient';

interface ApprovalInboxProps {
  projectId: string;
}

/** Lists pending/decided approval requests for a Project and lets an eligible approver decide
 * (FR-007/FR-008/FR-010/FR-011). Decision denial (self-approval, not eligible, already terminal)
 * surfaces the server's error message; this component does not pre-guess eligibility client-side.
 */
export function ApprovalInbox({ projectId }: ApprovalInboxProps) {
  const { t } = useLocaleContext();
  const [requests, setRequests] = useState<RequestSummaryDto[]>([]);
  const [rationale, setRationale] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    listRequests(projectId).then(setRequests).catch(() => setRequests([]));
  };

  useEffect(refresh, [projectId]);

  const decide = async (requestId: string, decision: 'approve' | 'reject') => {
    setError(null);
    try {
      await decideRequest(projectId, requestId, decision, rationale[requestId] ?? '');
      refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <section className="approvals-inbox">
      <h2>{t.approvalsInboxTitle}</h2>
      {error && <p role="alert">{error}</p>}
      {requests.length === 0 && <p className="state-empty">{t.approvalsNoRequests}</p>}
      <ul>
        {requests.map((request) => (
          <li key={request.id}>
            <span>{request.risk_class}</span>
            <span>
              {t.approvalsStatusLabel}: {request.status}
            </span>
            <Link to={`/approvals/${request.id}`}>{t.approvalsViewDetails}</Link>
            {request.status === 'pending' && (
              <>
                <label>
                  {t.approvalsRationaleLabel}
                  <input
                    type="text"
                    placeholder={t.approvalsRationalePlaceholder}
                    value={rationale[request.id] ?? ''}
                    onChange={(e) => setRationale((prev) => ({ ...prev, [request.id]: e.target.value }))}
                  />
                </label>
                <Button variant="primary" onClick={() => decide(request.id, 'approve')}>
                  {t.approvalsApproveLabel}
                </Button>
                <Button variant="secondary" onClick={() => decide(request.id, 'reject')}>
                  {t.approvalsRejectLabel}
                </Button>
              </>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
