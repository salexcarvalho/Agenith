import { ChatCircleDots } from '@phosphor-icons/react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
import { ApprovalInbox } from './ApprovalInbox';
import { PolicyConfigPanel } from './PolicyConfigPanel';

export function ApprovalsPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  if (status !== 'ready' || !current) return <section className="approvals-page"><PageHeader icon={ChatCircleDots} title={t.navApprovals} /><p className="state-empty">{t.shellNoProjectContext}</p></section>;
  return <section className="approvals-page">
    <PageHeader icon={ChatCircleDots} title={t.navApprovals} description={t.approvalsPageDescription} />
    <div className="workspace-module-grid">
      <Card><ApprovalInbox projectId={current.id} /></Card>
      <Card><PolicyConfigPanel scopeType="project" scopeId={current.id} /></Card>
    </div>
  </section>;
}
