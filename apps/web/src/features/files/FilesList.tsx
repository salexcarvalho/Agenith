import { useEffect, useRef, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { deleteFile, fetchDownloadUrl, fetchProjectFiles, uploadFile, type FileDto } from './api/filesClient';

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
        <h1>{t.filesListTitle}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="files-list">
      <h1>{t.filesListTitle}</h1>
      <label className="files-upload-control">
        <span>{t.filesUploadLabel}</span>
        <input ref={inputRef} type="file" onChange={handleUpload} />
      </label>
      {files.length === 0 ? (
        <p className="state-empty">{t.filesListEmpty}</p>
      ) : (
        <ul>
          {files.map((file) => (
            <li key={file.id}>
              <span>{file.original_filename}</span>
              <button type="button" onClick={() => handleDownload(file.id)}>
                {t.filesDownloadAction}
              </button>
              <button type="button" onClick={() => handleDelete(file.id)}>
                {t.filesDeleteAction}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
