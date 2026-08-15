import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { buildContext, ContextDto } from './api/speckitClient';

interface ContextBuilderProps {
  projectId: string;
  onAssembled: (context: ContextDto) => void;
}

/** Assembles a spec-ready context from approved Idea/Task ids (feature 015, FR-001/FR-002). A
 * non-approved id is rejected server-side; this component surfaces that error rather than
 * pre-filtering client-side (the server is the single source of truth for approval state). */
export function ContextBuilder({ projectId, onAssembled }: ContextBuilderProps) {
  const { t } = useLocaleContext();
  const [ideaIds, setIdeaIds] = useState('');
  const [taskIds, setTaskIds] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleAssemble = async () => {
    setError(null);
    try {
      const context = await buildContext(
        projectId,
        ideaIds.split(',').map((s) => s.trim()).filter(Boolean),
        taskIds.split(',').map((s) => s.trim()).filter(Boolean),
      );
      onAssembled(context);
    } catch {
      setError(t.speckitContentNotApproved);
    }
  };

  return (
    <section className="speckit-context-builder">
      <h2>{t.speckitContextBuilderTitle}</h2>
      <label>
        {t.speckitIdeaIdsLabel}
        <input value={ideaIds} onChange={(e) => setIdeaIds(e.target.value)} />
      </label>
      <label>
        {t.speckitTaskIdsLabel}
        <input value={taskIds} onChange={(e) => setTaskIds(e.target.value)} />
      </label>
      <Button variant="primary" onClick={handleAssemble}>
        {t.speckitAssembleSubmit}
      </Button>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
