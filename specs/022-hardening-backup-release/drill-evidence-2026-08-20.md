# Evidência de drills — 2026-08-20 (sessão de loop autônomo)

## T016 — Clean-server install (PASS, executado localmente)

Checkout limpo (git clone raso do repositório, HEAD do main 60a6f19) em diretório
descartável; `.env` criado apenas com as variáveis exigidas pelos próprios
`${VAR:?}` do compose; imagens locais tagueadas como
`ghcr.io/salexcarvalho/agenith-{api,web}:v0.0.0-drill` simulando o artefato publicado.

- `docker compose -p agenith-drill -f docker-compose.yml -f docker-compose.prod.yml up -d`
  → postgres/redis/rustfs/api/worker/web todos saudáveis; **zero edições de fonte**.
- FR-002: `docker-compose.prod.yml` monta somente volumes nomeados (postgres_data etc.);
  nenhum caminho de fonte do host.
- FR-003: `migrate` saiu com **exit 0 às 11:08:26.238Z**; `api` iniciou às **11:08:26.347Z**
  (ordem comprovada por `docker inspect`).
- `/health/live` e `/health/ready` → 200.
- **Achado de drill**: a documentação precisa tornar explícito que `DATABASE_URL` deve usar
  a mesma senha de `POSTGRES_PASSWORD` (primeira subida falhou com auth do postgres até o
  pareamento ser corrigido no `.env`).

## T028 — Tag → ghcr.io (PARCIAL: propagação de tag validada localmente)

`docker build` produziu imagens com exatamente as tags que `release.yml` publicaria
(`ghcr.io/<owner>/agenith-{api,web}:vX.Y.Z`); o compose de produção interpola
`AGENITH_VERSION` nas mesmas tags. **O push real ao ghcr.io permanece bloqueado por
autoridade humana** (exige empurrar uma tag `vX.Y.Z`, disparando release.yml + gates de
segurança) — decisão de publicação é do mantenedor.

## T030 — Rollback sem rebuild (PASS, executado localmente)

1. "Release" v0.0.1-drill simulada por retag; `AGENITH_VERSION=v0.0.1-drill` + `up -d`
   → api passou a rodar a imagem v0.0.1-drill.
2. Rollback conforme `ROLLBACK-PROCEDURE.md`: `AGENITH_VERSION=v0.0.0-drill` + `up -d`
   → api voltou à imagem anterior, **contagem de imagens Docker inalterada (44→44 — nenhum
   build)**; `build: !reset null` torna rebuild estruturalmente impossível no arquivo de
   produção; `/health/live` e `/health/ready` → 200 após o rollback.

Stack do drill derrubada com `down -v` ao final (ambiente descartável).
