import type { NotificationDto, PreferenceDto } from '../../src/features/notifications/api/notificationsClient';

interface MockNotificationsState {
  notifications: NotificationDto[];
  preferences: PreferenceDto[];
}

export function mockNotificationsFetch(): MockNotificationsState {
  const state: MockNotificationsState = { notifications: [], preferences: [] };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.match(/\/notifications\?unread_only=true$/) && method === 'GET') {
      return new Response(JSON.stringify(state.notifications.filter((n) => !n.read)), { status: 200 });
    }
    if (url.match(/\/notifications$/) && method === 'GET') {
      return new Response(JSON.stringify(state.notifications), { status: 200 });
    }
    const readMatch = url.match(/\/notifications\/([^/]+)\/read$/);
    if (readMatch && method === 'POST') {
      const notification = state.notifications.find((n) => n.id === readMatch[1]);
      if (notification) notification.read = true;
      return new Response(JSON.stringify(notification), { status: 200 });
    }
    if (url.match(/\/notifications\/preferences$/) && method === 'GET') {
      return new Response(JSON.stringify(state.preferences), { status: 200 });
    }
    const prefMatch = url.match(/\/notifications\/preferences\/([^/]+)$/);
    if (prefMatch && method === 'PUT') {
      const pref = state.preferences.find((p) => p.category === prefMatch[1]);
      if (pref) pref.email_enabled = body.email_enabled;
      return new Response(JSON.stringify(pref), { status: 200 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
