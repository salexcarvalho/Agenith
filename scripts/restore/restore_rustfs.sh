#!/usr/bin/env bash
# Restores RustFS object data from a backup produced by backup_rustfs.sh (feature 022, FR-007).
#
# Usage: restore_rustfs.sh <backup_dir> <target_endpoint>
#
# Requires: RUSTFS_BUCKET, RUSTFS_ACCESS_KEY, RUSTFS_SECRET_KEY set for the TARGET instance being
# restored into (may differ from the source instance's credentials/endpoint during a disaster
# recovery drill against a fresh RustFS).
set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <backup_dir> <target_endpoint>" >&2
  exit 1
fi

backup_dir="$1"
target_endpoint="$2"

if [ ! -d "${backup_dir}" ]; then
  echo "Backup directory not found: ${backup_dir}" >&2
  exit 1
fi

for var in RUSTFS_BUCKET RUSTFS_ACCESS_KEY RUSTFS_SECRET_KEY; do
  if [ -z "${!var:-}" ]; then
    echo "${var} is not set" >&2
    exit 1
  fi
done

AWS_ACCESS_KEY_ID="${RUSTFS_ACCESS_KEY}" \
AWS_SECRET_ACCESS_KEY="${RUSTFS_SECRET_KEY}" \
  aws s3 sync "${backup_dir}" "s3://${RUSTFS_BUCKET}" \
    --endpoint-url "${target_endpoint}" \
    --only-show-errors

echo "Restored ${backup_dir} into RustFS bucket '${RUSTFS_BUCKET}' at ${target_endpoint}"
