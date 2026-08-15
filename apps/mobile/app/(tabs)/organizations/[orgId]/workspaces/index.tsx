import { Link, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, TouchableOpacity, View } from 'react-native';
import { listWorkspaces } from '../../../../../src/api/client';
import { useApiResource } from '../../../../../src/api/useApiResource';
import { useLocale } from '../../../../../src/i18n/LocaleProvider';
import { useAppTheme } from '../../../../../src/theme/ThemeProvider';
import { EmptyState, ErrorState, LoadingState } from '../../../../../src/ui/ResourceState';

export default function WorkspacesScreen() {
  const { orgId } = useLocalSearchParams<{ orgId: string }>();
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const resource = useApiResource(() => listWorkspaces(orgId), [orgId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{t('navWorkspaces')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && resource.data.length === 0 && <EmptyState messageKey="emptyWorkspaces" />}
      {resource.status === 'success' && resource.data.length > 0 && (
        <FlatList
          testID="workspaces-list"
          data={resource.data}
          keyExtractor={(ws) => ws.id}
          renderItem={({ item }) => (
            <Link
              href={{
                pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects',
                params: { orgId, workspaceId: item.id },
              }}
              asChild
            >
              <TouchableOpacity style={{ padding: 16, borderBottomWidth: 1, borderBottomColor: tokens.colorBorder }}>
                <Text style={{ color: tokens.colorTextPrimary }}>{item.name}</Text>
              </TouchableOpacity>
            </Link>
          )}
        />
      )}
    </View>
  );
}
