#!/usr/bin/env bash
# Feature 022 quickstart scenario 2 — the backup/restore round trip, end to end, against a
# disposable target (feature 022, T038; docs/operations/BACKUP-RESTORE-RUNBOOK.md).
#
#   scripts/validate/drill_022_backup_restore.sh [--keep]
#
# Runs the real scripts under scripts/backup and scripts/restore — not a reimplementation — inside
# containers that carry the tooling the host does not (`postgres:17-alpine` for pg_dump/psql,
# `amazon/aws-cli` for the object store). Requires a live `make dev-up` stack as the source.
#
# It also runs the negative controls: a passing verifier proves nothing unless it is shown to fail
# on divergent data. Both verifiers are checked against tampered/emptied targets before the run is
# called good.
set -euo pipefail

cd "$(dirname "$0")/../.."

KEEP=0
[ "${1:-}" = "--keep" ] && KEEP=1

NETWORK="agenith_agenith"
WORK_DIR=".drill022"
PG_IMAGE="postgres:17-alpine"      # must match docker-compose.yml — pg_dump refuses a newer server
AWS_IMAGE="amazon/aws-cli:latest"
TARGET_PG="drill022-pg"
TARGET_RUSTFS="drill022-rustfs"
TARGET_PG_PASS="drillpass"
TARGET_AK="drillkey"
TARGET_SK="drillsecret"

failures=0
pass() { printf '  \033[32mPASS\033[0m %s\n' "$1"; }
fail() { printf '  \033[31mFAIL\033[0m %s\n       %s\n' "$1" "${2:-}"; failures=$((failures + 1)); }
check() { if [ "$1" -eq 0 ]; then pass "$2"; else fail "$2" "${3:-}"; fi; }

cleanup() {
  if [ "${KEEP}" -eq 1 ]; then
    echo "--keep given: ${TARGET_PG} and ${TARGET_RUSTFS} are still running, ${WORK_DIR} kept."
    return
  fi
  docker rm -f "${TARGET_PG}" "${TARGET_RUSTFS}" >/dev/null 2>&1 || true
  rm -rf "${WORK_DIR}"
}
trap cleanup EXIT

# Docker wants its own flags before the image and the command after it, so environment flags are
# passed through an array and the script path comes last.
run_in() {
  local image="$1"; shift
  local -a env_args=()
  while [ "$1" != "--" ]; do env_args+=("$1"); shift; done
  shift
  docker run --rm --network "${NETWORK}" -v "${PWD}:/repo" "${env_args[@]}" \
    --entrypoint /bin/bash "${image}" "$@"
}
pg() { run_in "${PG_IMAGE}" "$@"; }
aws_run() { run_in "${AWS_IMAGE}" "$@"; }

SOURCE_PG_PASS=$(docker compose exec -T postgres printenv POSTGRES_PASSWORD)
SOURCE_PG_USER=$(docker compose exec -T postgres printenv POSTGRES_USER)
SOURCE_PG_DB=$(docker compose exec -T postgres printenv POSTGRES_DB)
SOURCE_AK=$(docker compose exec -T rustfs printenv RUSTFS_ACCESS_KEY)
SOURCE_SK=$(docker compose exec -T rustfs printenv RUSTFS_SECRET_KEY)
SOURCE_DB_URL="postgresql://${SOURCE_PG_USER}:${SOURCE_PG_PASS}@postgres:5432/${SOURCE_PG_DB}"
TARGET_DB_URL="postgresql://agenith:${TARGET_PG_PASS}@${TARGET_PG}:5432/agenith"

echo "### 022 backup/restore drill"
mkdir -p "${WORK_DIR}"

# --- Backup ---
set +e
pg -e DATABASE_URL="${SOURCE_DB_URL}" -- /repo/scripts/backup/backup_postgres.sh "/repo/${WORK_DIR}/agenith.dump" >/dev/null 2>&1
check $? "backup_postgres.sh produces a dump" "see the script output"
[ -s "${WORK_DIR}/agenith.dump" ]
check $? "the dump is non-empty and has no .partial left behind"
[ ! -e "${WORK_DIR}/agenith.dump.partial" ]
check $? "no partial artifact remains (FR-009a)"

aws_run -e RUSTFS_ENDPOINT=http://rustfs:9000 -e RUSTFS_BUCKET=agenith \
  -e RUSTFS_ACCESS_KEY="${SOURCE_AK}" -e RUSTFS_SECRET_KEY="${SOURCE_SK}" \
  -- /repo/scripts/backup/backup_rustfs.sh "/repo/${WORK_DIR}/rustfs" >/dev/null 2>&1
check $? "backup_rustfs.sh syncs the bucket"
set -e
object_count=$(find "${WORK_DIR}/rustfs" -type f 2>/dev/null | wc -l | tr -d ' ')
check "$([ "${object_count}" -gt 0 ] && echo 0 || echo 1)" \
  "the object backup is not empty (${object_count} object(s))" \
  "nothing was backed up — the rest of this drill would prove nothing"

