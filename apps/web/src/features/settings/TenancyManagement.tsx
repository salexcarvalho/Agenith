import { useEffect, useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Button } from '../../ui/Button';
import { createOrganization, createProject, createWorkspace, listOrganizations, listWorkspaceProjects, listWorkspaces, restoreProject, type OrganizationDto, type ProjectDto, type WorkspaceDto } from './api/settingsClient';

export function TenancyManagement() {
  const { t } = useLocaleContext();
  const { status, current, projects, selectProject } = useTenancyContext();
  const [organizations, setOrganizations] = useState<OrganizationDto[]>([]);
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [workspaceProjects, setWorkspaceProjects] = useState<ProjectDto[]>([]);
  const [archivedProjects, setArchivedProjects] = useState<ProjectDto[]>([]);
  const [organizationId, setOrganizationId] = useState('');
  const [workspaceId, setWorkspaceId] = useState(current?.workspace_id ?? '');
  const [name, setName] = useState('');
  const [projectName, setProjectName] = useState('');
  const [visibility, setVisibility] = useState<'PRIVATE' | 'WORKSPACE'>('PRIVATE');
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const refreshProjects = () => {
    if (!workspaceId) return;
    void listWorkspaceProjects(workspaceId).then(setWorkspaceProjects).catch(() => setError(t.settingsTenancyLoadError));
    void listWorkspaceProjects(workspaceId, true)
      .then((items) => setArchivedProjects(items.filter((p) => p.archived_at)))
      .catch(() => setArchivedProjects([]));
  };

  useEffect(() => { void listOrganizations().then((items) => { setOrganizations(items); if (!organizationId && items[0]) setOrganizationId(items[0].id); }).catch(() => setError(t.settingsTenancyLoadError)); }, []);
  useEffect(() => {
    if (!organizationId) return;
    void listWorkspaces(organizationId).then((items) => { setWorkspaces(items); const selected = items.find((item) => item.id === current?.workspace_id) ?? items[0]; if (selected) setWorkspaceId(selected.id); }).catch(() => setError(t.settingsTenancyLoadError));
  }, [organizationId, current?.workspace_id]);
  useEffect(refreshProjects, [workspaceId]);

  async function submitOrganization(event: FormEvent) { event.preventDefault(); setError(null); setMessage(null); try { const created = await createOrganization(name.trim()); setOrganizations((items) => [...items, created]); setOrganizationId(created.id); setName(''); setMessage(t.settingsTenancyCreated); } catch { setError(t.settingsTenancyForbidden); } }
  async function submitWorkspace(event: FormEvent) { event.preventDefault(); if (!organizationId) return; setError(null); setMessage(null); try { const created = await createWorkspace(organizationId, name.trim()); setWorkspaces((items) => [...items, created]); setWorkspaceId(created.id); setName(''); setMessage(t.settingsTenancyCreated); } catch { setError(t.settingsTenancyForbidden); } }
  async function submitProject(event: FormEvent) { event.preventDefault(); if (!workspaceId) return; setError(null); setMessage(null); try { const created = await createProject(workspaceId, projectName.trim(), visibility); setWorkspaceProjects((items) => [...items, created]); setProjectName(''); setMessage(t.settingsTenancyCreated); selectProject(created.id); } catch { setError(t.settingsTenancyForbidden); } }
  async function handleRestore(projectId: string) { setError(null); try { await restoreProject(projectId); refreshProjects(); } catch { setError(t.settingsTenancyForbidden); } }

  if (status === 'loading') return <p className="state-loading">{t.settingsLoading}</p>;
  return <section className="tenancy-management">
    <h2>{t.settingsTenancyTitle}</h2>
    {message && <p className="state-success" role="status">{message}</p>}
    {error && <p className="state-error" role="alert">{error}</p>}
    <div className="tenancy-management-grid">
      <section><h3>{t.settingsOrganizationsTitle}</h3><label>{t.settingsOrganizationLabel}<select value={organizationId} onChange={(event) => setOrganizationId(event.target.value)}>{organizations.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><form onSubmit={submitOrganization}><label>{t.settingsNewNameLabel}<input value={name} onChange={(event) => setName(event.target.value)} required /></label><Button type="submit">{t.settingsCreateOrganization}</Button></form></section>
      <section><h3>{t.settingsWorkspacesTitle}</h3><label>{t.settingsWorkspaceLabel}<select value={workspaceId} onChange={(event) => setWorkspaceId(event.target.value)}>{workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><form onSubmit={submitWorkspace}><label>{t.settingsNewNameLabel}<input value={name} onChange={(event) => setName(event.target.value)} required /></label><Button type="submit">{t.settingsCreateWorkspace}</Button></form></section>
      <section><h3>{t.settingsProjectsTitle}</h3><label>{t.settingsProjectLabel}<select value={current?.id ?? ''} onChange={(event) => selectProject(event.target.value)}>{(workspaceProjects.length ? workspaceProjects : projects).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><form onSubmit={submitProject}><label>{t.settingsNewNameLabel}<input value={projectName} onChange={(event) => setProjectName(event.target.value)} required /></label><label>{t.settingsVisibilityLabel}<select value={visibility} onChange={(event) => setVisibility(event.target.value as 'PRIVATE' | 'WORKSPACE')}><option value="PRIVATE">PRIVATE</option><option value="WORKSPACE">WORKSPACE</option></select></label><Button type="submit">{t.settingsCreateProject}</Button></form></section>
    </div>
    <section className="tenancy-archived-projects">
      <h3>{t.settingsArchivedProjectsTitle}</h3>
      {archivedProjects.length === 0 ? (
        <p className="state-empty">{t.settingsArchivedProjectsEmpty}</p>
      ) : (
        <ul>
          {archivedProjects.map((item) => (
            <li key={item.id}>
              <span>{item.name}</span>
              <Button variant="secondary" onClick={() => handleRestore(item.id)}>{t.settingsRestoreProjectAction}</Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  </section>;
}
