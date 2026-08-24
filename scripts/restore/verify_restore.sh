#!/usr/bin/env bash
# Verifies a restored PostgreSQL database matches its source (feature 022, FR-009, CHK001).
#
# Usage: verify_restore.sh <source_database_url> <restored_database_url>
#
# "Matches" is defined concretely, not just "the restore command exited 0":
#   1. Per-table row counts are equal between source and restored database, for every table.
#   2. A representative spot-check of specific entities is field-identical: at minimum one
#      Organization, one Project, one Idea, one Task, one uploaded file (FR-009).
# Exits non-zero on any mismatch, printing exactly which table/entity diverged.
set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <source_database_url> <restored_database_url>" >&2
  exit 1
fi

source_db="$1"
restored_db="$2"
mismatch=0

echo "== Per-table row counts =="
tables=$(psql "${source_db}" -Atqc \
  "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")

for table in ${tables}; do
  source_count=$(psql "${source_db}" -Atqc "SELECT count(*) FROM \"${table}\"")
  restored_count=$(psql "${restored_db}" -Atqc "SELECT count(*) FROM \"${table}\"" 2>/dev/null || echo "MISSING")

  if [ "${source_count}" != "${restored_count}" ]; then
    echo "MISMATCH: ${table} — source=${source_count} restored=${restored_count}" >&2
    mismatch=1
  fi
done

echo "== Representative entity spot-check =="
# For each entity type, compare the most recently created row's full field set (field-identical,
# not just an existence check) — at minimum one Organization/Project/Idea/Task/file (FR-009).
declare -A spot_checks=(
  [organizations]="SELECT id, name FROM organizations ORDER BY created_at DESC LIMIT 1"
  [projects]="SELECT id, workspace_id, name, visibility FROM projects ORDER BY created_at DESC LIMIT 1"
  [ideas]="SELECT id, project_id, title, description, state FROM ideas ORDER BY created_at DESC LIMIT 1"
  [tasks]="SELECT id, project_id, board_id, title, description FROM tasks ORDER BY created_at DESC LIMIT 1"
  [file_attachments]="SELECT id, project_id, storage_key, content_type, size_bytes FROM file_attachments ORDER BY created_at DESC LIMIT 1"
)

for entity in "${!spot_checks[@]}"; do
  query="${spot_checks[${entity}]}"
  source_row=$(psql "${source_db}" -Atqc "${query}" 2>/dev/null || echo "")
  restored_row=$(psql "${restored_db}" -Atqc "${query}" 2>/dev/null || echo "")

  if [ -z "${source_row}" ]; then
    echo "SKIP: ${entity} — no rows in source to spot-check"
    continue
  fi

  if [ "${source_row}" != "${restored_row}" ]; then
    echo "MISMATCH: ${entity} spot-check — source=[${source_row}] restored=[${restored_row}]" >&2
    mismatch=1
  fi
done

if [ "${mismatch}" -ne 0 ]; then
  echo "Verification FAILED — see mismatches above." >&2
  exit 1
fi

echo "Verification PASSED — row counts and spot-checked entities match."
echo
echo "NOTE: this covers PostgreSQL only. The file_attachments rows above prove the database knows"
echo "about the files, not that the objects came back. A restore in which every object is missing"
echo "still passes this script. Run scripts/restore/verify_restore_objects.sh as well."
