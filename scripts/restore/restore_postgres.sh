#!/usr/bin/env bash
# Restores a PostgreSQL backup produced by backup_postgres.sh (feature 022, FR-006).
#
# Usage: restore_postgres.sh <backup_path> <target_database_url> [--force]
#
# Refuses to run against a target database that already contains an Agenith schema/data unless
# --force is passed — a safety guard against accidentally overwriting a live database (contracts/
# operations-contracts.md).
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "Usage: $0 <backup_path> <target_database_url> [--force]" >&2
  exit 1
fi

backup_path="$1"
target_database_url="$2"
force="${3:-}"

if [ ! -f "${backup_path}" ]; then
  echo "Backup file not found: ${backup_path}" >&2
  exit 1
fi

existing_tables=$(psql "${target_database_url}" -Atqc \
  "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")

if [ "${existing_tables}" -gt 0 ] && [ "${force}" != "--force" ]; then
  echo "Target database already has ${existing_tables} table(s) in the public schema." >&2
  echo "Refusing to restore without --force (would overwrite existing data)." >&2
  exit 1
fi

pg_restore --clean --if-exists --no-owner --no-privileges --dbname="${target_database_url}" "${backup_path}"

# Never echo a connection URL: it commonly embeds the database password (security invariant).
echo "Restore complete"
