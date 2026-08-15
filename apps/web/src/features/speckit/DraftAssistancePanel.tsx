import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { decideSuggestion, requestDraftAssistance, SuggestionDto } from './api/speckitClient';

interface DraftAssistancePanelProps {
  projectId: string;
  contextId: string;
  onDecided: () => void;
}

/** Requests agent-drafting assistance and requires explicit accept/decline before anything
 * changes the context (feature 015, FR-004/FR-005/FR-006 — never automatically merged). */
export function DraftAssistancePanel({ projectId, contextId, onDecided }: DraftAssistancePanelProps) {
  const { t } = useLocaleContext();
  const [instruction, setInstruction] = useState('');
  const [suggestion, setSuggestion] = useState<SuggestionDto | null>(null);
  const [unavailable, setUnavailable] = useState(false);

  const handleRequest = async () => {
    setUnavailable(false);
    setSuggestion(null);
    const result = await requestDraftAssistance(projectId, contextId, instruction);
    if (!result.id) {
      setUnavailable(true);
      return;
    }
    setSuggestion(result);
  };

  const handleDecide = async (decision: 'accept' | 'decline') => {
    if (!suggestion?.id) return;
    await decideSuggestion(projectId, suggestion.id, decision);
    setSuggestion(null);
    onDecided();
  };

  return (
    <section className="speckit-draft-assistance">
      <h2>{t.speckitDraftAssistanceTitle}</h2>
      <label>
        {t.speckitInstructionLabel}
        <input value={instruction} onChange={(e) => setInstruction(e.target.value)} />
      </label>
      <Button variant="primary" onClick={handleRequest}>
        {t.speckitRequestAssistanceSubmit}
      </Button>
      {unavailable && <p>{t.speckitAssistanceUnavailable}</p>}
      {suggestion?.suggested_content && (
        <div>
          <p>{suggestion.suggested_content}</p>
          <Button variant="primary" onClick={() => handleDecide('accept')}>
            {t.speckitAcceptSuggestion}
          </Button>
          <Button variant="secondary" onClick={() => handleDecide('decline')}>
            {t.speckitDeclineSuggestion}
          </Button>
        </div>
      )}
    </section>
  );
}
