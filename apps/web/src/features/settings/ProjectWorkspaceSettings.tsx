import { useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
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
    <div className="project-workspace-settings">
      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}

      <section>
        <h2>{t.settingsProjectTitle}</h2>
        <form onSubmit={handleRenameProject}>
          <label>
            {t.settingsProjectNameLabel}
            <input value={projectName} onChange={(e) => setProjectName(e.target.value)} required />
          </label>
          <button type="submit">{t.settingsSave}</button>
        </form>
      </section>

      <section>
        <h2>{t.settingsWorkspaceTitle}</h2>
        <form onSubmit={handleRenameWorkspace}>
          <label>
            {t.settingsWorkspaceNameLabel}
            <input value={workspaceName} onChange={(e) => setWorkspaceName(e.target.value)} required />
          </label>
          <button type="submit">{t.settingsSave}</button>
        </form>
        <button type="button" onClick={handleArchiveWorkspace}>
          {t.settingsArchiveWorkspace}
        </button>
      </section>
    </div>
  );
}
