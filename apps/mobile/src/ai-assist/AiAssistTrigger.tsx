import React, { useState } from 'react';
import { ActivityIndicator, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { useAppTheme } from '../theme/ThemeProvider';
import { useAiAssist } from './useAiAssist';
import { useLocale } from '../i18n/LocaleProvider';

interface AiAssistTriggerProps {
  projectId: string;
  agentId: string;
  skillId: string;
  /** Called only when the member explicitly accepts — never invoked automatically. */
  onAccept: (content: string) => void;
}

export function AiAssistTrigger({ projectId, agentId, skillId, onAccept }: AiAssistTriggerProps) {
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const { status, suggestion, request, decline } = useAiAssist(projectId, agentId, skillId);
  const [prompt, setPrompt] = useState('');

  return (
    <View testID="ai-assist-trigger" style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginVertical: 8 }}>
      {status !== 'suggested' && (
        <>
          <TextInput
            testID="ai-assist-prompt"
            placeholder={t('aiInstructionPlaceholder')}
            value={prompt}
            onChangeText={setPrompt}
            style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 6, padding: 8, marginBottom: 8, color: tokens.colorTextPrimary }}
          />
          <TouchableOpacity testID="ai-assist-request" onPress={() => request(prompt)} disabled={status === 'requesting'}>
            {status === 'requesting' ? <ActivityIndicator color={tokens.colorAccent} /> : <Text style={{ color: tokens.colorAccent }}>{t('aiDraftLabel')}</Text>}
          </TouchableOpacity>
          {status === 'failed' && (
            <Text testID="ai-assist-failed" style={{ color: tokens.colorError, marginTop: 8 }}>
              {t('aiUnavailable')}
            </Text>
          )}
        </>
      )}
      {status === 'suggested' && suggestion && (
        <View>
          <Text testID="ai-assist-suggestion" style={{ color: tokens.colorTextPrimary, marginBottom: 8 }}>
            {suggestion}
          </Text>
          <View style={{ flexDirection: 'row', gap: 12 }}>
            <TouchableOpacity testID="ai-assist-accept" onPress={() => onAccept(suggestion)}>
              <Text style={{ color: tokens.colorAccent }}>{t('acceptLabel')}</Text>
            </TouchableOpacity>
            <TouchableOpacity testID="ai-assist-decline" onPress={decline}>
              <Text style={{ color: tokens.colorTextSecondary }}>{t('declineLabel')}</Text>
            </TouchableOpacity>
          </View>
        </View>
      )}
    </View>
  );
}
