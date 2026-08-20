import { Robot, X } from '@phosphor-icons/react';
import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import {
  AnalysisDto,
  AnalysisRequestError,
  applyAnalysis,
  dismissAnalysis,
  isBlockedApply,
  renameAnalysisGroup,
} from './api/analysisClient';
import type { CardDto } from './api/brainstormClient';

interface AnalysisOverlayProps {
  projectId: string;
  analysis: AnalysisDto;
  cards: CardDto[];
  /** Called after any state change that can move cards/lanes (apply) or close the proposal. */
  onChanged: () => void;
  onClose: () => void;
}

/** The reviewable proposal produced by a board analysis (feature 029, US1/US2).
 *
 *  Renders as an AI *proposal* per the design system's signature pattern: provenance
 *  visible (run id), explicit accept/reject paths, and never applied by itself — every
 *  materialization below goes through the apply endpoint as the reviewing user's action. */
export function AnalysisOverlay({ projectId, analysis, cards, onChanged, onClose }: AnalysisOverlayProps) {
  const { t } = useLocaleContext();
  const [decisions, setDecisions] = useState<Record<string, 'accepted' | 'rejected'>>({});
  const [editingGroupId, setEditingGroupId] = useState<string | null>(null);
  const [groupNameDraft, setGroupNameDraft] = useState('');
  const [pendingApprovalId, setPendingApprovalId] = useState<string | null>(
    analysis.approval_request_id,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cardTitles = new Map(cards.map((card) => [card.id, card.idea_title]));
  const isProposed = analysis.status === 'proposed';
  const pendingEntries = analysis.groups.flatMap((group) =>
    group.entries.filter((entry) => entry.resolution === 'pending'),
  );

  function errorMessage(code: string): string {
    switch (code) {
      case 'analysis_not_applicable':
        return t.analysisErrorNotApplicable;
      default:
        return t.analysisErrorGeneric;
    }
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (cause) {
      setError(cause instanceof AnalysisRequestError ? errorMessage(cause.code) : t.analysisErrorGeneric);
    } finally {
      setBusy(false);
    }
  }

  async function handleApply(all: boolean) {
    await run(async () => {
      const entries = all
        ? null
        : pendingEntries.map((entry) => ({
            entry_id: entry.id,
            resolution: decisions[entry.id] ?? ('rejected' as const),
          }));
      const result = await applyAnalysis(projectId, analysis.id, entries);
      if (isBlockedApply(result)) {
        // 013 blocked the apply: nothing was written; surface the standard pending state.
        setPendingApprovalId(result.approval_request_id);
        return;
      }
      onChanged();
    });
  }

  async function handleDismiss() {
    await run(async () => {
      await dismissAnalysis(projectId, analysis.id);
      onChanged();
    });
  }

  async function handleRenameSubmit(groupId: string) {
    const name = groupNameDraft.trim();
    if (!name) return;
    await run(async () => {
      await renameAnalysisGroup(projectId, analysis.id, groupId, name);
      setEditingGroupId(null);
      onChanged();
    });
  }

  return (
    <section className="analysis-overlay" aria-label={t.analysisOverlayLabel}>
      <header className="analysis-overlay-header">
        <h2>
          <Robot size={18} weight="regular" aria-hidden="true" /> {t.analysisOverlayTitle}
        </h2>
        <Badge variant="info">{t.analysisProposalBadge}</Badge>
        {analysis.status !== 'proposed' && (
          <Badge variant={analysis.status === 'applied' ? 'success' : 'neutral'}>
            {analysis.status === 'applied'
              ? t.analysisStatusApplied
              : analysis.status === 'dismissed'
                ? t.analysisStatusDismissed
                : analysis.status === 'superseded'
                  ? t.analysisStatusSuperseded
                  : analysis.status}
          </Badge>
        )}
        <button type="button" className="analysis-overlay-close" onClick={onClose} aria-label={t.analysisCloseLabel}>
          <X size={16} aria-hidden="true" />
        </button>
      </header>

      {pendingApprovalId && isProposed && (
        <p role="status" className="analysis-approval-pending">
          {t.analysisApprovalPending}
        </p>
      )}
      {error && <p role="alert">{error}</p>}

      <div className="analysis-groups">
        {analysis.groups.map((group) => (
          <div className="analysis-group" key={group.id}>
            {editingGroupId === group.id ? (
              <form
                className="analysis-group-rename"
                onSubmit={(event) => {
                  event.preventDefault();
                  void handleRenameSubmit(group.id);
                }}
              >
                <label className="visually-hidden" htmlFor={`analysis-group-name-${group.id}`}>
                  {t.analysisRenameGroupLabel}
                </label>
                <input
                  id={`analysis-group-name-${group.id}`}
                  value={groupNameDraft}
                  onChange={(event) => setGroupNameDraft(event.target.value)}
                  maxLength={200}
                  // eslint-disable-next-line jsx-a11y/no-autofocus
                  autoFocus
                />
                <Button type="submit" disabled={busy}>{t.analysisRenameGroupSave}</Button>
                <Button type="button" variant="secondary" onClick={() => setEditingGroupId(null)}>
                  {t.analysisRenameGroupCancel}
                </Button>
              </form>
            ) : (
              <h3>
                {group.name}
                {isProposed && (
                  <Button
                    variant="tertiary"
                    onClick={() => {
                      setEditingGroupId(group.id);
                      setGroupNameDraft(group.name);
                    }}
                  >
                    {t.analysisRenameGroupButton}
                  </Button>
                )}
              </h3>
            )}
            <ul>
              {group.entries.map((entry) => (
                <li className="analysis-entry" key={entry.id} data-resolution={entry.resolution}>
                  <strong>{cardTitles.get(entry.card_id) ?? t.analysisCardGone}</strong>
                  <p>{entry.justification}</p>
                  {entry.resolution !== 'pending' ? (
                    <Badge variant={entry.resolution === 'accepted' ? 'success' : 'neutral'}>
                      {entry.resolution === 'accepted'
                        ? t.analysisEntryAccepted
                        : entry.resolution === 'skipped'
                          ? t.analysisEntrySkipped
                          : t.analysisEntryRejected}
                    </Badge>
                  ) : (
                    isProposed && (
                      <div className="analysis-entry-decision" role="group" aria-label={t.analysisEntryDecisionLabel}>
                        <label>
                          <input
                            type="radio"
                            name={`analysis-entry-${entry.id}`}
                            checked={decisions[entry.id] === 'accepted'}
                            onChange={() => setDecisions((d) => ({ ...d, [entry.id]: 'accepted' }))}
                          />
                          {t.analysisEntryAccept}
                        </label>
                        <label>
                          <input
                            type="radio"
                            name={`analysis-entry-${entry.id}`}
                            checked={decisions[entry.id] === 'rejected'}
                            onChange={() => setDecisions((d) => ({ ...d, [entry.id]: 'rejected' }))}
                          />
                          {t.analysisEntryReject}
                        </label>
                      </div>
                    )
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {isProposed && (
        <footer className="analysis-overlay-actions">
          <Button onClick={() => void handleApply(true)} loading={busy}>
            {t.analysisAcceptAll}
          </Button>
          <Button variant="secondary" onClick={() => void handleApply(false)} disabled={busy}>
            {t.analysisApplySelected}
          </Button>
          <Button variant="danger" onClick={() => void handleDismiss()} disabled={busy}>
            {t.analysisDismiss}
          </Button>
        </footer>
      )}
    </section>
  );
}
