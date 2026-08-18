#!/usr/bin/env bash
# Runs the backend suite against the Postgres from `make dev-up`, using a dedicated
# `agenith_test` database so the dev data is never touched.
set -euo pipefail
cd "$(dirname "$0")/.."
PGPASS=$(docker compose exec -T postgres printenv POSTGRES_PASSWORD)
PGUSER_NAME=$(docker compose exec -T postgres printenv POSTGRES_USER)
docker compose exec -T postgres psql -U "$PGUSER_NAME" -d postgres -tAc \
  "SELECT 1 FROM pg_database WHERE datname='agenith_test'" | grep -q 1 ||
  docker compose exec -T postgres createdb -U "$PGUSER_NAME" agenith_test
export AGENITH_TEST_DATABASE_URL="postgresql+psycopg://${PGUSER_NAME}:${PGPASS}@localhost:5432/agenith_test"
cd apps/api
exec .venv/bin/python -m pytest "$@"
