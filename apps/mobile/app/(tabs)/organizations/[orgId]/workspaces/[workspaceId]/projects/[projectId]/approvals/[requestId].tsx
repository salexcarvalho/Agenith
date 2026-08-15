import { useLocalSearchParams } from 'expo-router';
import React from 'react';
import { FlatList, Text, View } from 'react-native';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { getApprovalRequest, type ApprovalDecision } from '../../../../../../../../../src/approvals/api';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';

export default function ApprovalRequestDetailScreen() {
  const { projectId, requestId } = useLocalSearchParams<{ projectId: string; requestId: string }>();
  const { tokens } = useAppTheme();
  const resource = useApiResource(() => getApprovalRequest(projectId, requestId), [projectId, requestId]);

  if (resource.status === 'loading') return <LoadingState />;
  if (resource.status === 'error') return <ErrorState kind={resource.kind} onRetry={resource.retry} />;
  if (resource.status !== 'success') return null;

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
      <Text testID="approval-status" style={{ fontSize: 20, color: tokens.colorTextPrimary }}>{resource.data.status}</Text>
      <Text style={{ color: tokens.colorTextSecondary, marginBottom: 12 }}>{resource.data.risk_class}</Text>
      <FlatList
        testID="approval-decisions-list"
        data={resource.data.decisions}
        keyExtractor={(d: ApprovalDecision, i) => `${d.approver_id}-${i}`}
        renderItem={({ item }: { item: ApprovalDecision }) => (
          <View style={{ marginBottom: 8 }}>
            <Text testID="approval-decision-outcome" style={{ color: tokens.colorTextPrimary }}>{item.decision}</Text>
            <Text testID="approval-decision-rationale" style={{ color: tokens.colorTextSecondary }}>{item.rationale}</Text>
          </View>
        )}
      />
    </View>
  );
}
