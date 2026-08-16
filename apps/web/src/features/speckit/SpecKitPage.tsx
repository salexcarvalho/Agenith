import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { ContextBuilder } from './ContextBuilder';
import { DraftAssistancePanel } from './DraftAssistancePanel';
import { ExportHistory } from './ExportHistory';
import { ExportReview } from './ExportReview';
import type { ContextDto } from './api/speckitClient';

export function SpecKitPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [context, setContext] = useState<ContextDto | null>(null);
  const [revision, setRevision] = useState(0);
  if (status !== 'ready' || !current) return <section><h1>{t.navSpecKit}</h1><p className="state-empty">{t.shellNoProjectContext}</p></section>;
  return <section className="speckit-page"><h1>{t.navSpecKit}</h1><p>{t.speckitHumanApprovalNote}</p><div className="workspace-module-grid">
    <ContextBuilder projectId={current.id} onAssembled={setContext} />
    {context && <DraftAssistancePanel projectId={current.id} contextId={context.id} onDecided={() => setRevision((value) => value + 1)} />}
    {context && <ExportReview key={`${context.id}-${revision}`} projectId={current.id} context={context} />}
    <ExportHistory key={revision} projectId={current.id} />
  </div></section>;
}
