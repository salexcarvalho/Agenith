import { useLocalSearchParams } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { FlatList, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { AiAssistTrigger } from '../../../../../../../../../src/ai-assist/AiAssistTrigger';
import { ApiError, type ApiErrorKind } from '../../../../../../../../../src/api/client';
import { useApiResource } from '../../../../../../../../../src/api/useApiResource';
import { addIdeaComment, getIdea, getIdeaActivity, updateIdea, type IdeaActivityEvent } from '../../../../../../../../../src/ideas/api';
import { useAppTheme } from '../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../src/i18n/LocaleProvider';

export default function IdeaDetailScreen() {
  const { projectId, ideaId } = useLocalSearchParams<{ projectId: string; ideaId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const idea = useApiResource(() => getIdea(ideaId), [ideaId]);
  const activity = useApiResource(() => getIdeaActivity(ideaId), [ideaId]);

  const [editing, setEditing] = useState(false);
  const [description, setDescription] = useState('');
  const [editKind, setEditKind] = useState<ApiErrorKind | null>(null);
  const [comment, setComment] = useState('');

  // The loaded value is a real dependency of this effect, but re-seeding the draft on every
  // refetch would wipe an edit in progress — hence the `editing` guard. Leaving `editing` out of
  // the deps is what made the rule complain; with it, closing the editor resyncs from the server.
  const loadedDescription = idea.status === 'success' ? idea.data.description ?? '' : null;
  useEffect(() => {
    if (loadedDescription !== null && !editing) setDescription(loadedDescription);
  }, [loadedDescription, editing]);

  const saveEdit = async () => {
    setEditKind(null);
    try {
      await updateIdea(ideaId, { description });
      setEditing(false);
      idea.retry();
    } catch (err) {
      setEditKind(err instanceof ApiError ? err.kind : 'unknown');
    }
  };

  const submitComment = async () => {
    if (!comment.trim()) return;
    await addIdeaComment(ideaId, comment);
    setComment('');
    activity.retry();
  };

  const comments = activity.status === 'success' ? (activity.data.filter((e: IdeaActivityEvent) => e.type === 'comment' && !e.data.deleted_at)) : [];

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
      {idea.status === 'loading' && <LoadingState />}
      {idea.status === 'error' && <ErrorState kind={idea.kind} onRetry={idea.retry} />}
      {idea.status === 'success' && (
        <View>
          <Text testID="idea-title" style={{ fontSize: 22, color: tokens.colorTextPrimary }}>{idea.data.title}</Text>
          <Text style={{ color: tokens.colorTextSecondary, marginBottom: 12 }}>{idea.data.state}</Text>

          {!editing && (
            <>
              <Text testID="idea-description" style={{ color: tokens.colorTextPrimary, marginBottom: 12 }}>{idea.data.description}</Text>
              <TouchableOpacity testID="idea-edit-toggle" onPress={() => setEditing(true)}>
                <Text style={{ color: tokens.colorAccent }}>{t('editLabel')}</Text>
              </TouchableOpacity>
            </>
          )}

          {editing && (
            <View>
              <TextInput
                testID="idea-edit-description"
                value={description}
                onChangeText={setDescription}
                multiline
                style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginBottom: 12, minHeight: 80, color: tokens.colorTextPrimary }}
              />
              <AiAssistTrigger projectId={projectId} agentId="idea-analyst" skillId="analyze_idea" onAccept={setDescription} />
              {editKind === 'unauthorized' || editKind === 'not_found' ? (
                <Text testID="idea-edit-denied" style={{ color: tokens.colorError, marginVertical: 8 }}>
                  {t('ideaEditDenied')}
                </Text>
              ) : null}
              <TouchableOpacity testID="idea-edit-save" onPress={saveEdit}>
                <Text style={{ color: tokens.colorAccent }}>{t('saveLabel')}</Text>
              </TouchableOpacity>
            </View>
          )}

          <Text style={{ fontSize: 18, color: tokens.colorTextPrimary, marginTop: 20, marginBottom: 8 }}>{t('commentsTitle')}</Text>
          <FlatList
            testID="idea-comments-list"
            data={comments}
            keyExtractor={(e: IdeaActivityEvent) => String(e.data.comment_id)}
            ListEmptyComponent={<Text style={{ color: tokens.colorTextSecondary }}>{t('emptyComments')}</Text>}
            renderItem={({ item }: { item: IdeaActivityEvent }) => (
              <Text style={{ color: tokens.colorTextPrimary, marginBottom: 8 }}>{String(item.data.body)}</Text>
            )}
          />
          <TextInput
            testID="idea-comment-input"
            placeholder={t('addCommentPlaceholder')}
            value={comment}
            onChangeText={setComment}
            style={{ borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 8, padding: 12, marginTop: 8, color: tokens.colorTextPrimary }}
          />
          <TouchableOpacity testID="idea-comment-submit" onPress={submitComment}>
            <Text style={{ color: tokens.colorAccent }}>{t('postCommentLabel')}</Text>
          </TouchableOpacity>
        </View>
      )}
    </View>
  );
}
