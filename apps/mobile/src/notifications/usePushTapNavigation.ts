import { router } from 'expo-router';
import { useEffect } from 'react';
import * as Notifications from 'expo-notifications';
import { resolveDeepLinkPath, type PushDeepLink } from './deepLink';

/**
 * Wires a tapped push notification to in-app navigation (FR-010) — both the cold-start case
 * (app launched by tapping a notification) and the warm/background case (app already running).
 */
export function usePushTapNavigation(enabled: boolean) {
  useEffect(() => {
    if (!enabled) return;

    const navigate = (deepLink: PushDeepLink | undefined) => {
      if (!deepLink) return;
      router.push(resolveDeepLinkPath(deepLink));
    };

    Notifications.getLastNotificationResponseAsync().then((response) => {
      navigate(response?.notification.request.content.data?.deep_link as PushDeepLink | undefined);
    });

    const subscription = Notifications.addNotificationResponseReceivedListener((response) => {
      navigate(response.notification.request.content.data?.deep_link as PushDeepLink | undefined);
    });

    return () => subscription.remove();
  }, [enabled]);
}
