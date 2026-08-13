#!/usr/bin/env bash
set -euo pipefail
docker compose --env-file .env -f compose.yml -f compose.dev.yml down
