.PHONY: speckit-init dev-up dev-down config

speckit-init:
	./scripts/bootstrap-speckit.sh

dev-up:
	./scripts/dev-up.sh

dev-down:
	./scripts/dev-down.sh

config:
	docker compose --env-file .env -f compose.yml -f compose.dev.yml config
