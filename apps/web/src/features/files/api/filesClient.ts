export interface FileDto {
  id: string;
  original_filename: string;
  size_bytes: number;
  content_type: string;
  uploaded_by: string;
  created_at: string;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Files request failed: ${response.statusText}`);
  }
  return response.json();
}

export async function fetchProjectFiles(projectId: string): Promise<FileDto[]> {
  const response = await fetch(`/projects/${projectId}/files`, { credentials: 'include' });
  const body = await handle<{ files: FileDto[] }>(response);
  return body.files;
}

export async function uploadFile(projectId: string, file: File): Promise<FileDto> {
  const uploadRequest = await handle<{ file_id: string; upload_url: string; expires_in: number }>(
    await fetch(`/projects/${projectId}/files/upload-url`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        filename: file.name,
        content_type: file.type || 'application/octet-stream',
        size_bytes: file.size,
      }),
    }),
  );

  await fetch(uploadRequest.upload_url, { method: 'PUT', body: file });

  return handle<FileDto>(
    await fetch(`/files/${uploadRequest.file_id}/confirm-upload`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ actual_size_bytes: file.size }),
    }),
  );
}

export async function fetchDownloadUrl(fileId: string): Promise<string> {
  const body = await handle<{ download_url: string; expires_in: number }>(
    await fetch(`/files/${fileId}/download-url`, { credentials: 'include' }),
  );
  return body.download_url;
}

export async function deleteFile(fileId: string): Promise<void> {
  const response = await fetch(`/files/${fileId}`, { method: 'DELETE', credentials: 'include' });
  if (!response.ok) {
    throw new Error(`Delete file failed: ${response.statusText}`);
  }
}
