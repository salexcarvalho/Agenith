import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { fetchRunTimeline, RunTimelineDto } from './api/agentsClient';

interface RunTimelineProps {
  projectId: string;
  runId: string;
}

/** Full inspectable timeline for a run — request, steps, artifacts, context, outcome (FR-010). */
export function RunTimeline({ projectId, runId }: RunTimelineProps) {
  const { t } = useLocaleContext();
  const [timeline, setTimeline] = useState<RunTimelineDto | null>(null);

  useEffect(() => {
    fetchRunTimeline(projectId, runId).then(setTimeline).catch(() => setTimeline(null));
  }, [projectId, runId]);

  if (!timeline) {
    return null;
  }

  return (
    <section className="agents-run-timeline">
      <h2>{t.agentsTimelineTitle}</h2>
      <p className="agents-advisory-note">{t.agentsAdvisoryNote}</p>
      <p>
        {t.agentsRunStatusLabel}: {timeline.status}
      </p>
      {timeline.context_summary && (
        <p>
          {t.agentsContextSummaryLabel}: {timeline.context_summary}
        </p>
      )}

      <h3>{t.agentsStepsLabel}</h3>
      <ol>
        {timeline.steps.map((step) => (
          <li key={step.id}>
            [{step.kind}] {step.description} — {step.status}
          </li>
        ))}
      </ol>

      <h3>{t.agentsArtifactsLabel}</h3>
      <ul>
        {timeline.artifacts.map((artifact) => (
          <li key={artifact.id}>{artifact.content}</li>
        ))}
      </ul>
    </section>
  );
}
