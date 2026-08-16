import { FileText } from '@phosphor-icons/react';
import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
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
  if (status !== 'ready' || !current) return <section><PageHeader icon={FileText} title={t.navSpecKit} /><p className="state-empty">{t.shellNoProjectContext}</p></section>;
  return <section className="speckit-page">
    <PageHeader icon={FileText} title={t.navSpecKit} description={t.speckitHumanApprovalNote} />
    <div className="workspace-module-grid">
      <Card><ContextBuilder projectId={current.id} onAssembled={setContext} /></Card>
      {context && <Card><DraftAssistancePanel projectId={current.id} contextId={context.id} onDecided={() => setRevision((value) => value + 1)} /></Card>}
      {context && <Card><ExportReview key={`${context.id}-${revision}`} projectId={current.id} context={context} /></Card>}
      <Card><ExportHistory key={revision} projectId={current.id} /></Card>
    </div>
  </section>;
}
