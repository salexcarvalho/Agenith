import { registerForPushNotifications } from '../../src/notifications/registerDevice';

jest.mock('expo-secure-store');
jest.mock('expo-notifications');
const { __setPermissionStatus } = jest.requireMock('expo-notifications') as typeof import('../../__mocks__/expo-notifications');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('registerForPushNotifications', () => {
  it('registers the device and stores its registration id when permission is granted', async () => {
    __setPermissionStatus('granted');
    const fetchMock = jest.fn().mockImplementation((url: string, init: RequestInit) => {
      expect(url).toContain('/notifications/devices');
      const body = JSON.parse(init.body as string);
      expect(body.push_token).toBe('fake-push-token');
      return jsonResponse({ id: 'device-1', platform: body.platform, push_token: body.push_token, status: 'active', registered_at: '' });
    });
    global.fetch = fetchMock;

    const outcome = await registerForPushNotifications();
    expect(outcome).toBe('registered');
    expect(fetchMock).toHaveBeenCalled();
  });

  it('returns permission_denied without calling the API when the OS denies push', async () => {
    __setPermissionStatus('denied');
    const fetchMock = jest.fn();
    global.fetch = fetchMock;

    const outcome = await registerForPushNotifications();
    expect(outcome).toBe('permission_denied');
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
