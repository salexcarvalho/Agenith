#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] || { echo "Create .env from .env.example first."; exit 1; }
docker compose --env-file .env -f docker-compose.yml -f docker-compose.dev.yml up -d --build
