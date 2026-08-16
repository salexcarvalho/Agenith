import { Link, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { getProject } from '../../../../../../../../src/api/client';
import { useApiResource } from '../../../../../../../../src/api/useApiResource';
import { useLocale } from '../../../../../../../../src/i18n/LocaleProvider';
import { useAppTheme } from '../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../src/ui/ResourceState';

const SECTIONS = [
  { key: 'ideas', labelKey: 'navIdeas', path: 'ideas' },
  { key: 'boards', labelKey: 'navBoards', path: 'boards' },
  { key: 'approvals', labelKey: 'navApprovals', path: 'approvals' },
  { key: 'activity', labelKey: 'navActivity', path: 'activity' },
] as const;

export default function ProjectOverviewScreen() {
  const { orgId, workspaceId, projectId } = useLocalSearchParams<{ orgId: string; workspaceId: string; projectId: string }>();
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const resource = useApiResource(() => getProject(workspaceId, projectId), [workspaceId, projectId]);

  return (
    <View testID="project-overview" style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
      <Text style={{ fontSize: 18, color: tokens.colorTextSecondary, marginBottom: 8 }}>{t('projectOverviewTitle')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && resource.data && (
        <View>
          <Text testID="project-name" style={{ fontSize: 24, color: tokens.colorTextPrimary }}>
            {resource.data.name}
          </Text>
          <Text style={{ color: tokens.colorTextSecondary, marginTop: 4, marginBottom: 16 }}>{resource.data.visibility}</Text>

          {SECTIONS.map((section) => (
            <Link
              key={section.key}
              testID={`project-section-${section.key}`}
              href={{ pathname: `/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/${section.path}` as const, params: { orgId, workspaceId, projectId } }}
              asChild
            >
              <TouchableOpacity style={{ padding: 12, borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, marginBottom: 8 }}>
                <Text style={{ color: tokens.colorTextPrimary }}>{t(section.labelKey)}</Text>
              </TouchableOpacity>
            </Link>
          ))}
        </View>
      )}
      {resource.status === 'success' && !resource.data && <ErrorState kind="not_found" onRetry={resource.retry} />}
    </View>
  );
}
