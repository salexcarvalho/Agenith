#!/usr/bin/env bash
# Verifies restored object storage matches its source (feature 022, FR-007/FR-009).
#
# Usage:
#   RUSTFS_BUCKET=... SOURCE_ACCESS_KEY=... SOURCE_SECRET_KEY=... \
#   TARGET_ACCESS_KEY=... TARGET_SECRET_KEY=... \
#     verify_restore_objects.sh <source_endpoint> <target_endpoint>
#
# `verify_restore.sh` covers PostgreSQL only. That is not enough on its own: a restore where every
# object is missing still leaves the `file_attachments` rows intact, so a database-only check
# reports PASSED while every attachment, avatar and run artifact is gone. Compare the object store
# too, or the drill proves less than it appears to.
#
# "Matches" means: the same set of keys, and the same size for each key.
set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <source_endpoint> <target_endpoint>" >&2
  exit 1
fi

source_endpoint="$1"
target_endpoint="$2"

for var in RUSTFS_BUCKET SOURCE_ACCESS_KEY SOURCE_SECRET_KEY TARGET_ACCESS_KEY TARGET_SECRET_KEY; do
  if [ -z "${!var:-}" ]; then
    echo "${var} is not set" >&2
    exit 1
  fi
done

listing() {
  # `size key` per line, sorted — stable across listing order differences.
  AWS_ACCESS_KEY_ID="$2" AWS_SECRET_ACCESS_KEY="$3" \
    aws s3 ls "s3://${RUSTFS_BUCKET}" --recursive --endpoint-url "$1" \
    | awk '{ size = $3; $1 = ""; $2 = ""; $3 = ""; sub(/^ +/, ""); print size, $0 }' \
    | sort
}

source_listing=$(listing "${source_endpoint}" "${SOURCE_ACCESS_KEY}" "${SOURCE_SECRET_KEY}")
target_listing=$(listing "${target_endpoint}" "${TARGET_ACCESS_KEY}" "${TARGET_SECRET_KEY}")

source_count=$(printf '%s\n' "${source_listing}" | grep -c . || true)
target_count=$(printf '%s\n' "${target_listing}" | grep -c . || true)

echo "== Object listing =="
echo "source:   ${source_count} object(s)"
echo "restored: ${target_count} object(s)"

if [ "${source_count}" -eq 0 ]; then
  echo "Source bucket is empty — nothing to verify, and nothing was proven." >&2
  exit 1
fi

if [ "${source_listing}" != "${target_listing}" ]; then
  echo "MISMATCH: the restored bucket differs from the source." >&2
  if command -v diff >/dev/null 2>&1; then
    diff <(printf '%s\n' "${source_listing}") <(printf '%s\n' "${target_listing}") >&2 || true
  else
    # Minimal images (the AWS CLI image among them) ship no diffutils; still name what differs.
    echo "-- only in source --" >&2
    comm -23 <(printf '%s\n' "${source_listing}") <(printf '%s\n' "${target_listing}") >&2 || true
    echo "-- only in restored --" >&2
    comm -13 <(printf '%s\n' "${source_listing}") <(printf '%s\n' "${target_listing}") >&2 || true
  fi
  echo "Object verification FAILED." >&2
  exit 1
fi

echo "Object verification PASSED — ${source_count} object(s), identical keys and sizes."
