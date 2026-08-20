import { FileText } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import {
  SPECIFICATION_SECTION_KEYS,
  SpecificationDto,
  SpecificationRequestError,
  SpecificationSectionKey,
  approveSpecification,
  discardSpecification,
  draftSpecification,
  editSpecificationSection,
  isBlockedApproval,
  listSpecifications,
} from './api/specificationClient';

interface SpecificationPanelProps {
  projectId: string;
  ideaId: string;
  ideaState: string;
  /** Fired after approval succeeds — the parent reloads the idea (now PLANNED). */
  onIdeaChanged: () => void;
}

/** The Idea's Specification: AI-drafted, human-edited, approval-gated (feature 030).
 *
 *  Only `draft` versions are editable; the current version is immutable by design —
 *  a new draft is the only path to change an approved bridge document. */
export function SpecificationPanel({ projectId, ideaId, ideaState, onIdeaChanged }: SpecificationPanelProps) {
  const { t } = useLocaleContext();
  const [versions, setVersions] = useState<SpecificationDto[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editingSection, setEditingSection] = useState<SpecificationSectionKey | null>(null);
  const [sectionDraft, setSectionDraft] = useState('');
  const [pendingApproval, setPendingApproval] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    const raw = await listSpecifications(projectId, ideaId).catch(() => []);
    // An unexpected payload shape must degrade to "no versions", never crash the idea page.
    const list = Array.isArray(raw) ? raw : [];
    setVersions(list);
    if (list.length > 0 && !list.some((v) => v.id === selectedId)) {
      setSelectedId(list[0].id);
    }
  }

  useEffect(() => {
    void reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId, ideaId]);

  const selected = versions.find((v) => v.id === selectedId) ?? null;
  const isDraft = selected?.status === 'draft';

  function sectionLabel(key: SpecificationSectionKey): string {
    const map: Record<SpecificationSectionKey, string> = {
      objective: t.specSectionObjective,
      scope: t.specSectionScope,
      functional_requirements: t.specSectionFunctionalRequirements,
      non_functional_requirements: t.specSectionNonFunctionalRequirements,
      acceptance_criteria: t.specSectionAcceptanceCriteria,
      architecture_notes: t.specSectionArchitectureNotes,
      dependencies: t.specSectionDependencies,
      risks: t.specSectionRisks,
      implementation_outline: t.specSectionImplementationOutline,
    };
    return map[key];
  }

  function errorMessage(code: string): string {
    switch (code) {
      case 'idea_not_approved':
        return t.specErrorIdeaNotApproved;
      case 'draft_generation_running':
        return t.specErrorDraftRunning;
      case 'no_model_configured':
        return t.specErrorNoModel;
      case 'invalid_model_output':
      case 'provider_call_failed':
        return t.specErrorProvider;
      case 'specification_immutable':
        return t.specErrorImmutable;
      case 'specification_not_draft':
        return t.specErrorNotDraft;
      default:
        return t.specErrorGeneric;
    }
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (cause) {
      setError(
        cause instanceof SpecificationRequestError ? errorMessage(cause.code) : t.specErrorGeneric,
      );
    } finally {
      setBusy(false);
    }
  }

  const statusBadge = (spec: SpecificationDto) => {
    switch (spec.status) {
      case 'current':
        return <Badge variant="success">{t.specStatusCurrent}</Badge>;
      case 'draft':
        return <Badge variant="info">{t.specStatusDraft}</Badge>;
      case 'superseded':
        return <Badge variant="neutral">{t.specStatusSuperseded}</Badge>;
      case 'failed':
        return <Badge variant="error">{t.specStatusFailed}</Badge>;
      case 'discarded':
        return <Badge variant="neutral">{t.specStatusDiscarded}</Badge>;
      default:
        return <Badge variant="neutral">{spec.status}</Badge>;
    }
  };

  return (
    <section className="specification-panel" aria-label={t.specPanelLabel}>
      <header className="specification-panel-header">
        <h2>
          <FileText size={18} weight="regular" aria-hidden="true" /> {t.specPanelTitle}
        </h2>
        <Button
          variant="tertiary"
          onClick={() => void run(async () => {
            await draftSpecification(projectId, ideaId);
            await reload();
          })}
          loading={busy}
          disabled={ideaState !== 'APPROVED'}
        >
          {t.specDraftButton}
        </Button>
      </header>
      {ideaState !== 'APPROVED' && versions.length === 0 && (
        <p className="specification-hint">{t.specNeedsApprovedIdea}</p>
      )}
      {error && <p role="alert">{error}</p>}
      {pendingApproval && (
        <p role="status" className="specification-approval-pending">{t.specApprovalPending}</p>
      )}

      {versions.length > 1 && (
        <nav className="specification-versions" aria-label={t.specVersionsLabel}>
          {versions.map((v) => (
            <button
              key={v.id}
              type="button"
              aria-current={v.id === selectedId ? 'true' : undefined}
              onClick={() => setSelectedId(v.id)}
            >
              v{v.version} {v.status === 'current' ? `· ${t.specStatusCurrent}` : ''}
            </button>
          ))}
        </nav>
      )}

      {selected && selected.status !== 'failed' && (
        <article className="specification-document">
          <header>
            <strong>v{selected.version}</strong> {statusBadge(selected)}
          </header>
          {SPECIFICATION_SECTION_KEYS.map((key) => (
            <div className="specification-section" key={key}>
              <h3>
                {sectionLabel(key)}
                {isDraft && editingSection !== key && (
                  <Button
                    variant="tertiary"
                    onClick={() => {
                      setEditingSection(key);
                      setSectionDraft(selected.sections[key] ?? '');
                    }}
                  >
                    {t.specEditSection}
                  </Button>
                )}
              </h3>
              {editingSection === key ? (
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    void run(async () => {
                      await editSpecificationSection(projectId, ideaId, selected.id, key, sectionDraft);
                      setEditingSection(null);
                      await reload();
                    });
                  }}
                >
                  <label className="visually-hidden" htmlFor={`spec-section-${key}`}>
                    {sectionLabel(key)}
                  </label>
                  <textarea
                    id={`spec-section-${key}`}
                    value={sectionDraft}
                    onChange={(event) => setSectionDraft(event.target.value)}
                    rows={6}
                  />
                  <div className="specification-section-actions">
                    <Button type="submit" disabled={busy}>{t.specSaveSection}</Button>
                    <Button type="button" variant="secondary" onClick={() => setEditingSection(null)}>
                      {t.specCancelEdit}
                    </Button>
                  </div>
                </form>
              ) : (
                <pre className="specification-section-content">{selected.sections[key] ?? ''}</pre>
              )}
            </div>
          ))}
          {isDraft && (
            <footer className="specification-actions">
              <Button
                onClick={() => void run(async () => {
                  const result = await approveSpecification(projectId, ideaId, selected.id);
                  if (isBlockedApproval(result)) {
                    setPendingApproval(true);
                    return;
                  }
                  setPendingApproval(false);
                  await reload();
                  onIdeaChanged();
                })}
                loading={busy}
              >
                {t.specApprove}
              </Button>
              <Button
                variant="danger"
                onClick={() => void run(async () => {
                  await discardSpecification(projectId, ideaId, selected.id);
                  await reload();
                })}
                disabled={busy}
              >
                {t.specDiscard}
              </Button>
            </footer>
          )}
        </article>
      )}
    </section>
  );
}
