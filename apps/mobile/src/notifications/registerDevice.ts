import { Platform } from 'react-native';
import * as Notifications from 'expo-notifications';
import { saveDeviceRegistrationId } from '../auth/secureStore';
import { registerDevice as registerDeviceApi } from './api';

export type PushRegistrationOutcome = 'registered' | 'permission_denied' | 'unsupported';

/**
 * Requests OS push permission (if not already granted/denied), captures the device's push
 * token, and registers it with the backend (018/020 FR-001). Respects an explicit OS-level
 * denial (FR-002 scenario 3) — never re-prompts once the user has said no; the caller decides
 * whether to explain why push is unavailable.
 */
export async function registerForPushNotifications(): Promise<PushRegistrationOutcome> {
  if (Platform.OS !== 'ios' && Platform.OS !== 'android') return 'unsupported';

  const existing = await Notifications.getPermissionsAsync();
  let status = existing.status;
  if (status !== 'granted') {
    const requested = await Notifications.requestPermissionsAsync();
    status = requested.status;
  }
  if (status !== 'granted') return 'permission_denied';

  const tokenResponse = await Notifications.getDevicePushTokenAsync();
  const platform = Platform.OS as 'ios' | 'android';

  const registration = await registerDeviceApi(platform, tokenResponse.data);
  await saveDeviceRegistrationId(registration.id);
  return 'registered';
}
