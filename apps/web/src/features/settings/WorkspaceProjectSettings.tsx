import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { ModelPolicyPanel } from '../ai/settings/ModelPolicyPanel';
import { WorkspaceOverridePanel } from '../ai/settings/WorkspaceOverridePanel';
import { ProjectWorkspaceSettings } from './ProjectWorkspaceSettings';

/** Workspace- and project-scoped configuration.
 *
 *  Model overrides are a workspace setting; they used to sit on the AI screen next to
 *  organization-level administration, which is a different scope entirely. */
export function WorkspaceProjectSettings() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();

  if (status !== 'ready' || !current) {
    return <p className="state-empty">{t.shellNoProjectContext}</p>;
  }

  return (
    <>
      <ProjectWorkspaceSettings />
      <div className="workspace-module-grid">
        <Card>
          <WorkspaceOverridePanel workspaceId={current.workspace_id} canGrantPermission />
        </Card>
        <Card>
          <ModelPolicyPanel workspaceId={current.workspace_id} />
        </Card>
      </div>
    </>
  );
}
