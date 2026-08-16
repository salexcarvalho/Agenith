import { Link, useLocalSearchParams } from 'expo-router';
import React, { useState } from 'react';
import { Modal, ScrollView, Text, TouchableOpacity, View } from 'react-native';
import { useApiResource } from '../../../../../../../../../../src/api/useApiResource';
import { ApiError } from '../../../../../../../../../../src/api/client';
import { getBoard, listBoardTasks, moveTask, type Task } from '../../../../../../../../../../src/tasks/api';
import { lastPositionInColumn, rankBetween } from '../../../../../../../../../../src/tasks/ordering';
import { useAppTheme } from '../../../../../../../../../../src/theme/ThemeProvider';
import { ErrorState, LoadingState } from '../../../../../../../../../../src/ui/ResourceState';
import { useLocale } from '../../../../../../../../../../src/i18n/LocaleProvider';

export default function BoardScreen() {
  const { orgId, workspaceId, projectId, boardId } = useLocalSearchParams<{ orgId: string; workspaceId: string; projectId: string; boardId: string }>();
  const { tokens } = useAppTheme();
  const { t } = useLocale();
  const board = useApiResource(() => getBoard(boardId), [boardId]);
  const tasks = useApiResource(() => listBoardTasks(boardId), [boardId]);

  const [movingTask, setMovingTask] = useState<Task | null>(null);
  const [moveError, setMoveError] = useState<string | null>(null);

  const onPickColumn = async (columnId: string) => {
    if (!movingTask || tasks.status !== 'success') return;
    setMoveError(null);
    try {
      const last = lastPositionInColumn(tasks.data, columnId);
      await moveTask(movingTask.id, columnId, rankBetween(last, null));
      setMovingTask(null);
      tasks.retry();
    } catch (err) {
      if (err instanceof ApiError && err.code === 'wip_limit_exceeded') {
        setMoveError(t('wipLimitError'));
      } else if (err instanceof ApiError && err.code === 'stale_position') {
        setMoveError(t('stalePositionError'));
      } else {
        setMoveError(t('moveTaskError'));
      }
    }
  };

  if (board.status === 'loading' || tasks.status === 'loading') return <LoadingState />;
  if (board.status === 'error') return <ErrorState kind={board.kind} onRetry={board.retry} />;
  if (tasks.status === 'error') return <ErrorState kind={tasks.kind} onRetry={tasks.retry} />;
  if (board.status !== 'success' || tasks.status !== 'success') return null;

  return (
    <View style={{ flex: 1, backgroundColor: tokens.colorSurfacePrimary }}>
      <Text style={{ fontSize: 20, padding: 16, color: tokens.colorTextPrimary }}>{board.data.name}</Text>
      <ScrollView testID="board-columns">
        {board.data.columns.map((column) => (
          <View key={column.id} style={{ padding: 12 }}>
            <Text style={{ fontWeight: 'bold', color: tokens.colorTextPrimary }}>
              {column.name} {column.wip_limit != null ? `(WIP ${column.wip_limit})` : ''}
            </Text>
            {tasks.data.filter((t) => t.column_id === column.id).map((task) => (
              <Link
                key={task.id}
                href={{ pathname: '/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]/tasks/[taskId]', params: { orgId, workspaceId, projectId, boardId, taskId: task.id } }}
                asChild
              >
                <TouchableOpacity style={{ padding: 8, borderWidth: 1, borderColor: tokens.colorBorder, borderRadius: 6, marginTop: 8 }}>
                  <Text style={{ color: tokens.colorTextPrimary }}>{task.title}</Text>
                  <TouchableOpacity testID={`task-move-${task.id}`} onPress={() => setMovingTask(task)}>
                    <Text style={{ color: tokens.colorAccent, marginTop: 4 }}>{t('moveToLabel')}</Text>
                  </TouchableOpacity>
                </TouchableOpacity>
              </Link>
            ))}
          </View>
        ))}
      </ScrollView>

      <Modal visible={!!movingTask} transparent animationType="slide" testID="move-action-sheet">
        <View style={{ flex: 1, justifyContent: 'flex-end' }}>
          <View style={{ backgroundColor: tokens.colorSurfacePrimary, padding: 16 }}>
            <Text style={{ color: tokens.colorTextPrimary, marginBottom: 12 }}>{t('moveToLabel')} {movingTask?.title}</Text>
            {board.data.columns.map((column) => (
              <TouchableOpacity key={column.id} testID={`move-target-${column.id}`} onPress={() => onPickColumn(column.id)} style={{ paddingVertical: 8 }}>
                <Text style={{ color: tokens.colorAccent }}>{column.name}</Text>
              </TouchableOpacity>
            ))}
            {moveError && <Text testID="move-error" style={{ color: tokens.colorError, marginTop: 8 }}>{moveError}</Text>}
            <TouchableOpacity testID="move-cancel" onPress={() => setMovingTask(null)} style={{ marginTop: 12 }}>
              <Text style={{ color: tokens.colorTextSecondary }}>{t('cancelLabel')}</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </View>
  );
}
