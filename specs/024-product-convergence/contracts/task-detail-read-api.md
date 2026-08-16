# Additive task-detail read contract

Spec 007 exposed mutations for checklist/comments/dependencies but no corresponding reads, making
a refresh-safe task detail UI impossible. Feature 024 adds three project-membership-protected,
non-enumerating reads without changing existing response shapes:

- `GET /tasks/{task_id}/checklist` → `{ "items": ChecklistItemResponse[] }`
- `GET /tasks/{task_id}/comments` → `{ "comments": CommentResponse[] }`
- `GET /tasks/{task_id}/dependencies` → `{ "dependencies": DependencyResponse[] }`

All require a valid session and membership in the task's project. Unknown task or non-member
returns the existing `404 not_found`; no mutation capability is required for read-only access.
