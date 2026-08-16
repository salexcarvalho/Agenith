import { useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, View } from 'react-native';
import { getProjectActivitySummary, type ActivityItem } from '../../../../../../../../../src/activity/api';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

export default function ActivitySummaryScreen() {
  const { projectId } = useLocalSearchParams<{ projectId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const resource = useApiResource(() => getProjectActivitySummary(projectId), [projectId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{t('navActivity')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && (
        <FlatList
          testID="activity-list"
          data={resource.data}
          keyExtractor={(item: ActivityItem, index) => `${item.source}-${item.entityId}-${item.type}-${index}`}
          ListEmptyComponent={<Text style={{ padding: 16, color: tokens.colorTextSecondary }}>{t('emptyActivity')}</Text>}
          renderItem={({ item }: { item: ActivityItem }) => (
            <View style={{ padding: 12, borderBottomWidth: 1, borderBottomColor: tokens.colorBorder }}>
              <Text style={{ color: tokens.colorTextPrimary }}>{item.entityTitle}</Text>
              <Text style={{ color: tokens.colorTextSecondary, fontSize: 12 }}>{item.source} · {item.type}</Text>
            </View>
          )}
        />
      )}
    </View>
  );
}
