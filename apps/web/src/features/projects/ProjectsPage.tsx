import { FolderSimple, ArrowSquareOut, Archive, PencilSimple } from '@phosphor-icons/react';
import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import type { Column } from '../../ui/DataTable';
import { Dialog } from '../../ui/Dialog';
import { IconButton } from '../../ui/IconButton';
import { ListPage } from '../../ui/ListPage';
import {
  archiveProject,
  listWorkspaceProjects,
  renameProject,
  restoreProject,
  type ProjectDto,
} from '../settings/api/settingsClient';

/** Project listing screen — the reference implementation of the shared listing pattern.
 *  Lists every project the caller belongs to (the same membership-scoped source as the topbar
 *  switcher) so someone with several projects sees them all at once. Archived projects of the
 *  current workspace follow below with a restore action. */
export function ProjectsPage() {
  const { t } = useLocaleContext();
  const { status, current, projects, selectProject } = useTenancyContext();
  const navigate = useNavigate();

  const [editing, setEditing] = useState<{ id: string; name: string; visibility: string } | null>(null);
  const [editName, setEditName] = useState('');
  const [editVisibility, setEditVisibility] = useState<'PRIVATE' | 'WORKSPACE'>('PRIVATE');
  const [archiving, setArchiving] = useState<{ id: string; name: string } | null>(null);
  const [archived, setArchived] = useState<ProjectDto[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const refresh = () => window.dispatchEvent(new Event('agenith:project-change'));

  useEffect(() => {
    if (!current) return;
    void listWorkspaceProjects(current.workspace_id, true)
      .then((items) => setArchived(items.filter((p) => p.archived_at)))
      .catch(() => setArchived([]));
  }, [current]);

  function openProject(projectId: string) {
    selectProject(projectId);
    navigate('/overview');
  }

  function beginEdit(project: { id: string; name: string; visibility: string }) {
    setEditing(project);
    setEditName(project.name);
    setEditVisibility(project.visibility === 'WORKSPACE' ? 'WORKSPACE' : 'PRIVATE');
  }

  async function handleEditSubmit(event: FormEvent) {
    event.preventDefault();
    if (!editing || !editName.trim()) return;
    try {
      await renameProject(editing.id, editName.trim());
      setMessage(t.projectsEdited);
      setEditing(null);
      refresh();
    } catch {
      setMessage(t.projectsEditForbidden);
    }
  }

  async function handleArchive() {
    if (!archiving) return;
    try {
      await archiveProject(archiving.id);
      setMessage(t.projectsArchived);
      setArchiving(null);
      refresh();
    } catch {
      setMessage(t.projectsArchiveForbidden);
    }
  }

  async function handleRestore(projectId: string) {
    try {
      await restoreProject(projectId);
      setArchived((items) => items.filter((item) => item.id !== projectId));
      setMessage(t.projectsRestored);
      refresh();
    } catch {
      setMessage(t.projectsArchiveForbidden);
    }
  }

  const visibilityLabel = (visibility: string) =>
    visibility === 'WORKSPACE' ? t.projectsVisibilityWorkspace : t.projectsVisibilityPrivate;

  const columns: Column<(typeof projects)[number]>[] = [
    {
      key: 'name',
      header: t.projectsNameColumn,
      render: (project) => (
        <>
          {project.name}
          {project.id === current?.id && <Badge variant="info">{t.projectsCurrentBadge}</Badge>}
        </>
      ),
    },
    {
      key: 'workspace',
      header: t.projectsWorkspaceColumn,
      render: (project) => <span title={project.workspace_id}>{project.workspace_id.slice(0, 8)}</span>,
    },
    {
      key: 'visibility',
      header: t.projectsVisibilityColumn,
      render: (project) => visibilityLabel(project.visibility),
    },
  ];

  return (
    <ListPage
      className="projects-list"
      icon={FolderSimple}
      title={t.projectsListTitle}
      message={message}
      loading={status === 'loading'}
      columns={columns}
      rows={projects}
      rowKey={(project) => project.id}
      empty={{ icon: FolderSimple, message: t.projectsListEmpty }}
      rowActions={(project) => (
        <>
          <IconButton icon={ArrowSquareOut} label={t.projectsOpenAction} onClick={() => openProject(project.id)} />
          <IconButton icon={PencilSimple} label={t.projectsEditAction} onClick={() => beginEdit(project)} />
          <IconButton
            icon={Archive}
            label={t.projectsArchiveAction}
            onClick={() => setArchiving({ id: project.id, name: project.name })}
          />
        </>
      )}
    >
      {archived.length > 0 && (
        <section className="tenancy-archived-projects">
          <h2>{t.settingsArchivedProjectsTitle}</h2>
          <ul>
            {archived.map((item) => (
              <li key={item.id}>
                <span>{item.name}</span>
                <Button variant="secondary" onClick={() => handleRestore(item.id)}>
                  {t.settingsRestoreProjectAction}
                </Button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <Dialog
        open={editing !== null}
        title={t.projectsEditTitle}
        onClose={() => setEditing(null)}
        onSubmit={handleEditSubmit}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setEditing(null)}>
              {t.cancel}
            </Button>
            <Button type="submit">{t.projectsEditSave}</Button>
          </>
        }
      >
        <label>
          {t.projectsEditNameLabel}
          <input value={editName} onChange={(e) => setEditName(e.target.value)} required maxLength={255} />
        </label>
        <label>
          {t.projectsEditVisibilityLabel}
          <select
            value={editVisibility}
            onChange={(e) => setEditVisibility(e.target.value as 'PRIVATE' | 'WORKSPACE')}
          >
            <option value="PRIVATE">{t.projectsVisibilityPrivate}</option>
            <option value="WORKSPACE">{t.projectsVisibilityWorkspace}</option>
          </select>
        </label>
      </Dialog>

      <Dialog
        open={archiving !== null}
        title={t.projectsArchiveAction}
        onClose={() => setArchiving(null)}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setArchiving(null)}>
              {t.cancel}
            </Button>
            <Button variant="danger" onClick={handleArchive}>
              {t.projectsArchiveAction}
            </Button>
          </>
        }
      >
        {archiving && <p>{t.projectsArchiveConfirm.replace('{projectName}', archiving.name)}</p>}
      </Dialog>
    </ListPage>
  );
}
