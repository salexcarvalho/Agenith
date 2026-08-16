import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { Button } from '../../../ui/Button';
import { ConnectionDto, connectAccount, getConnection, revokeConnection } from './api/githubClient';

interface ConnectionPanelProps {
  orgId: string;
}

/** Connects/revokes a GitHub account credential (feature 016, FR-001/FR-002 — never shows the
 * raw token back, only a masked display, mirrors 010's ProviderCredentialForm pattern). */
export function ConnectionPanel({ orgId }: ConnectionPanelProps) {
  const { t } = useLocaleContext();
  const [accessToken, setAccessToken] = useState('');
  const [connection, setConnection] = useState<ConnectionDto | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getConnection(orgId).then(setConnection).catch(() => setError(t.githubConnectionLoadError));
  }, [orgId, t.githubConnectionLoadError]);

  const handleConnect = async () => {
    setError(null);
    try {
      const result = await connectAccount(orgId, accessToken);
      setConnection(result);
      setAccessToken('');
    } catch {
      setError(t.githubInvalidCredential);
    }
  };

  const handleRevoke = async () => {
    await revokeConnection(orgId);
    setConnection(null);
  };

  return (
    <section className="github-connection-panel">
      <h2>{t.githubConnectionTitle}</h2>
      {connection ? (
        <div>
          <p>
            {t.githubConnectedAsLabel}: {connection.github_account_login} ({connection.masked_display})
          </p>
          <Button variant="secondary" onClick={handleRevoke}>
            {t.githubRevokeSubmit}
          </Button>
        </div>
      ) : (
        <div>
          <label>
            {t.githubAccessTokenLabel}
            <input type="password" value={accessToken} onChange={(e) => setAccessToken(e.target.value)} />
          </label>
          <Button variant="primary" onClick={handleConnect}>
            {t.githubConnectSubmit}
          </Button>
          {error && <p role="alert">{error}</p>}
        </div>
      )}
    </section>
  );
}
