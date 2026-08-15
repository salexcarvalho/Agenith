let permissionStatus: 'granted' | 'denied' | 'undetermined' = 'undetermined';
let devicePushToken = 'fake-push-token';

export function __setPermissionStatus(status: 'granted' | 'denied' | 'undetermined') {
  permissionStatus = status;
}

export function __setDevicePushToken(token: string) {
  devicePushToken = token;
}

export async function getPermissionsAsync() {
  return { status: permissionStatus };
}

export async function requestPermissionsAsync() {
  if (permissionStatus === 'undetermined') permissionStatus = 'granted';
  return { status: permissionStatus };
}

export async function getDevicePushTokenAsync() {
  return { data: devicePushToken };
}

export async function getLastNotificationResponseAsync() {
  return null;
}

export function addNotificationResponseReceivedListener() {
  return { remove: () => {} };
}
