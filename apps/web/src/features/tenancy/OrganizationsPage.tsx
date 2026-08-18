import { Buildings } from '@phosphor-icons/react';
import { useEffect, useState, type FormEvent } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import type { Column } from '../../ui/DataTable';
import { Dialog } from '../../ui/Dialog';
import { ListPage } from '../../ui/ListPage';
import { createOrganization, listOrganizations, type OrganizationDto } from '../settings/api/settingsClient';

export function OrganizationsPage() {
  const { t } = useLocaleContext();
  const [organizations, setOrganizations] = useState<OrganizationDto[]>([]);
  const [name, setName] = useState('');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    void listOrganizations()
      .then(setOrganizations)
      .catch(() => setError(t.settingsTenancyLoadError))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const created = await createOrganization(name.trim());
      setOrganizations((items) => [...items, created]);
      setName('');
      setCreating(false);
      setMessage(t.settingsTenancyCreated);
    } catch {
      setError(t.settingsTenancyForbidden);
    } finally {
      setSaving(false);
    }
  }

  const columns: Column<OrganizationDto>[] = [
    { key: 'name', header: t.organizationsNameColumn },
    {
      key: 'role',
      header: t.organizationsRoleColumn,
      render: (organization) =>
        organization.role ? <Badge variant="info">{organization.role}</Badge> : '—',
    },
  ];

  return (
    <ListPage
      className="organizations-list"
      icon={Buildings}
      title={t.settingsOrganizationsTitle}
      message={message}
      loading={loading}
      error={error}
      actions={<Button onClick={() => setCreating(true)}>{t.settingsCreateOrganization}</Button>}
      columns={columns}
      rows={organizations}
      rowKey={(organization) => organization.id}
      empty={{
        icon: Buildings,
        message: t.settingsOrganizationsEmpty,
        action: <Button onClick={() => setCreating(true)}>{t.settingsCreateOrganization}</Button>,
      }}
    >
      <Dialog
        open={creating}
        title={t.organizationsCreateTitle}
        onClose={() => setCreating(false)}
        onSubmit={submit}
        actions={
          <>
            <Button variant="secondary" type="button" onClick={() => setCreating(false)}>
              {t.cancel}
            </Button>
            <Button type="submit" loading={saving}>
              {t.settingsCreateOrganization}
            </Button>
          </>
        }
      >
        <label>
          {t.settingsNewNameLabel}
          <input value={name} onChange={(event) => setName(event.target.value)} required maxLength={255} />
        </label>
      </Dialog>
    </ListPage>
  );
}
