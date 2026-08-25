import { useLocalSearchParams } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { FlatList, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { AiAssistTrigger } from '../../../../../../../../../../../src/ai-assist/AiAssistTrigger';
import { ApiError, type ApiErrorKind } from '../../../../../../../../../../../src/api/client';
import { useApiResource } from '../../../../../../../../../../../src/api/useApiResource';
import { addTaskComment, getTask, getTaskActivity, updateTask, type TaskActivityEvent } from '../../../../../../../../../../../src/tasks/api';
import { useAppTheme } from '../../../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../../../src/i18n/LocaleProvider';

export default function TaskDetailScreen() {
  const { projectId, taskId } = useLocalSearchParams<{ projectId: string; taskId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const task = useApiResource(() => getTask(taskId), [taskId]);
  const activity = useApiResource(() => getTaskActivity(taskId), [taskId]);

  const [editing, setEditing] = useState(false);
  const [description, setDescription] = useState('');
  const [editKind, setEditKind] = useState<ApiErrorKind | null>(null);
  const [comment, setComment] = useState('');

  // The loaded value is a real dependency of this effect, but re-seeding the draft on every
  // refetch would wipe an edit in progress — hence the `editing` guard. Leaving `editing` out of
  // the deps is what made the rule complain; with it, closing the editor resyncs from the server.
  const loadedDescription = task.status === 'success' ? task.data.description ?? '' : null;
  useEffect(() => {
    if (loadedDescription !== null && !editing) setDescription(loadedDescription);
  }, [loadedDescription, editing]);

  const saveEdit = async () => {
    setEditKind(null);
    try {
      await updateTask(taskId, { description });
      setEditing(false);
      task.retry();
    } catch (err) {
      setEditKind(err instanceof ApiError ? err.kind : 'unknown');
    }
  };

  const submitComment = async () => {
    if (!comment.trim()) return;
    await addTaskComment(taskId, comment);
    setComment('');
    activity.retry();
  };

  if (task.status === 'loading') return <LoadingState />;
  if (task.status === 'error') return <ErrorState kind={task.kind} onRetry={task.retry} />;
  if (task.status !== 'success') return null;

  const events = activity.status === 'success' ? activity.data : [];
  const checklist = events.filter((e: TaskActivityEvent) => e.type === 'checklist');
  const comments = events.filter((e: TaskActivityEvent) => e.type === 'comment' && !e.data.deleted_at);
  const dependencies = events.filter((e: TaskActivityEvent) => e.type === 'dependency');

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
      <Text testID="task-title" style={{ fontSize: 22, color: tokens.colorTextPrimary }}>{task.data.title}</Text>
      <Text style={{ color: tokens.colorTextSecondary, marginBottom: 12 }}>{task.data.priority ?? t('noPriority')}</Text>

      {!editing && (
        <>
          <Text testID="task-description" style={{ color: tokens.colorTextPrimary, marginBottom: 12 }}>{task.data.description}</Text>
          <TouchableOpacity testID="task-edit-toggle" onPress={() => setEditing(true)}>
            <Text style={{ color: tokens.colorAccent }}>{t('editLabel')}</Text>
          </TouchableOpacity>
        </>
      )}

      {editing && (
        <View>
          <TextInput
            testID="task-edit-description"
            value={description}
            onChangeText={setDescription}
            multiline
            style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, minHeight: 80, color: tokens.colorTextPrimary }}
          />
          <AiAssistTrigger projectId={projectId} agentId="task-writing-assistant" skillId="draft_task" onAccept={setDescription} />
          {editKind && (
            <Text testID="task-edit-denied" style={{ color: tokens.colorError, marginVertical: 8 }}>
              {t('taskEditDenied')}
            </Text>
          )}
          <TouchableOpacity testID="task-edit-save" onPress={saveEdit}>
            <Text style={{ color: tokens.colorAccent }}>{t('saveLabel')}</Text>
          </TouchableOpacity>
        </View>
      )}

      <Text testID="task-checklist-heading" style={{ fontSize: 16, color: tokens.colorTextPrimary, marginTop: 16 }}>{t('checklistTitle')} ({checklist.length})</Text>
      <Text testID="task-dependencies-heading" style={{ fontSize: 16, color: tokens.colorTextPrimary, marginTop: 8 }}>{t('dependenciesTitle')} ({dependencies.length})</Text>

      <Text style={{ fontSize: 18, color: tokens.colorTextPrimary, marginTop: 20, marginBottom: 8 }}>{t('commentsTitle')}</Text>
      <FlatList
        testID="task-comments-list"
        data={comments}
        keyExtractor={(e: TaskActivityEvent) => String(e.data.comment_id)}
        ListEmptyComponent={<Text style={{ color: tokens.colorTextSecondary }}>{t('emptyComments')}</Text>}
        renderItem={({ item }: { item: TaskActivityEvent }) => (
          <Text style={{ color: tokens.colorTextPrimary, marginBottom: 8 }}>{String(item.data.body)}</Text>
        )}
      />
      <TextInput
        testID="task-comment-input"
        placeholder={t('addCommentPlaceholder')}
        value={comment}
        onChangeText={setComment}
        style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginTop: 8, color: tokens.colorTextPrimary }}
      />
      <TouchableOpacity testID="task-comment-submit" onPress={submitComment}>
        <Text style={{ color: tokens.colorAccent }}>{t('postCommentLabel')}</Text>
      </TouchableOpacity>
    </View>
  );
}
