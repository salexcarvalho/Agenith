#!/usr/bin/env bash
# Backs up RustFS object data via an S3-compatible sync (feature 022, FR-007, research.md
# Decision 2) — uses the AWS CLI against RustFS's S3-compatible endpoint, not a RustFS-specific
# tool, so this same procedure keeps working unchanged if RustFS is ever swapped for a different
# S3-compatible backend (Constitution: "RustFS must be accessed through an S3-compatible adapter",
# extended here to operational tooling).
#
# Usage: backup_rustfs.sh <output_dir>
#
# Requires: RUSTFS_ENDPOINT, RUSTFS_BUCKET, RUSTFS_ACCESS_KEY, RUSTFS_SECRET_KEY (001's existing
# config.py env var convention).
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Usage: $0 <output_dir>" >&2
  exit 1
fi

for var in RUSTFS_ENDPOINT RUSTFS_BUCKET RUSTFS_ACCESS_KEY RUSTFS_SECRET_KEY; do
  if [ -z "${!var:-}" ]; then
    echo "${var} is not set" >&2
    exit 1
  fi
done

output_dir="$1"
mkdir -p "${output_dir}"

AWS_ACCESS_KEY_ID="${RUSTFS_ACCESS_KEY}" \
AWS_SECRET_ACCESS_KEY="${RUSTFS_SECRET_KEY}" \
  aws s3 sync "s3://${RUSTFS_BUCKET}" "${output_dir}" \
    --endpoint-url "${RUSTFS_ENDPOINT}" \
    --only-show-errors

echo "RustFS bucket '${RUSTFS_BUCKET}' synced to ${output_dir}"
