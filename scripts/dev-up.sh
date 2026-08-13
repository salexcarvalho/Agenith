#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] || { echo "Create .env from .env.example first."; exit 1; }
docker compose --env-file .env -f compose.yml -f compose.dev.yml up -d --build
