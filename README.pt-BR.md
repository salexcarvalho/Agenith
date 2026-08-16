# Agenith

> Plataforma open source, self-hosted e orientada a projetos para brainstorm, ideias, boards, tarefas e assistência de IA com humano no controle.

**Status:** fundação arquitetural / bootstrap do repositório. Este pacote contém documentação, decisões, catálogo inicial de agentes/skills, configuração de ambientes, prompts e um esqueleto mínimo de execução. O desenvolvimento funcional deve seguir o fluxo Spec-Driven Development definido neste repositório.

## Princípio central

A IA do Agenith é **assistiva e supervisora**. Ela pode validar ideias, levantar dúvidas e riscos, sugerir títulos, descrições e soluções, revisar especificações, melhorar textos e preparar conteúdo para integrações como GitHub. Ela **não cria tarefas arbitrariamente, não inicia desenvolvimento e não executa código do projeto por conta própria**.

## Stack-base

- Backend: Python + FastAPI
- Frontend Web: React + TypeScript + Vite
- Mobile: React Native + Expo
- Banco: PostgreSQL
- Cache/coordenação: Redis
- Object storage: RustFS por adapter S3
- Notificações: in-app, SMTP e push via adapter; fundação assume Apprise + FCM para push
- IA: AI Gateway multi-provider com BYOK e catálogo de modelos administrado
- Infra: Docker Compose para development, staging, homologation e production
- Processo: GitHub Spec Kit + Claude Code

## Comece aqui

1. Leia `docs/START-HERE.md`.
2. Leia `docs/product/PRD.md` e `.specify/memory/constitution.md`.
3. Revise `docs/architecture/ARCHITECTURE.md` e os ADRs.
4. Instale/atualize o Specify CLI.
5. Execute `./scripts/bootstrap-speckit.sh`.
6. Abra Claude Code na raiz.
7. Siga `prompts/PROMPTS-INDEX.md` na ordem indicada.

## Ambientes

| Ambiente | Branch/entrada sugerida | Objetivo |
|---|---|---|
| development | `feature/*` / local | desenvolvimento e testes locais |
| staging | `develop` | integração contínua da equipe |
| homologation | `release/*` | validação do candidato a release |
| production | tag em `main` | produção versionada |

`main` é uma branch; `production` é um ambiente. Produção deve preferencialmente executar imagens Docker versionadas por tag.

## Estrutura resumida

```text
agenith/
├── apps/                 # api, web e mobile
├── packages/             # contratos e pacotes compartilhados
├── config/               # catálogos de agentes, skills, modelos e aprovações
├── docs/                 # documentação do produto e arquitetura
├── specs/                # features SpecKit
├── .specify/             # memória/constitution e arquivos gerados pelo SpecKit
├── .claude/              # agentes e skills de desenvolvimento
├── infra/                # infraestrutura e observabilidade
├── prompts/              # prompts iniciais prontos para Claude Code
└── scripts/              # bootstrap e validações
```

## Executando

```
docker compose up
```

Os serviços centrais (API, worker, web, Postgres, Redis, RustFS) rodam totalmente funcionais sem
configuração adicional. Métricas/tracing/dashboards opcionais (Prometheus, Grafana, OpenTelemetry
Collector, Loki, Tempo) podem ser adicionados sem nenhuma mudança de código:

```
docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up
```

Veja [`docs/architecture/OBSERVABILITY.md`](docs/architecture/OBSERVABILITY.md) para o que cada
componente faz e as garantias sobre dados sensíveis que valem em ambos os casos.

## Licenciamento

A estratégia aprovada é **GPLv3 + licença comercial separada (dual licensing)**. O arquivo `LICENSE` cobre a distribuição GPL. Os termos comerciais definitivos exigem revisão jurídica antes do lançamento público; veja `docs/licensing/LICENSING-STRATEGY.md`.
