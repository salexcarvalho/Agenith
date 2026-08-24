import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

// Every top-level path segment actually mounted by a router in apps/api/src/agenith/main.py
// (see each module's `api/router.py`). This list drifted out of sync with the backend as
// features 003 and 006-017 added routers without updating the dev proxy, which made every
// endpoint outside health/auth/users silently fall through to Vite's SPA index.html instead of
// reaching the API — keep it in sync when a new top-level route prefix is added.
const API_PATH_PREFIXES = [
  '/health',
  '/auth',
  '/users',
  '/organizations',
  '/workspaces',
  '/projects',
  '/invitations',
  '/authorization-audit-events',
  '/ideas',
  '/agents',
  '/memory',
  '/notifications',
];

// These three names are also client-side pages. Match only resource URLs so a direct visit to
// /boards, /tasks, or /files falls through to Vite's SPA history fallback. API calls always
// include a resource id below these prefixes (project-scoped collection routes are covered by
// /projects above).
const API_RESOURCE_PATH_PATTERNS = ['^/boards/[^/]+', '^/tasks/[^/]+', '^/files/[^/]+'];

// Client-side page routes that share a top-level prefix with an API router. A browser navigation
// (Accept: text/html) to one of these must be served the SPA entry, never the proxied API response.
const SPA_PAGE_PATHS = [
  '/overview',
  '/projects',
  '/organizations',
  '/workspaces',
  '/brainstorm',
  '/ideas',
  '/boards',
  '/tasks',
  '/approvals',
  '/speckit',
  '/runs',
  '/ai-admin',
  '/members',
  '/integrations',
  '/files',
  '/notifications',
  '/settings',
];

/** `/boards/:id` and `/tasks/:id` are both SPA detail routes and API resources. Document
 * navigations advertise `text/html`; rewrite only those to the SPA entry before the proxy sees
 * them. Application fetches keep their normal URL and are proxied to FastAPI. */
function spaApiCollisionGuard(): Plugin {
  return {
    name: 'agenith-spa-api-collision-guard',
    configureServer(server) {
      server.middlewares.use((request, _response, next) => {
        const pathname = new URL(request.url ?? '/', 'http://localhost').pathname;
        const acceptsHtml = request.headers.accept?.includes('text/html');
        if (acceptsHtml && /^\/(boards|tasks)\/[^/]+\/?$/.test(pathname)) {
          request.url = '/';
        }
        if (acceptsHtml && SPA_PAGE_PATHS.includes(pathname)) {
          request.url = '/';
        }
        next();
      });
    },
  };
}

export default defineConfig({
  plugins: [spaApiCollisionGuard(), react()],
  server: {
    // Belt and braces with the `lcovonly` reporter in vitest.config.ts: a coverage run inside the
    // bind-mounted app directory must never be able to crash the dev server's file watcher.
    watch: { ignored: ['**/coverage/**'] },
    proxy: Object.fromEntries(
      [...API_PATH_PREFIXES, ...API_RESOURCE_PATH_PATTERNS].map((path) => [
        path,
        {
          target: process.env.AGENITH_API_URL ?? 'http://api:8000',
          changeOrigin: true,
        },
      ]),
    ),
  },
});
