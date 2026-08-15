import { useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { Button } from '../../../ui/Button';
import { createIssue, requestDraft, submitManualDraft } from './api/githubClient';

interface IssueDraftReviewProps {
  taskId: string;
  onSubmitted: () => void;
}

/** Drafts (optionally AI-assisted) and submits a GitHub issue for a Task (feature 016,
 * FR-005/FR-006/FR-007) — the drafted title/body is always freely editable before submission,
 * never auto-submitted. */
export function IssueDraftReview({ taskId, onSubmitted }: IssueDraftReviewProps) {
  const { t } = useLocaleContext();
  const [instruction, setInstruction] = useState('');
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [unavailable, setUnavailable] = useState(false);
  const [submitStatus, setSubmitStatus] = useState<string | null>(null);

  const handleRequestAssistance = async () => {
    setUnavailable(false);
    const draft = await requestDraft(taskId, instruction);
    if (draft.status === 'unavailable') {
      setUnavailable(true);
      return;
    }
    setTitle(draft.title ?? '');
    setBody(draft.body ?? '');
  };

  const handleUseManual = async () => {
    const draft = await submitManualDraft(taskId, title, body);
    setTitle(draft.title ?? title);
    setBody(draft.body ?? body);
  };

  const handleSubmit = async () => {
    const result = await createIssue(taskId, title, body);
    setSubmitStatus(result.status);
    onSubmitted();
  };

  return (
    <section className="github-issue-draft-review">
      <h2>{t.githubIssueDraftTitle}</h2>
      <label>
        {t.githubInstructionLabel}
        <input value={instruction} onChange={(e) => setInstruction(e.target.value)} />
      </label>
      <Button variant="secondary" onClick={handleRequestAssistance}>
        {t.githubRequestAssistanceSubmit}
      </Button>
      {unavailable && <p>{t.githubAssistanceUnavailable}</p>}

      <label>
        {t.githubIssueTitleLabel}
        <input value={title} onChange={(e) => setTitle(e.target.value)} onBlur={handleUseManual} />
      </label>
      <label>
        {t.githubIssueBodyLabel}
        <textarea value={body} onChange={(e) => setBody(e.target.value)} onBlur={handleUseManual} />
      </label>

      <Button variant="primary" onClick={handleSubmit}>
        {t.githubSubmitIssueSubmit}
      </Button>
      {submitStatus === 'pending_approval' && <p>{t.githubIssuePendingApproval}</p>}
      {submitStatus === 'created' && <p>{t.githubIssueCreated}</p>}
    </section>
  );
}
