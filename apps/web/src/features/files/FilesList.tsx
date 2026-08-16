import { Folders } from '@phosphor-icons/react';
import { useEffect, useRef, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { EmptyState } from '../../ui/EmptyState';
import { PageHeader } from '../../ui/PageHeader';
import { deleteFile, fetchDownloadUrl, fetchProjectFiles, uploadFile, type FileDto } from './api/filesClient';

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function FilesList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [files, setFiles] = useState<FileDto[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  async function reload(projectId: string) {
    setFiles(await fetchProjectFiles(projectId));
  }

  useEffect(() => {
    if (status === 'ready' && current) {
      reload(current.id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, current]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !current) return;
    await uploadFile(current.id, file);
    if (inputRef.current) inputRef.current.value = '';
    await reload(current.id);
  }

  async function handleDownload(fileId: string) {
    const url = await fetchDownloadUrl(fileId);
    window.open(url, '_blank', 'noopener,noreferrer');
  }

  async function handleDelete(fileId: string) {
    if (!current) return;
    await deleteFile(fileId);
    await reload(current.id);
  }

  if (status !== 'ready' || !current) {
    return (
      <section className="files-list">
        <PageHeader icon={Folders} title={t.filesListTitle} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="files-list">
      <PageHeader icon={Folders} title={t.filesListTitle} />
      <label className="files-upload-control">
        <span>{t.filesUploadLabel}</span>
        <input ref={inputRef} type="file" onChange={handleUpload} />
      </label>
      {files.length === 0 ? (
        <EmptyState icon={Folders} message={t.filesListEmpty} />
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th>{t.filesListTitle}</th>
                <th>{t.filesSizeColumn}</th>
                <th>{t.filesUploadedColumn}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {files.map((file) => (
                <tr key={file.id}>
                  <td>{file.original_filename}</td>
                  <td>{formatFileSize(file.size_bytes)}</td>
                  <td>{new Date(file.created_at).toLocaleDateString()}</td>
                  <td>
                    <div className="members-list-actions">
                      <button type="button" onClick={() => handleDownload(file.id)}>
                        {t.filesDownloadAction}
                      </button>
                      <button type="button" onClick={() => handleDelete(file.id)}>
                        {t.filesDeleteAction}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
