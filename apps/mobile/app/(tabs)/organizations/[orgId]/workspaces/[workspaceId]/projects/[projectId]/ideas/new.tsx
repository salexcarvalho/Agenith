import { router, useLocalSearchParams } from 'expo-router';
import React, { useState } from 'react';
import { ActivityIndicator, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { AiAssistTrigger } from '../../../../../../../../../src/ai-assist/AiAssistTrigger';
import { ApiError, type ApiErrorKind } from '../../../../../../../../../src/api/client';
import { createIdea } from '../../../../../../../../../src/ideas/api';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

export default function NewIdeaScreen() {
  const { projectId } = useLocalSearchParams<{ projectId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errorKind, setErrorKind] = useState<ApiErrorKind | null>(null);

  const onSubmit = async () => {
    setSubmitting(true);
    setErrorKind(null);
    try {
      await createIdea(projectId, title, description || undefined);
      router.back();
    } catch (err) {
      setErrorKind(err instanceof ApiError ? err.kind : 'unknown');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
      <Text style={{ fontSize: 20, color: tokens.colorTextPrimary, marginBottom: 16 }}>{t('newIdeaTitle')}</Text>
      <TextInput
        testID="idea-title-input"
        placeholder={t('titleLabel')}
        value={title}
        onChangeText={setTitle}
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, color: tokens.colorTextPrimary }}
      />
      <TextInput
        testID="idea-description-input"
        placeholder={t('descriptionLabel')}
        value={description}
        onChangeText={setDescription}
        multiline
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, minHeight: 80, color: tokens.colorTextPrimary }}
      />
      <AiAssistTrigger projectId={projectId} agentId="idea-analyst" skillId="analyze_idea" onAccept={setDescription} />
      {errorKind === 'unauthorized' || errorKind === 'not_found' ? (
        <Text testID="idea-create-denied" style={{ color: tokens.colorError, marginBottom: 12 }}>
          {t('ideaCreateDenied')}
        </Text>
      ) : errorKind ? (
        <Text testID="idea-create-error" style={{ color: tokens.colorError, marginBottom: 12 }}>
          {t('errorGeneric')}
        </Text>
      ) : null}
      <TouchableOpacity testID="idea-create-submit" onPress={onSubmit} disabled={submitting || !title}>
        {submitting ? <ActivityIndicator color={tokens.colorAccent} /> : <Text style={{ color: tokens.colorAccent }}>{t('createLabel')}</Text>}
      </TouchableOpacity>
    </View>
  );
}
