# Storage — RustFS via S3 adapter

## Decision

Default self-hosted object storage is RustFS. Application modules depend on `StoragePort`; infrastructure implements an S3-compatible adapter.

```text
Domain/Application
     |
 StoragePort
     |
S3StorageAdapter
     |
   RustFS
```

## Initial objects

- attachments;
- avatars;
- brainstorm images;
- documents;
- generated agent artifacts.

## Security requirements

- private buckets by default;
- server-generated object keys;
- scoped presigned URLs where direct access is used;
- MIME/type/size validation;
- malware scanning extension point for uploads;
- object metadata does not replace relational authorization;
- backups tested independently from PostgreSQL backups.

## Portability

A future installation may replace RustFS with another sufficiently compatible S3 implementation without changing domain/application logic.
