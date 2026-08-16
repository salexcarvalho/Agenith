import type { FileDto } from '../../src/features/files/api/filesClient';

interface MockFilesState {
  files: FileDto[];
}

export function mockFilesFetch(projectId = 'p1'): MockFilesState {
  const state: MockFilesState = { files: [] };
  let counter = 0;

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(
        JSON.stringify([{ id: projectId, name: 'P1', workspace_id: 'w1', visibility: 'WORKSPACE' }]),
        { status: 200 },
      );
    }

    if (url.includes(`/projects/${projectId}/files/upload-url`) && method === 'POST') {
      counter += 1;
      return new Response(
        JSON.stringify({ file_id: `f${counter}`, upload_url: 'https://storage.test/upload', expires_in: 900 }),
        { status: 201 },
      );
    }

    if (url === 'https://storage.test/upload' && method === 'PUT') {
      return new Response(null, { status: 200 });
    }

    const confirmMatch = url.match(/\/files\/([^/]+)\/confirm-upload$/);
    if (confirmMatch && method === 'POST') {
      const file: FileDto = {
        id: confirmMatch[1], original_filename: 'notes.txt', size_bytes: 12, content_type: 'text/plain',
        uploaded_by: 'u1', created_at: new Date(0).toISOString(),
      };
      state.files.push(file);
      return new Response(JSON.stringify(file), { status: 200 });
    }

    if (url.includes(`/projects/${projectId}/files`) && method === 'GET') {
      return new Response(JSON.stringify({ files: state.files }), { status: 200 });
    }

    const downloadMatch = url.match(/\/files\/([^/]+)\/download-url$/);
    if (downloadMatch && method === 'GET') {
      return new Response(JSON.stringify({ download_url: 'https://storage.test/download', expires_in: 900 }), {
        status: 200,
      });
    }

    const deleteMatch = url.match(/\/files\/([^/]+)$/);
    if (deleteMatch && method === 'DELETE') {
      state.files = state.files.filter((f) => f.id !== deleteMatch[1]);
      return new Response(null, { status: 204 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
