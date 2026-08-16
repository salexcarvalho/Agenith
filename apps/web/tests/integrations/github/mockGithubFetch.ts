import type {
  ConnectionDto,
  DraftDto,
  IssueCreateResultDto,
  RepositoryLinkDto,
} from '../../../src/features/integrations/github/api/githubClient';

interface MockGithubState {
  connection: ConnectionDto | null;
  links: RepositoryLinkDto[];
  nextDraftAvailable: boolean;
  nextIssueOutcome: 'pending_approval' | 'created';
  connectShouldFail: boolean;
  existingIssueStatus: { external_id: string; external_url: string; status: string; repository_link_id: string } | null;
}

let counter = 0;

export function mockGithubFetch(): MockGithubState {
  const state: MockGithubState = {
    connection: null,
    links: [],
    nextDraftAvailable: true,
    nextIssueOutcome: 'pending_approval',
    connectShouldFail: false,
    existingIssueStatus: null,
  };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.match(/\/integrations\/github\/connection$/) && method === 'POST') {
      if (state.connectShouldFail) {
        return new Response(JSON.stringify({ detail: { error: { code: 'invalid_credential' } } }), { status: 400 });
      }
      counter += 1;
      state.connection = {
        id: `conn-${counter}`, masked_display: '****abcd', github_account_login: 'octocat-org',
        connected_by: 'u1', created_at: new Date(0).toISOString(),
      };
      return new Response(JSON.stringify(state.connection), { status: 201 });
    }

    if (url.match(/\/integrations\/github\/connection$/) && method === 'GET') {
      return state.connection
        ? new Response(JSON.stringify(state.connection), { status: 200 })
        : new Response(JSON.stringify({ detail: { error: { code: 'not_found' } } }), { status: 404 });
    }

    if (url.match(/\/integrations\/github\/connection$/) && method === 'DELETE') {
      state.connection = null;
      return new Response(null, { status: 204 });
    }

    if (url.match(/\/integrations\/github\/repositories$/) && method === 'POST') {
      counter += 1;
      const link: RepositoryLinkDto = {
        id: `link-${counter}`, repository_owner: body.repository_owner, repository_name: body.repository_name,
        linked_by: 'u1', created_at: new Date(0).toISOString(),
      };
      state.links.push(link);
      return new Response(JSON.stringify(link), { status: 201 });
    }

    if (url.match(/\/integrations\/github\/repositories$/) && method === 'GET') {
      return new Response(JSON.stringify(state.links), { status: 200 });
    }

    if (url.match(/\/integrations\/github\/draft$/) && method === 'POST') {
      if (body.title !== undefined) {
        const draft: DraftDto = { task_id: 'task-1', title: body.title, body: body.body, status: 'draft' };
        return new Response(JSON.stringify(draft), { status: 201 });
      }
      if (!state.nextDraftAvailable) {
        return new Response(JSON.stringify({ status: 'unavailable' }), { status: 201 });
      }
      const draft: DraftDto = { task_id: 'task-1', title: 'Suggested Title', body: 'Suggested Body', status: 'draft' };
      return new Response(JSON.stringify(draft), { status: 201 });
    }

    if (url.match(/\/integrations\/github\/issue$/) && method === 'POST') {
      if (state.nextIssueOutcome === 'created') {
        const result: IssueCreateResultDto = { external_id: '42', external_url: 'https://github.com/x/y/issues/42', status: 'created' };
        return new Response(JSON.stringify(result), { status: 201 });
      }
      const result: IssueCreateResultDto = { status: 'pending_approval', approval_request_id: 'req-1' };
      return new Response(JSON.stringify(result), { status: 202 });
    }

    if (url.match(/\/integrations\/github\/issue$/) && method === 'GET') {
      if (state.existingIssueStatus) {
        return new Response(JSON.stringify(state.existingIssueStatus), { status: 200 });
      }
      return new Response(JSON.stringify({}), { status: 404 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
