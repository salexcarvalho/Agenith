import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { ApprovalInbox } from './ApprovalInbox';
import { PolicyConfigPanel } from './PolicyConfigPanel';

export function ApprovalsPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  if (status !== 'ready' || !current) return <section className="approvals-page"><h1>{t.navApprovals}</h1><p className="state-empty">{t.shellNoProjectContext}</p></section>;
  return <section className="approvals-page"><h1>{t.navApprovals}</h1><div className="workspace-module-grid"><ApprovalInbox projectId={current.id} /><PolicyConfigPanel scopeType="project" scopeId={current.id} /></div></section>;
}
