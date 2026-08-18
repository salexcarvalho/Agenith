import { useEffect, useState } from 'react';
import { useTenancyContext } from './useTenancyContext';

export type OrganizationIdState =
  | { status: 'loading'; organizationId: null }
  | { status: 'ready'; organizationId: string }
  | { status: 'error'; organizationId: null };

/** Resolves the current workspace's parent organization.
 *
 *  There is no "current organization" in the session, so any organization-scoped screen has to
 *  walk workspace → organization. Three screens each had their own copy of this fetch; keeping
 *  one means they cannot drift on error handling or on which membership-protected endpoint
 *  they call. */
export function useOrganizationId(): OrganizationIdState {
  const { status, current } = useTenancyContext();
  const [organizationId, setOrganizationId] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (status !== 'ready' || !current) return;
    let active = true;
    setFailed(false);
    fetch(`/workspaces/${current.workspace_id}`, { credentials: 'include' })
      .then((response) => {
        if (!response.ok) throw new Error(String(response.status));
        return response.json();
      })
      .then((workspace) => {
        if (active) setOrganizationId(workspace.organization_id);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, [status, current]);

  if (failed) return { status: 'error', organizationId: null };
  if (organizationId) return { status: 'ready', organizationId };
  return { status: 'loading', organizationId: null };
}
