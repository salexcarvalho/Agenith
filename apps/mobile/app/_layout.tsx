import { Stack } from 'expo-router';
import React from 'react';
import { ActivityIndicator, View } from 'react-native';
import { AuthProvider, useAuth } from '../src/auth/AuthProvider';
import { LocaleProvider } from '../src/i18n/LocaleProvider';
import { usePushTapNavigation } from '../src/notifications/usePushTapNavigation';
import { usePreferencesSync } from '../src/preferences/usePreferencesSync';
import { ThemeProvider, useAppTheme } from '../src/theme/ThemeProvider';

function RootNavigator() {
  const { status } = useAuth();
  const { tokens } = useAppTheme();
  usePreferencesSync(status === 'signedIn');
  usePushTapNavigation(status === 'signedIn');

  if (status === 'loading') {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: tokens.colorSurfacePrimary }}>
        <ActivityIndicator color={tokens.colorAccent} />
      </View>
    );
  }

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Protected guard={status === 'signedIn'}>
        <Stack.Screen name="(tabs)" />
      </Stack.Protected>
      <Stack.Protected guard={status === 'signedOut'}>
        <Stack.Screen name="(auth)" />
      </Stack.Protected>
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <LocaleProvider>
      <ThemeProvider>
        <AuthProvider>
          <RootNavigator />
        </AuthProvider>
      </ThemeProvider>
    </LocaleProvider>
  );
}
