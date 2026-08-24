# Backup & Restore Runbook

Covers PostgreSQL (FR-005/FR-006), RustFS object data (FR-007), and Redis's recovery posture
(FR-008) — every table/store any prepared feature (003-021) introduces. See also
[`docs/architecture/DEPLOYMENT.md`](../architecture/DEPLOYMENT.md) and
[`docs/architecture/SECURITY.md`](../architecture/SECURITY.md).

## Ferramentas exigidas

Os scripts abaixo chamam `pg_dump`/`pg_restore`/`psql` e a AWS CLI. Nenhum dos dois vem com a
stack do Compose — instale-os no host, ou rode os scripts dentro de um container que já os tenha
(foi como o drill de 2026-08-23 executou):

```
# PostgreSQL — a versão do cliente precisa bater com a do servidor (pg_dump 16 recusa servidor 17)
docker run --rm --network agenith_agenith -v "$PWD:/repo" \
  -e DATABASE_URL=... --entrypoint /bin/bash postgres:17-alpine \
  /repo/scripts/backup/backup_postgres.sh /repo/backups/agenith.dump

# Object storage
docker run --rm --network agenith_agenith -v "$PWD:/repo" \
  -e RUSTFS_ENDPOINT=... -e RUSTFS_BUCKET=... -e RUSTFS_ACCESS_KEY=... -e RUSTFS_SECRET_KEY=... \
  --entrypoint /bin/bash amazon/aws-cli:latest \
  /repo/scripts/backup/backup_rustfs.sh /repo/backups/rustfs
```

## PostgreSQL

### Backup

```
DATABASE_URL=postgresql://<user>:<pass>@<host>:5432/<db> \
  scripts/backup/backup_postgres.sh /path/to/backups/agenith-$(date +%Y%m%d-%H%M%S).dump
```

Uses `pg_dump -Fc` (custom format) — PostgreSQL's MVCC guarantees a transactionally consistent
snapshot for the whole dump duration, even under concurrent writes (no write freeze needed, Edge
Cases). Writes to a `.partial` temp file and only renames it into place on success — an
interrupted/failed run (disk full, killed process) never leaves an artifact that could be mistaken
for a valid, complete backup (FR-009a).

Recommended cadence: at minimum daily, plus always immediately before a production release
promotion (see [`RELEASE-CHECKLIST.md`](RELEASE-CHECKLIST.md)).

### Restore

```
scripts/restore/restore_postgres.sh /path/to/backups/agenith-XXXXXXXX.dump \
  postgresql://<user>:<pass>@<host>:5432/<target_db> [--force]
```

Refuses to run against a target database that already has tables in its `public` schema unless
`--force` is passed — a guard against accidentally overwriting a live database.

### Verify

```
scripts/restore/verify_restore.sh <source_database_url> <restored_database_url>
```

"Matches" (FR-009) is defined concretely, not "the restore command exited 0":
1. Per-table row counts are equal between source and restored database, for **every** table.
2. A representative spot-check of the most-recently-created row in `organizations`, `projects`,
   `ideas`, `tasks`, and `file_attachments` is field-identical between source and restored.

Any mismatch prints exactly which table/entity diverged and exits non-zero.

Isso cobre **só o PostgreSQL** — veja "Verificação — obrigatória, e são duas" abaixo.

## RustFS / object storage

### Backup

```
RUSTFS_ENDPOINT=... RUSTFS_BUCKET=... RUSTFS_ACCESS_KEY=... RUSTFS_SECRET_KEY=... \
  scripts/backup/backup_rustfs.sh /path/to/backups/rustfs-$(date +%Y%m%d)
```

Uses an S3-compatible sync (the AWS CLI's `s3 sync` against RustFS's S3-compatible endpoint) —
vendor-neutral, not a RustFS-specific mechanism (research.md Decision 2). Covers every object type
PRD §20 lists: attachments, avatars, brainstorm images, documents, agent/run artifacts — all stored
under the same bucket via 008's `StoragePort`, so a full bucket sync covers all of them.

### Restore

```
RUSTFS_BUCKET=... RUSTFS_ACCESS_KEY=... RUSTFS_SECRET_KEY=... \
  scripts/restore/restore_rustfs.sh /path/to/backups/rustfs-XXXXXXXX <target_endpoint>
```

### Verificação — obrigatória, e são duas

```
scripts/restore/verify_restore.sh <source_database_url> <restored_database_url>

RUSTFS_BUCKET=... SOURCE_ACCESS_KEY=... SOURCE_SECRET_KEY=... \
TARGET_ACCESS_KEY=... TARGET_SECRET_KEY=... \
  scripts/restore/verify_restore_objects.sh <source_endpoint> <target_endpoint>
```

`verify_restore.sh` cobre **só o PostgreSQL**. As linhas de `file_attachments` provam que o banco
sabe dos arquivos, não que os objetos voltaram — um restore em que todo objeto sumiu passa nesse
script. `verify_restore_objects.sh` compara as chaves e os tamanhos nos dois buckets. Rode os dois.

`restore_rustfs.sh` cria o bucket se ele não existir: o caso de desastre que ele existe para
atender é um object store **novo**, sem bucket nenhum, e o `aws s3 sync` falha com `NoSuchBucket`
antes de copiar o primeiro objeto.

## Redis

Redis is **not** backed up as a source of truth (Constitution: "Redis is not a source of truth",
FR-008). It holds ephemeral/coordination state only. Recovery posture: if Redis data is lost, no
durable application data is lost — Redis is expected to be rebuildable from PostgreSQL/application
state (sessions re-established on next login, caches repopulated on next read). No backup
procedure is provided or needed for Redis.

## Cross-store consistency boundary

PostgreSQL and RustFS backups are **not** taken atomically together in this procedure (FR-010,
Edge Cases) — running both backup scripts one after another means there is a small window where an
object referenced by a database row created *after* the RustFS backup but *before* the PostgreSQL
backup could be missing from the RustFS backup, or vice versa. Mitigation:
- Take the RustFS backup **first**, then the PostgreSQL backup immediately after — this way, any
  object referenced by a database row that made it into the PostgreSQL backup was already synced.
  The reverse ordering risks a database row referencing an object that hasn't been backed up yet.
- For a stronger guarantee, pause write traffic briefly during the drill (acceptable per this
  feature's explicit non-goal of zero-downtime deployment) — not required, but documented as the
  stronger option for an operator who wants it.
- This is a known, accepted consistency boundary for Compose-based self-hosting, not silently
  assumed away.

## Full backup/restore drill (recommended before every production promotion)

1. `scripts/backup/backup_rustfs.sh` (object data first — see ordering above).
2. `scripts/backup/backup_postgres.sh`.
3. On a disposable target: `scripts/restore/restore_rustfs.sh` then `scripts/restore/restore_postgres.sh`.
4. `scripts/restore/verify_restore.sh` against the disposable target (PostgreSQL).
5. `scripts/restore/verify_restore_objects.sh` against the disposable target (object storage) —
   sem este passo, um restore em que **todo objeto sumiu** ainda passa no passo 4.
6. Only mark the backup `verified: true` (data-model.md `BackupArtifact.verified`) once steps 4
   **and** 5 pass — a backup is not "restore-tested" merely because the backup command exited 0.

`scripts/validate/drill_022_backup_restore.sh` executa os seis passos de ponta a ponta contra uma
instância descartável, incluindo os controles negativos que provam que os verificadores reprovam
quando os dados divergem.