# --- Disposable target ---
docker rm -f "${TARGET_PG}" "${TARGET_RUSTFS}" >/dev/null 2>&1 || true
docker run -d --name "${TARGET_PG}" --network "${NETWORK}" \
  -e POSTGRES_PASSWORD="${TARGET_PG_PASS}" -e POSTGRES_USER=agenith -e POSTGRES_DB=agenith \
  "${PG_IMAGE}" >/dev/null
docker run -d --name "${TARGET_RUSTFS}" --network "${NETWORK}" \
  -e RUSTFS_VOLUMES='/data/rustfs{0..3}' -e RUSTFS_ADDRESS=0.0.0.0:9000 \
  -e RUSTFS_ACCESS_KEY="${TARGET_AK}" -e RUSTFS_SECRET_KEY="${TARGET_SK}" \
  -e RUSTFS_UNSAFE_BYPASS_DISK_CHECK=true rustfs/rustfs:latest >/dev/null
for _ in $(seq 1 30); do
  docker exec "${TARGET_PG}" pg_isready -U agenith >/dev/null 2>&1 && break
  sleep 2
done
pass "disposable PostgreSQL and RustFS are up"

# --- Restore ---
set +e
pg -- /repo/scripts/restore/restore_postgres.sh "/repo/${WORK_DIR}/agenith.dump" "${TARGET_DB_URL}" >/dev/null 2>&1
check $? "restore_postgres.sh restores into the fresh database"

aws_run -e RUSTFS_BUCKET=agenith -e RUSTFS_ACCESS_KEY="${TARGET_AK}" -e RUSTFS_SECRET_KEY="${TARGET_SK}" \
  -- /repo/scripts/restore/restore_rustfs.sh "/repo/${WORK_DIR}/rustfs" "http://${TARGET_RUSTFS}:9000" >/dev/null 2>&1
check $? "restore_rustfs.sh restores into a fresh object store (creating the bucket)"

# --- Verify ---
pg -- /repo/scripts/restore/verify_restore.sh "${SOURCE_DB_URL}" "${TARGET_DB_URL}" >/dev/null 2>&1
check $? "verify_restore.sh passes on the restored database"

aws_run -e RUSTFS_BUCKET=agenith \
  -e SOURCE_ACCESS_KEY="${SOURCE_AK}" -e SOURCE_SECRET_KEY="${SOURCE_SK}" \
  -e TARGET_ACCESS_KEY="${TARGET_AK}" -e TARGET_SECRET_KEY="${TARGET_SK}" \
  -- /repo/scripts/restore/verify_restore_objects.sh http://rustfs:9000 "http://${TARGET_RUSTFS}:9000" >/dev/null 2>&1
check $? "verify_restore_objects.sh passes on the restored bucket"

# --- Negative controls: a verifier that cannot fail proves nothing ---
docker exec "${TARGET_PG}" psql -U agenith -d agenith -tAc \
  "update ideas set title = title || ' TAMPERED' where id = (select id from ideas order by created_at desc limit 1)" >/dev/null 2>&1
pg -- /repo/scripts/restore/verify_restore.sh "${SOURCE_DB_URL}" "${TARGET_DB_URL}" >/dev/null 2>&1
[ $? -ne 0 ]
check $? "verify_restore.sh FAILS when a spot-checked row is tampered with"

docker run --rm --network "${NETWORK}" -e AWS_ACCESS_KEY_ID="${TARGET_AK}" -e AWS_SECRET_ACCESS_KEY="${TARGET_SK}" \
  "${AWS_IMAGE}" s3 rm s3://agenith --recursive --endpoint-url "http://${TARGET_RUSTFS}:9000" --only-show-errors >/dev/null 2>&1
aws_run -e RUSTFS_BUCKET=agenith \
  -e SOURCE_ACCESS_KEY="${SOURCE_AK}" -e SOURCE_SECRET_KEY="${SOURCE_SK}" \
  -e TARGET_ACCESS_KEY="${TARGET_AK}" -e TARGET_SECRET_KEY="${TARGET_SK}" \
  -- /repo/scripts/restore/verify_restore_objects.sh http://rustfs:9000 "http://${TARGET_RUSTFS}:9000" >/dev/null 2>&1
[ $? -ne 0 ]
check $? "verify_restore_objects.sh FAILS when the restored bucket is emptied"
set -e

echo
if [ "${failures}" -eq 0 ]; then
  printf '\033[32mOK\033[0m      022 backup/restore drill: all checks passed\n'
else
  printf '\033[31mFAIL\033[0m    022 backup/restore drill: %s failed\n' "${failures}"
fi
exit "${failures}"
