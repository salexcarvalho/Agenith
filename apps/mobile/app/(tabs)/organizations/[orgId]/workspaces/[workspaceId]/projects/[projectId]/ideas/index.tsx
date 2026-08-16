import { Link, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, TouchableOpacity, View } from 'react-native';
import { listIdeas } from '../../../../../../../../../src/ideas/api';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

export default function IdeasListScreen() {
  const { orgId, workspaceId, projectId } = useLocalSearchParams<{ orgId: string; workspaceId: string; projectId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const resource = useApiResource(() => listIdeas(projectId), [projectId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16 }}>
        <Text style={{ fontSize: 20, color: tokens.colorTextPrimary }}>{t('navIdeas')}</Text>
        <Link
          testID="new-idea-link"
          href={{ pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/new', params: { orgId, workspaceId, projectId } }}
          asChild
        >
          <TouchableOpacity>
            <Text style={{ color: tokens.colorAccent }}>{t('newLabel')}</Text>
          </TouchableOpacity>
        </Link>
      </View>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && (
        <FlatList
          testID="ideas-list"
          data={resource.data}
          keyExtractor={(idea) => idea.id}
          ListEmptyComponent={<Text style={{ padding: 16, color: tokens.colorTextSecondary }}>{t('emptyIdeas')}</Text>}
          renderItem={({ item }) => (
            <Link
              href={{ pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/ideas/[ideaId]', params: { orgId, workspaceId, projectId, ideaId: item.id } }}
              asChild
            >
              <TouchableOpacity style={{ padding: 16, borderBottomWidth: 1, borderBottomColor: tokens.colorBorder }}>
                <Text style={{ color: tokens.colorTextPrimary }}>{item.title}</Text>
                <Text style={{ color: tokens.colorTextSecondary, fontSize: 12 }}>{item.state}</Text>
              </TouchableOpacity>
            </Link>
          )}
        />
      )}
    </View>
  );
}
