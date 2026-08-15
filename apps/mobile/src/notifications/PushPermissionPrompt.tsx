import React, { useState } from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { useLocale } from '../i18n/LocaleProvider';
import { useAppTheme } from '../theme/ThemeProvider';
import { registerForPushNotifications, type PushRegistrationOutcome } from './registerDevice';

/**
 * Shown once after sign-in (018's own screens embed it where appropriate) to offer push
 * registration — themed/localized per 018's system (FR-002 scenarios 1/3, T046).
 */
export function PushPermissionPrompt() {
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const [outcome, setOutcome] = useState<PushRegistrationOutcome | null>(null);
  const [dismissed, setDismissed] = useState(false);

  if (dismissed || outcome === 'registered' || outcome === 'unsupported') return null;

  return (
    <View testID="push-permission-prompt" style={{ padding: 16, borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, margin: 16 }}>
      <Text style={{ color: tokens.colorTextPrimary, fontWeight: 'bold', marginBottom: 4 }}>{t('pushPermissionTitle')}</Text>
      <Text style={{ color: tokens.colorTextSecondary, marginBottom: 12 }}>{t('pushPermissionBody')}</Text>
      {outcome === 'permission_denied' && (
        <Text testID="push-permission-denied" style={{ color: tokens.colorError, marginBottom: 12 }}>
          {t('pushPermissionDenied')}
        </Text>
      )}
      <View style={{ flexDirection: 'row', gap: 12 }}>
        <TouchableOpacity testID="push-permission-enable" onPress={() => registerForPushNotifications().then(setOutcome)}>
          <Text style={{ color: tokens.colorAccent }}>{t('pushPermissionEnable')}</Text>
        </TouchableOpacity>
        <TouchableOpacity testID="push-permission-dismiss" onPress={() => setDismissed(true)}>
          <Text style={{ color: tokens.colorTextSecondary }}>{t('pushPermissionDismiss')}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}
