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

export AWS_ACCESS_KEY_ID="${RUSTFS_ACCESS_KEY}"
export AWS_SECRET_ACCESS_KEY="${RUSTFS_SECRET_KEY}"

# Create the bucket if it is not there. The disaster-recovery case this script exists for is a
# *fresh* object store, which has no buckets at all — `aws s3 sync` into a missing bucket fails
# with `NoSuchBucket` and the restore stops before copying a single object. Nothing else in the
# procedure creates it: the API does ensure the bucket at startup, but the runbook restores data
# before bringing the application up, and should not depend on that ordering. Idempotent.
if ! aws s3api head-bucket --bucket "${RUSTFS_BUCKET}" --endpoint-url "${target_endpoint}" 2>/dev/null; then
  echo "Bucket '${RUSTFS_BUCKET}' not present at the target — creating it."
  aws s3api create-bucket --bucket "${RUSTFS_BUCKET}" --endpoint-url "${target_endpoint}"
fi

aws s3 sync "${backup_dir}" "s3://${RUSTFS_BUCKET}" \
    --endpoint-url "${target_endpoint}" \
    --only-show-errors

echo "Restored ${backup_dir} into RustFS bucket '${RUSTFS_BUCKET}' at ${target_endpoint}"
