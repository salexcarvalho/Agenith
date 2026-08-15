import { apiFetch } from '../api/client';

export interface DeviceRegistration {
  id: string;
  platform: 'ios' | 'android';
  push_token: string;
  status: 'active' | 'revoked' | 'invalid';
  registered_at: string;
}

export function registerDevice(platform: 'ios' | 'android', pushToken: string): Promise<DeviceRegistration> {
  return apiFetch('/notifications/devices', { method: 'POST', body: { platform, push_token: pushToken } });
}

export function revokeDevice(deviceRegistrationId: string): Promise<{ id: string; status: string }> {
  return apiFetch(`/notifications/devices/${deviceRegistrationId}`, { method: 'DELETE' });
}

export interface NotificationPreference {
  category: string;
  email_enabled: boolean;
  push_enabled: boolean;
  project_id: string | null;
}

export function listPreferences(projectId?: string): Promise<NotificationPreference[]> {
  const query = projectId ? `?project_id=${projectId}` : '';
  return apiFetch(`/notifications/preferences${query}`);
}

export function setPreference(
  category: string,
  fields: { email_enabled?: boolean; push_enabled?: boolean; project_id?: string },
): Promise<NotificationPreference> {
  return apiFetch(`/notifications/preferences/${category}`, { method: 'PUT', body: fields });
}
