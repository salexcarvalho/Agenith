import { Link } from 'expo-router';
import React from 'react';
import { FlatList, Text, TouchableOpacity, View } from 'react-native';
import { useAuth } from '../../../src/auth/AuthProvider';
import { listOrganizations } from '../../../src/api/client';
import { useApiResource } from '../../../src/api/useApiResource';
import { useLocale } from '../../../src/i18n/LocaleProvider';
import { PushPermissionPrompt } from '../../../src/notifications/PushPermissionPrompt';
import { useAppTheme } from '../../../src/theme/ThemeProvider';
import { EmptyState, ErrorState, LoadingState } from '../../../src/ui/ResourceState';

export default function OrganizationsScreen() {
  const { signOut } = useAuth();
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const resource = useApiResource(listOrganizations, []);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16 }}>
        <Text style={{ fontSize: 20, color: tokens.colorTextPrimary }}>{t('navOrganizations')}</Text>
        <TouchableOpacity testID="sign-out" onPress={() => signOut()}>
          <Text style={{ color: tokens.colorAccent }}>{t('logoutSubmit')}</Text>
        </TouchableOpacity>
      </View>

      <PushPermissionPrompt />

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && resource.data.length === 0 && <EmptyState messageKey="emptyOrganizations" />}
      {resource.status === 'success' && resource.data.length > 0 && (
        <FlatList
          testID="organizations-list"
          data={resource.data}
          keyExtractor={(org) => org.id}
          renderItem={({ item }) => (
            <Link href={{ pathname: '/organizations/[orgId]/workspaces', params: { orgId: item.id } }} asChild>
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
