import { GitBranch } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { Button } from '../../../ui/Button';
import { DataTable } from '../../../ui/DataTable';
import { linkRepository, listRepositoryLinks, RepositoryLinkDto } from './api/githubClient';

interface RepositoryLinkSelectorProps {
  projectId: string;
}

/** Links a Project to one or more repositories under the connected account (feature 016,
 * FR-003/FR-004). */
export function RepositoryLinkSelector({ projectId }: RepositoryLinkSelectorProps) {
  const { t } = useLocaleContext();
  const [links, setLinks] = useState<RepositoryLinkDto[]>([]);
  const [owner, setOwner] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    listRepositoryLinks(projectId).then(setLinks).catch(() => setLinks([]));
  };

  useEffect(refresh, [projectId]);

  const handleLink = async () => {
    setError(null);
    try {
      await linkRepository(projectId, owner, name);
      setOwner('');
      setName('');
      refresh();
    } catch {
      setError(t.githubNoActiveConnection);
    }
  };

  return (
    <section className="github-repository-link-selector">
      <h2>{t.githubRepositoryLinksTitle}</h2>
      <label>
        {t.githubRepositoryOwnerLabel}
        <input value={owner} onChange={(e) => setOwner(e.target.value)} />
      </label>
      <label>
        {t.githubRepositoryNameLabel}
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <Button variant="primary" onClick={handleLink}>
        {t.githubLinkRepositorySubmit}
      </Button>
      {error && <p role="alert">{error}</p>}
      <DataTable
        caption={t.integrationsRepositoryColumn}
        columns={[
          {
            key: 'repository',
            header: t.integrationsRepositoryColumn,
            render: (link) => `${link.repository_owner}/${link.repository_name}`,
          },
        ]}
        rows={links}
        rowKey={(link) => link.id}
        empty={{ icon: GitBranch, message: t.githubNoRepositoryLinks }}
      />
    </section>
  );
}
