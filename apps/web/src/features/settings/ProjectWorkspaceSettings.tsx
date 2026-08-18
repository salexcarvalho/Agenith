import { useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import { Card } from '../../ui/Card';
import { archiveWorkspace, renameProject, renameWorkspace } from './api/settingsClient';

export function ProjectWorkspaceSettings() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [projectName, setProjectName] = useState(current?.name ?? '');
  const [workspaceName, setWorkspaceName] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (status !== 'ready' || !current) {
    return <p className="state-empty">{t.shellNoProjectContext}</p>;
  }

  async function handleRenameProject(e: FormEvent) {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await renameProject(current!.id, projectName);
      setMessage(t.settingsSaved);
    } catch {
      setError(t.settingsForbidden);
    }
  }

  async function handleRenameWorkspace(e: FormEvent) {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await renameWorkspace(current!.workspace_id, workspaceName);
      setMessage(t.settingsSaved);
    } catch {
      setError(t.settingsForbidden);
    }
  }

  async function handleArchiveWorkspace() {
    setMessage(null);
    setError(null);
    try {
      await archiveWorkspace(current!.workspace_id);
      setMessage(t.settingsWorkspaceArchived);
    } catch {
      setError(t.settingsForbidden);
    }
  }

  return (
    <div className="project-workspace-settings workspace-module-grid">
      {message && (
        <p className="state-success" role="status">
          {message}
        </p>
      )}
      {error && (
        <p className="state-error" role="alert">
          {error}
        </p>
      )}

      <Card title={t.settingsProjectTitle}>
        <form className="app-shell-content-form" onSubmit={handleRenameProject}>
          <label>
            {t.settingsProjectNameLabel}
            <input value={projectName} onChange={(e) => setProjectName(e.target.value)} required />
          </label>
          <Button type="submit">{t.settingsSave}</Button>
        </form>
      </Card>

      <Card title={t.settingsWorkspaceTitle}>
        <form className="app-shell-content-form" onSubmit={handleRenameWorkspace}>
          <label>
            {t.settingsWorkspaceNameLabel}
            <input value={workspaceName} onChange={(e) => setWorkspaceName(e.target.value)} required />
          </label>
          <Button type="submit">{t.settingsSave}</Button>
        </form>
        <Button variant="danger" onClick={handleArchiveWorkspace}>
          {t.settingsArchiveWorkspace}
        </Button>
      </Card>
    </div>
  );
}
