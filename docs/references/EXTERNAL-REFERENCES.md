# External Reference Notes

Validated during the foundation architecture review on 2026-08-13.

- GitHub Spec Kit: https://github.com/github/spec-kit
  - Claude Code integration key: `claude`.
  - Core workflow includes constitution, specify, plan, tasks and implement; clarify/analyze/checklist provide quality gates.
- Claude Code skills: https://code.claude.com/docs/en/skills
- Claude Code subagents: https://code.claude.com/docs/en/sub-agents
- Claude Code hooks: https://code.claude.com/docs/en/hooks-guide
- RustFS: https://github.com/rustfs/rustfs
  - S3-compatible storage; use behind the Agenith S3 adapter.
- Apprise: https://appriseit.com/
  - Python notification library/self-hosted gateway supporting multiple services.
- Apprise FCM service: https://appriseit.com/services/fcm/
- Expo notifications: https://docs.expo.dev/push-notifications/what-you-need-to-know/

## Naming note

The spoken product name “Applizer” was searched but did not identify a recognized mobile push notification platform matching the context. The architecture therefore assumes **Apprise** while keeping a replaceable NotificationPort. Confirm/change the provider during the push-notification feature if a different product was intended.
