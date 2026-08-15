export interface PushDeepLink {
  entity_type: string;
  entity_id: string;
  project_id: string;
}

/**
 * Maps a push payload's deep_link (contracts/mobile-push-api.md) to an in-app navigation target
 * (FR-010). The payload only ever carries `{entity_type, entity_id, project_id}` — no
 * organization_id/workspace_id/board_id, so those path segments are filled with a placeholder
 * ("_"). This is safe: none of the destination leaf screens (018/019) use those segments for
 * their own data fetching, only `projectId` and the entity's own id — the destination screen's
 * existing access check (a 404, non-enumerating) governs what the user actually sees either way
 * (spec.md Edge Cases), exactly as it would for any other unresolved reference.
 */
export function resolveDeepLinkPath(deepLink: PushDeepLink): string {
  const { entity_type: entityType, entity_id: entityId, project_id: projectId } = deepLink;

  switch (entityType) {
    case 'idea':
      return `/organizations/_/workspaces/_/projects/${projectId}/ideas/${entityId}`;
    case 'task':
      return `/organizations/_/workspaces/_/projects/${projectId}/boards/_/tasks/${entityId}`;
    case 'approval':
      return `/organizations/_/workspaces/_/projects/${projectId}/approvals/${entityId}`;
    default:
      return `/organizations/_/workspaces/_/projects/${projectId}`;
  }
}
