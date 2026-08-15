import { Link, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, TouchableOpacity, View } from 'react-native';
import { listWorkspaceProjects } from '../../../../../../../src/api/client';
import { useApiResource } from '../../../../../../../src/api/useApiResource';
import { useLocale } from '../../../../../../../src/i18n/LocaleProvider';
import { useAppTheme } from '../../../../../../../src/theme/ThemeProvider';
import { EmptyState, ErrorState, LoadingState } from '../../../../../../../src/ui/ResourceState';

export default function ProjectsScreen() {
  const { orgId, workspaceId } = useLocalSearchParams<{ orgId: string; workspaceId: string }>();
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const resource = useApiResource(() => listWorkspaceProjects(workspaceId), [workspaceId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{t('navProjects')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && resource.data.length === 0 && <EmptyState messageKey="emptyProjects" />}
      {resource.status === 'success' && resource.data.length > 0 && (
        <FlatList
          testID="projects-list"
          data={resource.data}
          keyExtractor={(project) => project.id}
          renderItem={({ item }) => (
            <Link
              href={{
                pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]',
                params: { orgId, workspaceId, projectId: item.id },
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
