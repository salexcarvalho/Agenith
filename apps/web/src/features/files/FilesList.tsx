import { Folders, DownloadSimple, Trash } from '@phosphor-icons/react';
import { useEffect, useRef, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import type { Column } from '../../ui/DataTable';
import { IconButton } from '../../ui/IconButton';
import { ListPage } from '../../ui/ListPage';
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function reload(projectId: string) {
    setLoading(true);
    try {
      setFiles(await fetchProjectFiles(projectId));
      setError(null);
    } catch {
      setError(t.errorGeneric);
    } finally {
      setLoading(false);
    }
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

  const columns: Column<FileDto>[] = [
    { key: 'original_filename', header: t.filesListTitle },
    { key: 'size_bytes', header: t.filesSizeColumn, render: (file) => formatFileSize(file.size_bytes) },
    {
      key: 'created_at',
      header: t.filesUploadedColumn,
      render: (file) => new Date(file.created_at).toLocaleDateString(),
    },
  ];

  return (
    <ListPage
      className="files-list"
      icon={Folders}
      title={t.filesListTitle}
      loading={status === 'loading' || (status === 'ready' && loading)}
      error={error}
      actions={
        status === 'ready' && current ? (
          <label className="files-upload-control">
            <span>{t.filesUploadLabel}</span>
            <input ref={inputRef} type="file" onChange={handleUpload} />
          </label>
        ) : undefined
      }
      columns={columns}
      rows={files}
      rowKey={(file) => file.id}
      empty={{
        icon: Folders,
        message: status === 'ready' && current ? t.filesListEmpty : t.shellNoProjectContext,
      }}
      rowActions={(file) => (
        <>
          <IconButton
            icon={DownloadSimple}
            label={t.filesDownloadAction}
            onClick={() => handleDownload(file.id)}
          />
          <IconButton icon={Trash} label={t.filesDeleteAction} danger onClick={() => handleDelete(file.id)} />
        </>
      )}
    />
  );
}
