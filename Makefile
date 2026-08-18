.PHONY: speckit-init dev-up dev-down config lint test validate

speckit-init:
	./scripts/bootstrap-speckit.sh

dev-up:
	./scripts/dev-up.sh

dev-down:
	./scripts/dev-down.sh

config:
	docker compose --env-file .env -f docker-compose.yml -f docker-compose.dev.yml config

lint:
	cd apps/api && ruff check .
	cd apps/web && npm run lint
	cd apps/mobile && npm run lint

test:
	./scripts/test-backend.sh
	cd apps/web && npm test
	cd apps/mobile && npm test

# Acceptance scenarios from every specs/<feature>/quickstart.md, against a live `make dev-up`.
validate:
	python3 scripts/validate/run.py
