#!/usr/bin/env bash
# Backs up the Agenith PostgreSQL database (feature 022, FR-005, research.md Decision 1).
#
# Usage: backup_postgres.sh <output_path>
#
# Uses `pg_dump -Fc` (custom format) against $DATABASE_URL — PostgreSQL's MVCC gives a
# transactionally consistent snapshot for the whole dump duration with no write freeze required
# (Edge Cases: concurrent writes). Writes to a temporary file first and only renames it into place
# on success, so an interrupted/failed run never leaves a partial artifact indistinguishable from
# a valid backup (FR-009a).
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Usage: $0 <output_path>" >&2
  exit 1
fi

if [ -z "${DATABASE_URL:-}" ]; then
  echo "DATABASE_URL is not set" >&2
  exit 1
fi

output_path="$1"
tmp_path="${output_path}.partial"

cleanup() {
  # Runs on ANY exit (error, interrupt, kill signal, disk-full mid-write) — safe no-op once the
  # final `mv` below has already moved tmp_path to output_path (FR-009a: never leave a partial
  # artifact that could be mistaken for a valid, complete backup).
  rm -f "${tmp_path}"
}
trap cleanup EXIT INT TERM

pg_dump -Fc --no-owner --no-privileges --dbname="${DATABASE_URL}" --file="${tmp_path}"
mv "${tmp_path}" "${output_path}"

echo "Backup written to ${output_path}"
