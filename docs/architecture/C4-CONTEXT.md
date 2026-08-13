# C4 — System Context

```mermaid
flowchart LR
  User[Project member / manager / admin]
  Dev[Developer using Claude Code locally]
  Agenith[Agenith]
  AI[AI Providers]
  GitHub[GitHub]
  SMTP[SMTP]
  Push[Push delivery]

  User --> Agenith
  Dev --> Agenith
  Agenith --> AI
  Agenith --> GitHub
  Agenith --> SMTP
  Agenith --> Push
  Agenith -. exports specs/context .-> Dev
```

Agenith does not initially execute the developer's Claude Code environment. The developer consumes approved project/spec context externally.
