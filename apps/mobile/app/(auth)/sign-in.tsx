import React, { useState } from 'react';
import { ActivityIndicator, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { useAuth } from '../../src/auth/AuthProvider';
import { ApiError } from '../../src/api/client';
import { useLocale } from '../../src/i18n/LocaleProvider';
import { useAppTheme } from '../../src/theme/ThemeProvider';

export default function SignInScreen() {
  const { signIn } = useAuth();
  const { t } = useLocale();
  const { tokens } = useAppTheme();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      await signIn(email, password);
    } catch (err) {
      // Same generic message regardless of whether the email exists (non-enumeration, matches
      // 002's own backend behavior) — mobile does not reinterpret the 401 into anything specific.
      setError(err instanceof ApiError ? t('errorInvalidCredentials') : t('errorGeneric'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View style={{ flex: 1, justifyContent: 'center', padding: 24, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 24, marginBottom: 24, color: tokens.colorTextPrimary }}>{t('loginTitle')}</Text>
      <TextInput
        testID="sign-in-email"
        placeholder={t('registerEmailLabel')}
        autoCapitalize="none"
        keyboardType="email-address"
        value={email}
        onChangeText={setEmail}
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, color: tokens.colorTextPrimary }}
      />
      <TextInput
        testID="sign-in-password"
        placeholder={t('registerPasswordLabel')}
        secureTextEntry
        value={password}
        onChangeText={setPassword}
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, color: tokens.colorTextPrimary }}
      />
      {error && (
        <Text testID="sign-in-error" style={{ color: tokens.colorError, marginBottom: 12 }}>
          {error}
        </Text>
      )}
      <TouchableOpacity testID="sign-in-submit" onPress={onSubmit} disabled={submitting}>
        {submitting ? <ActivityIndicator color={tokens.colorAccent} /> : <Text style={{ color: tokens.colorAccent }}>{t('loginSubmit')}</Text>}
      </TouchableOpacity>
    </View>
  );
}
