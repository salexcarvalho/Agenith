import { Brain } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
import {
  deleteMemoryRecord,
  fetchMemoryFrom,
  fetchProjectMemory,
  listGrants,
  type GrantDto,
  type MemoryRecordDto,
} from './api/agentsClient';

interface MemoryRecordsListProps {
  projectId: string;
}

/** Lists a Project's own memory records with a delete action per row (feature 026, closing
 * the DELETE /projects/{id}/memory/{record_id} gap), plus a "review memory from…" sub-section
 * that lets the viewer inspect records made available through an active inbound grant (GET
 * /projects/{id}/memory/from/{source_project_id}) — distinct from the project's own list. */
export function MemoryRecordsList({ projectId }: MemoryRecordsListProps) {
  const { t } = useLocaleContext();
  const [records, setRecords] = useState<MemoryRecordDto[]>([]);
  const [inboundGrants, setInboundGrants] = useState<GrantDto[]>([]);
  const [selectedSource, setSelectedSource] = useState('');
  const [sourceRecords, setSourceRecords] = useState<MemoryRecordDto[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    fetchProjectMemory(projectId).then(setRecords).catch(() => setRecords([]));
    listGrants(projectId)
      .then((grants) => setInboundGrants(grants.filter((g) => g.target_project_id === projectId && !g.revoked_at)))
      .catch(() => setInboundGrants([]));
  };

  useEffect(refresh, [projectId]);

  async function handleDelete(recordId: string) {
    setError(null);
    try {
      await deleteMemoryRecord(projectId, recordId);
      refresh();
    } catch {
      setError(t.errorGeneric);
    }
  }

  async function handleReviewSource(sourceProjectId: string) {
    setSelectedSource(sourceProjectId);
    setError(null);
    try {
      setSourceRecords(await fetchMemoryFrom(projectId, sourceProjectId));
    } catch {
      setError(t.errorGeneric);
      setSourceRecords(null);
    }
  }

  return (
    <section className="agents-memory-records">
      <h2>{t.agentsMemoryRecordsTitle}</h2>
      {error && <p role="alert">{error}</p>}
      <DataTable
        caption={t.agentsMemoryRecordsTitle}
        columns={[{ key: 'content', header: t.agentsMemoryContentColumn }]}
        rows={records}
        rowKey={(record) => record.id}
        empty={{ icon: Brain, message: t.agentsMemoryRecordsEmpty }}
        rowActions={(record) => (
          <Button variant="danger" onClick={() => handleDelete(record.id)}>
            {t.commentDeleteAction}
          </Button>
        )}
      />

      {inboundGrants.length > 0 && (
        <div className="agents-memory-cross-project">
          <h3>{t.agentsMemoryReviewFromTitle}</h3>
          <ul>
            {inboundGrants.map((grant) => (
              <li key={grant.id}>
                <span>{grant.source_project_id}</span>
                <Button variant="secondary" onClick={() => handleReviewSource(grant.source_project_id)}>
                  {t.agentsMemoryReviewAction}
                </Button>
              </li>
            ))}
          </ul>
          {selectedSource && sourceRecords && (
            <div>
              <h4>{t.agentsMemoryReviewFromTitle}: {selectedSource}</h4>
              {sourceRecords.length === 0 ? (
                <p className="state-empty">{t.agentsMemoryRecordsEmpty}</p>
              ) : (
                <ul>
                  {sourceRecords.map((record) => <li key={record.id}>{record.content}</li>)}
                </ul>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
