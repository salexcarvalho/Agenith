import React from 'react';
import { ActivityIndicator, Text, TouchableOpacity, View } from 'react-native';
import type { ApiErrorKind } from '../api/client';
import { useLocale } from '../i18n/LocaleProvider';
import { useAppTheme } from '../theme/ThemeProvider';

const ERROR_KEY_BY_KIND: Record<ApiErrorKind, 'errorNotFound' | 'errorServerError' | 'errorOffline' | 'errorGeneric'> = {
  not_found: 'errorNotFound',
  server_error: 'errorServerError',
  network_error: 'errorOffline',
  unauthorized: 'errorGeneric',
  conflict: 'errorGeneric',
  unknown: 'errorGeneric',
};

export function LoadingState() {
  const { tokens } = useAppTheme();
  return (
    <View testID="resource-loading" style={{ padding: 24, alignItems: 'center' }}>
      <ActivityIndicator color={tokens.colorAccent} />
    </View>
  );
}

export function ErrorState({ kind, onRetry }: { kind: ApiErrorKind; onRetry: () => void }) {
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  return (
    <View testID={`resource-error-${kind}`} style={{ padding: 24, alignItems: 'center' }}>
      <Text style={{ color: tokens.colorError, marginBottom: 12 }}>{t(ERROR_KEY_BY_KIND[kind])}</Text>
      <TouchableOpacity testID="resource-retry" onPress={onRetry}>
        <Text style={{ color: tokens.colorAccent }}>{t('retryLabel')}</Text>
      </TouchableOpacity>
    </View>
  );
}

export function EmptyState({ messageKey }: { messageKey: 'emptyOrganizations' | 'emptyWorkspaces' | 'emptyProjects' }) {
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  return (
    <View testID="resource-empty" style={{ padding: 24, alignItems: 'center' }}>
      <Text style={{ color: tokens.colorTextSecondary }}>{t(messageKey)}</Text>
    </View>
  );
}
