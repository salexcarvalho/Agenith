# RBAC Matrix — baseline

Exact permissions are represented as capabilities, not only role-name checks.

| Capability | Org Owner | Org Admin | Workspace Admin | Project Manager | Editor | Member | Viewer |
|---|---:|---:|---:|---:|---:|---:|---:|
| manage organization | ✓ | configurable | - | - | - | - | - |
| manage workspace | ✓ | ✓ | ✓ | - | - | - | - |
| create project | ✓ | ✓ | ✓ | configurable | - | - | - |
| view private project | membership required | membership required | policy | ✓ | ✓ | ✓ | ✓ |
| edit project settings | policy | policy | policy | ✓ | - | - | - |
| invite project member | policy | policy | policy | ✓ | configurable | configurable | - |
| approve project invite | policy | policy | policy | ✓ | - | - | - |
| manage board | policy | policy | policy | ✓ | ✓ | configurable | - |
| create/edit task | policy | policy | policy | ✓ | ✓ | configurable | - |
| request AI assistance | policy | policy | policy | ✓ | ✓ | ✓ | configurable |
| approve agent action | capability required | capability required | capability required | ✓ by default | optional | optional | - |
| manage AI credentials | ✓ | configurable | optional override | - | - | - | - |
| manage integrations | policy | policy | policy | ✓ | configurable | - | - |

## Invitation rule

1. eligible ProjectMember proposes invitation;
2. invitation state = `PENDING_APPROVAL`;
3. Project Manager approves/rejects;
4. invited person accepts;
5. if necessary, system creates minimum Workspace membership;
6. ProjectMember becomes active;
7. all transitions are audited.

## Required tests

Every protected use case must have at least:
- authorized role test;
- unauthorized role test;
- wrong-project isolation test;
- inactive/revoked membership test where relevant.
