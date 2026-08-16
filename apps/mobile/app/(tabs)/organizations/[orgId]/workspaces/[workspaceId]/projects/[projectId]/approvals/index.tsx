import { useLocalSearchParams } from 'expo-router';
import React, { useState } from 'react';
import { FlatList, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { ApiError } from '../../../../../../../../../src/api/client';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { decideApprovalRequest, listPendingApprovals, type ApprovalRequestSummary } from '../../../../../../../../../src/approvals/api';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

function DecisionRow({ projectId, request, onDecided }: { projectId: string; request: ApprovalRequestSummary; onDecided: () => void }) {
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const [rationale, setRationale] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const decide = async (decision: 'approve' | 'reject') => {
    setSubmitting(true);
    setError(null);
    try {
      await decideApprovalRequest(projectId, request.id, decision, rationale);
      onDecided();
    } catch (err) {
      if (err instanceof ApiError && err.code === 'self_approval_rejected') {
        setError(t('approvalSelfDenied'));
      } else if (err instanceof ApiError && err.code === 'rationale_required') {
        setError(t('rationaleRequired'));
      } else {
        setError(t('approvalDecisionError'));
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View testID={`approval-row-${request.id}`} style={{ padding: 16, borderBottomWidth: 1, borderBottomColor: tokens.colorBorder }}>
      <Text style={{ color: tokens.colorTextPrimary }}>{request.risk_class}</Text>
      <TextInput
        testID={`approval-rationale-${request.id}`}
        placeholder={t('rationalePlaceholder')}
        value={rationale}
        onChangeText={setRationale}
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 6, padding: 8, marginVertical: 8, color: tokens.colorTextPrimary }}
      />
      {error && <Text testID={`approval-error-${request.id}`} style={{ color: tokens.colorError, marginBottom: 8 }}>{error}</Text>}
      <View style={{ flexDirection: 'row', gap: 12 }}>
        <TouchableOpacity testID={`approval-approve-${request.id}`} onPress={() => decide('approve')} disabled={submitting}>
          <Text style={{ color: tokens.colorAccent }}>{t('approveLabel')}</Text>
        </TouchableOpacity>
        <TouchableOpacity testID={`approval-reject-${request.id}`} onPress={() => decide('reject')} disabled={submitting}>
          <Text style={{ color: tokens.colorError }}>{t('rejectLabel')}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

export default function ApprovalsInboxScreen() {
  const { projectId } = useLocalSearchParams<{ projectId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const resource = useApiResource(() => listPendingApprovals(projectId), [projectId]);

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{t('approvalInboxTitle')}</Text>

      {resource.status === 'loading' && <LoadingState />}
      {resource.status === 'error' && <ErrorState kind={resource.kind} onRetry={resource.retry} />}
      {resource.status === 'success' && (
        <FlatList
          testID="approvals-inbox-list"
          data={resource.data}
          keyExtractor={(r) => r.id}
          ListEmptyComponent={<Text style={{ padding: 16, color: tokens.colorTextSecondary }}>{t('emptyApprovals')}</Text>}
          renderItem={({ item }) => <DecisionRow projectId={projectId} request={item} onDecided={resource.retry} />}
        />
      )}
    </View>
  );
}
