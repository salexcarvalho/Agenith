import { Link, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, TouchableOpacity, View } from 'react-native';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { listProjectBoards } from '../../../../../../../../../src/tasks/api';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

export default function BoardsListScreen() {
  const { orgId, workspaceId, projectId } = useLocalSearchParams<{ orgId: string; workspaceId: string; projectId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const resource = useApiResource(() => listProjectBoards(projectId), [projectId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{t('navBoards')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && (
        <FlatList
          testID="boards-list"
          data={resource.data}
          keyExtractor={(board) => board.id}
          ListEmptyComponent={<Text style={{ padding: 16, color: tokens.colorTextSecondary }}>{t('emptyBoards')}</Text>}
          renderItem={({ item }) => (
            <Link
              href={{ pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]', params: { orgId, workspaceId, projectId, boardId: item.id } }}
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
