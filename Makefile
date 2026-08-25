# `ruff`/`mypy` live in apps/api/.venv, not on PATH — `make lint` used to die with
# `/bin/sh: 1: ruff: not found` on any checkout that had not activated the venv first, which is
# every fresh one. Falls back to whatever python is on PATH so CI (which installs into the
# runner's own environment) keeps working unchanged.
API_PY := $(if $(wildcard apps/api/.venv/bin/python),$(CURDIR)/apps/api/.venv/bin/python,python3)

.PHONY: speckit-init dev-up dev-down config lint test coverage validate e2e drills

speckit-init:
	./scripts/bootstrap-speckit.sh

dev-up:
	./scripts/dev-up.sh

dev-down:
	./scripts/dev-down.sh

config:
	docker compose --env-file .env -f docker-compose.yml -f docker-compose.dev.yml config

lint:
	cd apps/api && $(API_PY) -m ruff check .
	cd apps/api && $(API_PY) -m mypy .
	cd apps/web && npm run lint
	cd apps/web && npx tsc --noEmit
	cd apps/mobile && npm run lint
	cd apps/mobile && npm run typecheck

test:
	./scripts/test-backend.sh
	cd apps/web && npm test
	cd apps/mobile && npm test

# Same suites as `make test`, with the coverage floors CI enforces.
coverage:
	./scripts/test-backend.sh --cov --cov-report=term:skip-covered
	cd apps/web && npm run test:coverage
	cd apps/mobile && npm run test:coverage

# Acceptance scenarios from every specs/<feature>/quickstart.md, against a live `make dev-up`.
validate:
	python3 scripts/validate/run.py

# Browser journeys against a live `make dev-up` — the part only a real page load can prove.
e2e:
	cd apps/web && npx playwright test

# Quickstart drills too heavy or too stateful for `make validate`: they start and stop containers.
drills:
	python3 scripts/validate/drill_021_observability.py
	./scripts/validate/drill_022_backup_restore.sh
	./scripts/validate/drill_scan_images.sh
