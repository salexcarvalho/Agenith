import { Stack, Archive, PencilSimple } from '@phosphor-icons/react';
import { type FormEvent, useCallback, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import type { Column } from '../../ui/DataTable';
import { Dialog } from '../../ui/Dialog';
import { IconButton } from '../../ui/IconButton';
import { ListPage } from '../../ui/ListPage';
import { archiveWorkspace, createWorkspace, listOrganizations, listWorkspaces, renameWorkspace, type OrganizationDto, type WorkspaceDto } from '../settings/api/settingsClient';

export function WorkspacesPage() {
  const { t } = useLocaleContext();
  const [organizations, setOrganizations] = useState<OrganizationDto[]>([]);
  const [organizationId, setOrganizationId] = useState('');
  const [workspaces, setWorkspaces] = useState<WorkspaceDto[]>([]);
  const [name, setName] = useState('');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<WorkspaceDto | null>(null);
  const [editName, setEditName] = useState('');
  const [archiving, setArchiving] = useState<WorkspaceDto | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const refresh = useCallback(() => {
    if (!organizationId) return;
    setLoading(true);
    void listWorkspaces(organizationId)
      .then(setWorkspaces)
      .catch(() => setError(t.settingsTenancyLoadError))
      .finally(() => setLoading(false));
  }, [organizationId, t.settingsTenancyLoadError]);

  useEffect(() => {
    void listOrganizations().then((items) => {
      setOrganizations(items);
      // Functional update so this effect does not have to depend on `organizationId`: it only
      // seeds a default and must never re-run (and re-seed) when the selection changes.
      // `||`, not `??`: the initial state is '' (falsy but not nullish), so `??` would keep it.
      setOrganizationId((selected) => selected || items[0]?.id || '');
    }).catch(() => setError(t.settingsTenancyLoadError));
  }, [t.settingsTenancyLoadError]);

  useEffect(() => { refresh(); }, [refresh]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!organizationId) return;
    setError(null);
    setMessage(null);
    try {
      setSaving(true);
      const created = await createWorkspace(organizationId, name.trim());
      setWorkspaces((items) => [...items, created]);
      setName('');
      setCreating(false);
      setMessage(t.settingsTenancyCreated);
    } catch {
      setError(t.settingsTenancyForbidden);
    } finally {
      setSaving(false);
    }
  }

  function beginEdit(workspace: WorkspaceDto) {
    setEditing(workspace);
    setEditName(workspace.name);
  }

  async function handleEditSubmit(event: FormEvent) {
    event.preventDefault();
    if (!editing || !editName.trim()) return;
    setError(null);
    setMessage(null);
    try {
      await renameWorkspace(editing.id, editName.trim());
      setEditing(null);
      setMessage(t.workspacesEdited);
      refresh();
    } catch {
      setError(t.workspacesForbidden);
    }
  }

  async function handleArchive() {
    if (!archiving) return;
    setError(null);
    setMessage(null);
    try {
      await archiveWorkspace(archiving.id);
      setArchiving(null);
      setMessage(t.workspacesArchived);
      refresh();
    } catch {
      setError(t.workspacesForbidden);
    }
  }

  const columns: Column<WorkspaceDto>[] = [
    {
      key: 'name',
      header: t.workspacesNameColumn,
      render: (workspace) => (
        <>
          {workspace.name}
          {workspace.is_default && <Badge variant="info">{t.workspacesDefaultBadge}</Badge>}
        </>
      ),
    },
    {
      key: 'organization_id',
      header: t.workspacesOrganizationColumn,
      render: (workspace) => (
        <span title={workspace.organization_id}>
          {organizations.find((item) => item.id === workspace.organization_id)?.name ??
            workspace.organization_id.slice(0, 8)}
        </span>
      ),
    },
  ];

  return (
    <ListPage
      className="workspaces-list"
      icon={Stack}
      title={t.settingsWorkspacesTitle}
      message={message}
      loading={loading}
      error={error}
      actions={
        <>
          <label className="workspaces-org-filter">
            {t.settingsOrganizationLabel}
            <select value={organizationId} onChange={(event) => setOrganizationId(event.target.value)}>
              {organizations.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <Button onClick={() => setCreating(true)}>{t.settingsCreateWorkspace}</Button>
        </>
      }
      columns={columns}
      rows={workspaces}
      rowKey={(workspace) => workspace.id}
      empty={{
        icon: Stack,
        message: t.settingsWorkspacesEmpty,
        action: <Button onClick={() => setCreating(true)}>{t.settingsCreateWorkspace}</Button>,
      }}
      rowActions={(workspace) => (
        <>
          <IconButton icon={PencilSimple} label={t.workspacesEditAction} onClick={() => beginEdit(workspace)} />
          <IconButton icon={Archive} label={t.workspacesArchiveAction} onClick={() => setArchiving(workspace)} />
        </>
      )}
    >
      <Dialog
        open={creating}
        title={t.workspacesCreateTitle}
        onClose={() => setCreating(false)}
        onSubmit={submit}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setCreating(false)}>
              {t.cancel}
            </Button>
            <Button type="submit" loading={saving}>
              {t.settingsCreateWorkspace}
            </Button>
          </>
        }
      >
        <label>
          {t.settingsNewNameLabel}
          <input value={name} onChange={(event) => setName(event.target.value)} required maxLength={255} />
        </label>
      </Dialog>

      <Dialog
        open={editing !== null}
        title={t.workspacesEditTitle}
        onClose={() => setEditing(null)}
        onSubmit={handleEditSubmit}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setEditing(null)}>{t.cancel}</Button>
            <Button type="submit">{t.save}</Button>
          </>
        }
      >
        <label>
          {t.workspacesEditNameLabel}
          <input value={editName} onChange={(event) => setEditName(event.target.value)} required maxLength={255} />
        </label>
      </Dialog>

      <Dialog
        open={archiving !== null}
        title={t.workspacesArchiveAction}
        onClose={() => setArchiving(null)}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setArchiving(null)}>{t.cancel}</Button>
            <Button variant="danger" onClick={handleArchive}>{t.workspacesArchiveAction}</Button>
          </>
        }
      >
        {archiving && <p>{t.workspacesArchiveConfirm.replace('{workspaceName}', archiving.name)}</p>}
      </Dialog>
    </ListPage>
  );
}