# C4 — Containers

```mermaid
flowchart TB
    Browser[Browser] --> Web[Web SPA]
    Phone[Mobile App] --> API[FastAPI API]
    Web --> API
    API --> PG[(PostgreSQL)]
    API --> Redis[(Redis)]
    API --> S3[S3 Storage Adapter]
    S3 --> RustFS[(RustFS)]
    API --> Queue[Async jobs]
    Queue --> Worker[Worker]
    Worker --> PG
    Worker --> AI[AI Providers]
    Worker --> GitHub[GitHub]
    Worker --> Notify[SMTP / Apprise / Push]
```

The exact job queue library remains a feature-level decision; Redis is available as coordination infrastructure but is not the system of record.
