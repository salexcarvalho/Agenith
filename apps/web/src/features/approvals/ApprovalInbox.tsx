import { ChatCircleDots } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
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
  const [loading, setLoading] = useState(true);

  const refresh = () => {
    setLoading(true);
    listRequests(projectId)
      .then(setRequests)
      .catch(() => setRequests([]))
      .finally(() => setLoading(false));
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
      {error && (
        <p className="state-error" role="alert">
          {error}
        </p>
      )}
      <DataTable
        caption={t.approvalsInboxTitle}
        loading={loading}
        columns={[
          { key: 'risk_class', header: t.approvalsRiskColumn },
          {
            key: 'status',
            header: t.approvalsStatusColumn,
            render: (request) => (
              <Badge variant={request.status === 'pending' ? 'warning' : 'neutral'}>
                {request.status}
              </Badge>
            ),
          },
          {
            key: 'rationale',
            header: t.approvalsRationaleLabel,
            render: (request) =>
              request.status === 'pending' ? (
                <input
                  type="text"
                  aria-label={`${t.approvalsRationaleLabel} — ${request.risk_class}`}
                  placeholder={t.approvalsRationalePlaceholder}
                  value={rationale[request.id] ?? ''}
                  onChange={(e) => setRationale((prev) => ({ ...prev, [request.id]: e.target.value }))}
                />
              ) : (
                '—'
              ),
          },
        ]}
        rows={requests}
        rowKey={(request) => request.id}
        empty={{ icon: ChatCircleDots, message: t.approvalsNoRequests }}
        rowActions={(request) => (
          <>
            <Link to={`/approvals/${request.id}`}>{t.approvalsViewDetails}</Link>
            {request.status === 'pending' && (
              <>
                <Button variant="primary" onClick={() => decide(request.id, 'approve')}>
                  {t.approvalsApproveLabel}
                </Button>
                <Button variant="secondary" onClick={() => decide(request.id, 'reject')}>
                  {t.approvalsRejectLabel}
                </Button>
              </>
            )}
          </>
        )}
      />
    </section>
  );
}
