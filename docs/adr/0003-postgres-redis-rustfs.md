# ADR-0003 — PostgreSQL + Redis + RustFS

**Decision:** PostgreSQL is system of record; Redis is cache/coordination; RustFS is default S3-compatible object storage behind an adapter.

**Consequence:** relational authorization metadata remains in PostgreSQL even when bytes are in object storage.
