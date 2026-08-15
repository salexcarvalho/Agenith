export interface NotificationDto {
  id: string;
  event_type: string;
  content_snapshot: Record<string, unknown>;
  read: boolean;
  created_at: string;
}

export interface PreferenceDto {
  category: string;
  email_enabled: boolean;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const code = body?.detail?.error?.code ?? response.statusText;
    throw new Error(`Notifications request failed: ${code}`);
  }
  return response.json();
}

export async function listNotifications(unreadOnly = false): Promise<NotificationDto[]> {
  const params = unreadOnly ? '?unread_only=true' : '';
  const response = await fetch(`/notifications${params}`, { credentials: 'include' });
  return handle<NotificationDto[]>(response);
}

export async function markRead(notificationId: string): Promise<NotificationDto> {
  const response = await fetch(`/notifications/${notificationId}/read`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<NotificationDto>(response);
}

export async function listPreferences(): Promise<PreferenceDto[]> {
  const response = await fetch('/notifications/preferences', { credentials: 'include' });
  return handle<PreferenceDto[]>(response);
}

export async function setPreference(category: string, emailEnabled: boolean): Promise<PreferenceDto> {
  const response = await fetch(`/notifications/preferences/${category}`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email_enabled: emailEnabled }),
  });
  return handle<PreferenceDto>(response);
}
