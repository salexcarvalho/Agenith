export interface ProviderCredentialDto {
  provider: string;
  masked_display: string;
  configured_by: string;
  updated_at: string;
}

export interface ProviderListEntryDto {
  provider: string;
  masked_display: string;
  configured_at: string;
  model_count: number;
}

export interface CatalogEntryDto {
  id: string;
  provider: string;
  model_id: string;
  capabilities: Record<string, unknown>;
  enabled: boolean;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`AI admin request failed: ${response.statusText}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

export async function listProviders(orgId: string): Promise<ProviderListEntryDto[]> {
  const response = await fetch(`/organizations/${orgId}/ai/providers`, { credentials: 'include' });
  const body = await handle<{ providers: ProviderListEntryDto[] }>(response);
  return body.providers;
}

export async function configureProviderCredential(
  orgId: string,
  provider: string,
  apiKey: string,
): Promise<ProviderCredentialDto> {
  const response = await fetch(`/organizations/${orgId}/ai/providers/${provider}/credential`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ api_key: apiKey }),
  });
  return handle<ProviderCredentialDto>(response);
}

export async function removeProviderCredential(orgId: string, provider: string): Promise<void> {
  const response = await fetch(`/organizations/${orgId}/ai/providers/${provider}/credential`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function listCatalog(orgId: string): Promise<CatalogEntryDto[]> {
  const response = await fetch(`/organizations/${orgId}/ai/catalog`, { credentials: 'include' });
  const body = await handle<{ entries: CatalogEntryDto[] }>(response);
  return body.entries;
}

export async function registerModel(
  orgId: string,
  args: { provider: string; modelId: string; capabilities?: Record<string, unknown> },
): Promise<CatalogEntryDto> {
  const response = await fetch(`/organizations/${orgId}/ai/catalog`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      provider: args.provider,
      model_id: args.modelId,
      capabilities: args.capabilities ?? {},
    }),
  });
  return handle<CatalogEntryDto>(response);
}

export async function setModelEnabled(
  orgId: string,
  entryId: string,
  enabled: boolean,
): Promise<CatalogEntryDto> {
  const response = await fetch(`/organizations/${orgId}/ai/catalog/${entryId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled }),
  });
  return handle<CatalogEntryDto>(response);
}

export async function fetchEffectiveCatalog(workspaceId: string): Promise<CatalogEntryDto[]> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/effective-catalog`, {
    credentials: 'include',
  });
  const body = await handle<{ entries: CatalogEntryDto[] }>(response);
  return body.entries;
}

export async function setWorkspaceOverridePermission(
  workspaceId: string,
  permitted: boolean,
): Promise<{ workspace_id: string; override_permitted: boolean }> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/override-permission`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ permitted }),
  });
  return handle(response);
}

export async function setWorkspaceOverride(workspaceId: string, catalogEntryId: string): Promise<void> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/overrides/${catalogEntryId}`, {
    method: 'PUT',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function removeWorkspaceOverride(workspaceId: string, catalogEntryId: string): Promise<void> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/overrides/${catalogEntryId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export interface PricingEntryDto {
  provider: string;
  model_id: string;
  input_token_rate: number;
  output_token_rate: number;
  updated_at: string;
}

export async function listPricing(orgId: string): Promise<PricingEntryDto[]> {
  const response = await fetch(`/organizations/${orgId}/ai/pricing`, { credentials: 'include' });
  const body = await handle<{ entries: PricingEntryDto[] }>(response);
  return body.entries;
}

export async function setPricing(
  orgId: string,
  args: { provider: string; modelId: string; inputTokenRate: number; outputTokenRate: number },
): Promise<PricingEntryDto> {
  const response = await fetch(`/organizations/${orgId}/ai/pricing`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      provider: args.provider,
      model_id: args.modelId,
      input_token_rate: args.inputTokenRate,
      output_token_rate: args.outputTokenRate,
    }),
  });
  return handle<PricingEntryDto>(response);
}

export interface UsageDashboardDto {
  total_by_provider: Array<{ provider: string; estimated_cost: number }>;
  total_by_model: Array<{ model_id: string; estimated_cost: number }>;
  total_by_user: Array<{ user_id: string; estimated_cost: number }>;
  total_estimated_cost: number;
  cost_is_estimate: boolean;
}

export interface ProjectUsageRecordDto {
  id: string;
  provider: string;
  model_id: string;
  input_tokens: number | null;
  output_tokens: number | null;
  latency_ms: number;
  status: string;
  estimated_cost: number | null;
  estimated_cost_available: boolean;
  user_id: string;
  created_at: string;
}

export interface ProjectUsageDto {
  records: ProjectUsageRecordDto[];
}

/** Project-scoped raw usage (feature 011/026) — reachable to any Project member, distinct from
 * `fetchUsageDashboard`'s Organization-admin-gated aggregate view. */
export async function fetchProjectUsage(projectId: string): Promise<ProjectUsageDto> {
  const response = await fetch(`/projects/${projectId}/ai/usage`, { credentials: 'include' });
  return handle<ProjectUsageDto>(response);
}

export async function fetchUsageDashboard(
  orgId: string,
  scope?: { scope: 'workspace' | 'project'; scopeId: string },
): Promise<UsageDashboardDto> {
  const params = scope ? `?scope=${scope.scope}&scope_id=${scope.scopeId}` : '';
  const response = await fetch(`/organizations/${orgId}/ai/usage-dashboard${params}`, {
    credentials: 'include',
  });
  return handle<UsageDashboardDto>(response);
}

export interface ModelPolicyDto {
  default_entry_id: string | null;
  fallback_entry_id: string | null;
  agent_overrides: Record<string, string>;
}

/** Feature 038: workspace default/fallback/per-agent model policy. */
export async function fetchModelPolicy(workspaceId: string): Promise<ModelPolicyDto> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/model-policy`, { credentials: 'include' });
  return handle<ModelPolicyDto>(response);
}

export async function updateModelPolicy(workspaceId: string, policy: ModelPolicyDto): Promise<ModelPolicyDto> {
  const response = await fetch(`/workspaces/${workspaceId}/ai/model-policy`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(policy),
  });
  return handle<ModelPolicyDto>(response);
}
